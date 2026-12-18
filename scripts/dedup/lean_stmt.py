"""Core library for Lean 4 statement extraction, normalisation, hashing and
MinHash near-duplicate detection.

Used by the other scripts in scripts/dedup/. Pure standard library, fully
deterministic (no Python `hash()`, no random seeds): the same input always
produces the same hashes/signatures on any machine.

Design notes
------------
- Statement extraction is a *lexical* scan of comment-stripped Lean source:
  we find `theorem`/`lemma` keywords and read forward to the top-level `:=`.
  This is intentionally simple (paren/brace/bracket depth tracking + string
  awareness) rather than a full Lean parser; it is good enough for benchmark
  statement files (miniF2F, PutnamBench, ProofNet ports) and for well-formed
  Physlib/maxwell-lean code. Anything it cannot parse is reported, never
  silently skipped.
- Two hashes per declaration:
    type_sha256 : sha256 of the *statement type* only (no binder names,
                  no declaration name) after normalisation. This is the
                  decontamination key: two files stating the same mathematical
                  fact hash equal even if binders/names differ.
    decl_sha256 : sha256 of name + binders + type, for exact "same
                  declaration" matching.
- Normalisation: Unicode NFC, comments removed, whitespace collapsed, ASCII
  letters lowercased (statement-level case drift is a near-duplicate signal we
  want to catch; the review step always sees the reported pair, nothing is
  dropped silently).
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# Comment stripping (with clean-offset -> raw-offset mapping)
# --------------------------------------------------------------------------


def strip_comments_with_map(src: str) -> tuple[str, list[int]]:
    """Remove Lean comments from source: /- -/ block comments (including /--
    docstrings, nested) AND -- line comments. String literals are respected.
    Newlines are preserved so line numbers stay valid.

    Returns (clean_text, raw_offset_map) where raw_offset_map[i] is the offset
    in `src` corresponding to clean_text[i] (and raw_offset_map[len(clean)] is
    the raw offset just past the last consumed character).
    """
    out: list[str] = []
    offsets: list[int] = []
    i, n = 0, len(src)
    in_string = False
    while i < n:
        c = src[i]
        if in_string:
            out.append(c)
            offsets.append(i)
            if c == "\\" and i + 1 < n:
                out.append(src[i + 1])
                offsets.append(i + 1)
                i += 2
                continue
            if c == '"':
                in_string = False
            i += 1
            continue
        if c == '"':
            in_string = True
            out.append(c)
            offsets.append(i)
            i += 1
            continue
        if src.startswith("/-", i):
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if src.startswith("/-", j):
                    depth += 1
                    j += 2
                elif src.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            # keep newlines from inside the comment for line numbering
            for k in range(i, j):
                if src[k] == "\n":
                    out.append("\n")
                    offsets.append(k)
            i = j
            continue
        if src.startswith("--", i):
            # line comment: consume to (not including) the next newline; the
            # newline itself is handled by the main loop
            j = i
            while j < n and src[j] != "\n":
                j += 1
            i = j
            continue
        out.append(c)
        offsets.append(i)
        i += 1
    offsets.append(n)
    return "".join(out), offsets


def strip_comments(src: str) -> str:
    return strip_comments_with_map(src)[0]


# --------------------------------------------------------------------------
# Declaration extraction
# --------------------------------------------------------------------------

_OPEN = {"(": ")", "[": "]", "{": "}"}
_CLOSE = {")": "(", "]": "[", "}": "{"}


@dataclass
class Decl:
    """One `theorem`/`lemma`/`instance` declaration found in a Lean file."""

    name: str
    kind: str  # "theorem" | "lemma" | "instance"
    binders: str  # raw text between name and top-level ":" (may be "")
    type_text: str  # raw text after top-level ":" up to top-level ":="
    full_text: str  # "kind name binders : type" (no proof, no :=)
    line: int  # 1-based line of the `theorem`/`lemma` keyword
    pos: int = -1  # offset of the keyword in the comment-stripped text
    docstring: str | None = None  # preceding /-- ... -/ content if adjacent
    parsed: bool = True  # False => we could not find a top-level ":"


# Lean identifiers may contain Unicode letters/numbers (e.g. `freeSpace_ε₀`,
# `ω_sq`-suffixed names); the name character class therefore includes all
# non-ASCII characters. A name is followed by whitespace/paren/colon in
# practice, so over-greedy Unicode capture is not a concern for these corpora.
_DECL_RE = re.compile(
    r"\b(theorem|lemma|instance)\s+"
    r"([A-Za-z_\u0080-\U0010FFFF][A-Za-z0-9_.!'\u0080-\U0010FFFF]*)"
)


def extract_decls(raw_src: str, *, with_docstrings: bool = True) -> list[Decl]:
    """Extract all top-level theorem/lemma declarations from Lean source.

    The `type_text` runs from the top level `:` (after binders) to the
    top-level `:=`. Declarations without a top-level `:` (malformed for our
    purposes) are returned with parsed=False so callers can report them.
    """
    clean, omap = strip_comments_with_map(raw_src)
    decls: list[Decl] = []
    for m in _DECL_RE.finditer(clean):
        start = m.start()
        # guard against mid-identifier matches like `foo.theorem_bar`
        if start > 0 and (clean[start - 1].isalnum() or clean[start - 1] in "_.!'"):
            continue
        kind, name = m.group(1), m.group(2)
        # Unicode names: ensure the capture didn't swallow a following
        # operator-like character (e.g. `lemma foo→bar`): Lean identifiers
        # don't contain → ≠ etc.; trim trailing non-identifier Unicode
        # operators if any (keep letters/numbers/marks/subscript chars).
        trimmed = name
        while trimmed and not (
            trimmed[-1].isalnum() or trimmed[-1] in "_'.!"
            or unicodedata.category(trimmed[-1]) in ("Mn", "Mc", "Nd", "Nl", "No", "Ll", "Lu", "Lt")
        ):
            trimmed = trimmed[:-1]
        name = trimmed
        if not name:
            continue
        i = m.end() - (len(m.group(2)) - len(name))  # binder scan starts after the (trimmed) name
        depth = 0
        binders_chars: list[str] = []
        type_chars: list[str] = []
        in_type = False
        saw_colon = False
        while i < len(clean):
            c = clean[i]
            if c in _OPEN:
                depth += 1
            elif c in _CLOSE:
                depth -= 1
            if depth == 0:
                if not in_type and c == ":" and not clean.startswith(":=", i):
                    saw_colon = True
                    in_type = True
                    i += 1
                    continue
                if in_type and clean.startswith(":=", i):
                    break
            if in_type:
                type_chars.append(c)
            elif not saw_colon:
                binders_chars.append(c)
            i += 1
        binders = "".join(binders_chars).strip()
        type_text = "".join(type_chars).strip()
        full = f"{kind} {name}"
        if binders:
            full += f" {binders}"
        if saw_colon:
            full += f" : {type_text}"
        doc = None
        if with_docstrings:
            doc = _docstring_before(raw_src, omap, start)
        decls.append(
            Decl(
                name=name,
                kind=kind,
                binders=binders,
                type_text=type_text,
                full_text=full,
                line=clean.count("\n", 0, start) + 1,
                pos=start,
                docstring=doc,
                parsed=saw_colon,
            )
        )
    return decls


def _docstring_before(raw_src: str, omap: list[int], clean_pos: int) -> str | None:
    """Find the /-- ... -/ docstring that immediately precedes the declaration
    at clean_pos (only whitespace and @[...] attribute lines may intervene)."""
    raw_pos = omap[clean_pos]
    # search backwards in raw source for the nearest comment end before raw_pos
    end = raw_src.rfind("-/", 0, raw_pos)
    while end != -1:
        start = raw_src.rfind("/-", 0, end)
        if start == -1:
            return None
        if raw_src.startswith("/--", start):
            between = raw_src[end + 2 : raw_pos]
            # only whitespace and attribute lines allowed in between
            ok = all(
                ln.strip() == "" or ln.strip().startswith("@[")
                for ln in between.splitlines()
            )
            if ok:
                return raw_src[start + 4 : end].strip()
        end = raw_src.rfind("-/", 0, start)
    return None


# --------------------------------------------------------------------------
# Proof extraction (for reference proofs / SFT samples / harness slots)
# --------------------------------------------------------------------------

# Top-level command boundary tokens. A proof (which starts right after the
# declaration's top-level `:=`) ends at the first DEPTH-0 occurrence of one
# of these. They are all Lean reserved words / command openers, so they
# cannot appear as identifiers inside a well-formed proof body; strings are
# skipped by the depth scanner and comments are already gone (we scan the
# comment-stripped text). `@[` catches attribute lines of the next
# declaration; `#` catches #check/#eval commands.
_CMD_BOUNDARY_RE = re.compile(
    r"(?:theorem|lemma|instance|def|example|namespace|end|section|variable|"
    r"variables|open|export|import|inductive|structure|class|abbrev|scoped|"
    r"private|protected|noncomputable|partial|unsafe|macro|syntax|notation|"
    r"elab|attribute|@\[|#)"
)


def find_proof_end(clean: str, start: int) -> int:
    """Offset (in comment-stripped `clean`) where the proof starting at
    `start` ends: the first depth-0 command boundary at or after `start`,
    or len(clean). Depth tracks ()[]{} and skips string literals."""
    i, n = start, len(clean)
    depth = 0
    in_string = False
    while i < n:
        c = clean[i]
        if in_string:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_string = False
            i += 1
            continue
        if c == '"':
            in_string = True
            i += 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif depth == 0:
            m = _CMD_BOUNDARY_RE.match(clean, i)
            if m:
                tok = m.group(0)
                # whole-word check for bare keywords (avoid matching e.g.
                # "defs"); punctuation boundaries (@[, #) are exempt because
                # they are legitimately followed by identifier chars, e.g.
                # "@[simp]".
                if tok not in ("@[", "#"):
                    end = m.end()
                    if end < n and (clean[end].isalnum() or clean[end] == "_"):
                        i += 1
                        continue
                return i
        i += 1
    return n


def extract_decl_spans(raw_src: str) -> list[tuple[Decl, str | None, int | None]]:
    """Like extract_decls, but also returns for each parsed declaration:
      - the proof text (comment-stripped, whitespace-trimmed) after the
        declaration's top-level `:=`, ending at the first depth-0 command
        boundary (so trailing `def`s/attributes of following declarations are
        NOT swallowed), and
      - the clean-text offset just past the proof,
    so callers can do byte-level fidelity checks against the source.
    `None` when no top-level `:=` was found."""
    clean, _ = strip_comments_with_map(raw_src)
    decls = extract_decls(raw_src)
    parsed = [d for d in decls if d.parsed and d.pos >= 0]
    # order declarations by position; proof end is bounded by the next
    # declaration's keyword position (sanity clamp)
    positions = sorted(d.pos for d in parsed)
    import bisect

    span_by_pos: dict[int, tuple[str, int]] = {}
    for d in parsed:
        # walk from the decl keyword to its top-level ':='
        i = d.pos
        depth = 0
        ceq = -1
        while i < len(clean):
            c = clean[i]
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
            elif depth == 0 and clean.startswith(":=", i):
                ceq = i + 2
                break
            i += 1
        if ceq < 0:
            continue
        idx = bisect.bisect_right(positions, d.pos)
        next_pos = positions[idx] if idx < len(positions) else len(clean)
        proof_end = min(find_proof_end(clean, ceq), next_pos)
        proof = clean[ceq:proof_end].strip()
        span_by_pos[d.pos] = (proof if proof else None, proof_end)
    return [(d, *(span_by_pos.get(d.pos, (None, None)))) for d in decls]


def extract_decls_with_proofs(raw_src: str) -> list[tuple[Decl, str | None]]:
    """(Decl, proof_text|None) pairs — see extract_decl_spans."""
    return [(d, proof) for d, proof, _ in extract_decl_spans(raw_src)]


def find_decl_proof_slot(raw_src: str, line: int) -> tuple[int, int] | None:
    """For the declaration on 1-based `line` of `raw_src`, return
    (raw_start, raw_end) — the RAW-source offsets of the proof text region
    (first..last non-whitespace character after `:=`). Used by the eval
    harness to substitute a candidate proof. None if not found."""
    clean, omap = strip_comments_with_map(raw_src)
    decls = [d for d in extract_decls(raw_src) if d.parsed and d.pos >= 0]
    target = next((d for d in decls if d.line == line), None)
    if target is None:
        return None
    positions = sorted(d.pos for d in decls)
    import bisect

    i = target.pos
    depth = 0
    ceq = -1
    while i < len(clean):
        c = clean[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif depth == 0 and clean.startswith(":=", i):
            ceq = i + 2
            break
        i += 1
    if ceq < 0:
        return None
    idx = bisect.bisect_right(positions, target.pos)
    next_pos = positions[idx] if idx < len(positions) else len(clean)
    proof_end = min(find_proof_end(clean, ceq), next_pos)
    region = clean[ceq:proof_end]
    if not region.strip():
        # empty proof slot (e.g. already `sorry`-less): point at ceq
        return omap[ceq], omap[ceq]
    lead = len(region) - len(region.lstrip())
    trail = len(region) - len(region.rstrip())
    return omap[ceq + lead], omap[ceq + len(region) - trail] + 1


# --------------------------------------------------------------------------
# Normalisation & hashing
# --------------------------------------------------------------------------

# Tokens: ASCII alphanumeric+underscore runs, plus EVERY other non-whitespace
# character (ASCII punctuation/operators and non-ASCII math symbols) as its
# own token. Including operators matters: `(A + B).ContDiff n` vs
# `(A - B).ContDiff n` must not look identical.
_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]")


def normalize_statement(type_text: str, *, lowercase_ascii: bool = True) -> str:
    """Canonical form used for exact hashing: NFC, collapse whitespace, drop
    a leading ':', optionally lowercase ASCII."""
    t = unicodedata.normalize("NFC", type_text)
    t = t.strip()
    if t.startswith(":"):
        t = t[1:].strip()
    t = re.sub(r"\s+", " ", t)
    if lowercase_ascii:
        t = "".join(ch.lower() if ("A" <= ch <= "Z") else ch for ch in t)
    return t


def squash_statement(type_text: str) -> str:
    """Format-insensitive variant: normalise, then remove ALL whitespace.
    Catches statements that differ only in formatting (e.g. `(x : ℕ)` vs
    `(x:ℕ)`). Slightly riskier than normalize_statement (could in principle
    merge `f x` with `fx`), so it is used for flagging/review, and for
    removal only behind an explicit opt-in flag."""
    return re.sub(r"\s+", "", normalize_statement(type_text))


def tokenize(normalized: str) -> list[str]:
    """Tokenise a normalised statement: ASCII word tokens (already lowercase)
    and every non-ASCII character as its own token (math symbols matter)."""
    return _TOKEN_RE.findall(normalized)


def type_hash(type_text: str) -> str:
    """sha256 of the normalised statement type — coarse 'same conclusion'
    signal. NOT safe as an auto-removal key: distinct theorems can share a
    type (e.g. `a = b`), see docs/eval_dedup.md. Use stmt_hash for that."""
    return hashlib.sha256(normalize_statement(type_text).encode("utf-8")).hexdigest()


def type_hash_squash(type_text: str) -> str:
    """sha256 of the whitespace-squashed statement type (format-insensitive)."""
    return hashlib.sha256(squash_statement(type_text).encode("utf-8")).hexdigest()


def stmt_hash(binders: str, type_text: str) -> str:
    """sha256 of normalised binders + type (the full statement minus the
    declaration name). This is the safe auto-removal key for decontamination:
    hypotheses are part of the problem, so `a = b` under different hypotheses
    does not collide. Binder *names* are still normalised case-insensitively;
    pairs are always reported for review, so a rare false merge is visible."""
    parts = []
    if binders.strip():
        parts.append(normalize_statement(binders))
    parts.append(normalize_statement(type_text))
    return hashlib.sha256(" : ".join(parts).encode("utf-8")).hexdigest()


def stmt_hash_squash(binders: str, type_text: str) -> str:
    """Format-insensitive variant of stmt_hash (whitespace removed)."""
    parts = []
    if binders.strip():
        parts.append(squash_statement(binders))
    parts.append(squash_statement(type_text))
    return hashlib.sha256(":".join(parts).encode("utf-8")).hexdigest()


def decl_hash(name: str, binders: str, type_text: str) -> str:
    """sha256 of name + normalised binders + normalised type."""
    parts = [name.strip()]
    if binders.strip():
        parts.append(normalize_statement(binders))
    parts.append(normalize_statement(type_text))
    return hashlib.sha256(" ".join(parts).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# MinHash (deterministic, pure stdlib)
# --------------------------------------------------------------------------


def shingles(tokens: list[str], k: int = 3) -> set[str]:
    """k-shingles over tokens. For statements shorter than k tokens, fall back
    to the token sequence itself so tiny statements still get a signature."""
    if len(tokens) < k:
        return {" ".join(tokens)} if tokens else set()
    return {" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def _h(seed: int, shingle: str) -> int:
    return int.from_bytes(
        hashlib.sha256(f"{seed}\x00{shingle}".encode("utf-8")).digest()[:8], "big"
    )


def minhash_signature(shingle_set: set[str], num_perm: int = 128) -> list[int]:
    """Deterministic MinHash signature: h_i(x) = sha256(i || x), min per
    permutation. No Python hash() involved => stable across machines/runs."""
    if not shingle_set:
        return [0] * num_perm
    return [min(_h(i, s) for s in shingle_set) for i in range(num_perm)]


def minhash_similarity(sig_a: list[int], sig_b: list[int]) -> float:
    if len(sig_a) != len(sig_b) or not sig_a:
        return 0.0
    return sum(1 for x, y in zip(sig_a, sig_b) if x == y) / len(sig_a)


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def containment(a: set[str], b: set[str]) -> float:
    """|a ∩ b| / min(|a|,|b|): 1.0 means one shingle set is contained in the
    other (e.g. a lemma statement appearing verbatim inside a bigger one)."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


# --------------------------------------------------------------------------
# Import graph (for file-level train/eval splitting)
# --------------------------------------------------------------------------

_IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z0-9_.]+)", re.MULTILINE)


def imports_of(src: str) -> set[str]:
    """Modules directly imported by a Lean file."""
    return set(_IMPORT_RE.findall(strip_comments(src)))


def lake_module_to_path(module: str, src_roots: list[str]) -> str | None:
    """Map a Lean module name (e.g. Physlib.ClassicalMechanics) to a file path
    under one of the given src roots, if it exists."""
    import os

    rel = module.replace(".", "/")
    for root in src_roots:
        for cand in (f"{root}/{rel}.lean", f"{root}/{rel}/Default.lean"):
            if os.path.exists(cand):
                return cand
    return None


def transitive_imports(
    module: str, pkg_src_roots: dict[str, list[str]]
) -> set[str]:
    """BFS over module imports within the given packages.

    pkg_src_roots maps lake package name -> list of src dirs, e.g.
    {"Physlib": ["/path/physlib/Physlib"], "MaxwellLean": [...]}.
    Imports of modules outside these packages (e.g. Mathlib) are recorded but
    not traversed further. Returns all transitively imported modules,
    excluding `module` itself.
    """
    seen: set[str] = set()
    queue = [module]
    while queue:
        mod = queue.pop()
        if mod in seen:
            continue
        seen.add(mod)
        pkg, _, _ = mod.partition(".")
        roots = pkg_src_roots.get(pkg)
        if not roots:
            continue
        path = lake_module_to_path(mod, roots)
        if path is None:
            continue
        try:
            with open(path, encoding="utf-8") as f:
                src = f.read()
        except OSError:
            continue
        for imp in imports_of(src):
            if imp not in seen:
                queue.append(imp)
    seen.discard(module)
    return seen
