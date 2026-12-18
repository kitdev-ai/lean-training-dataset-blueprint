"""Smoke tests for lean_stmt.py — run: python3 scripts/dedup/test_lean_stmt.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lean_stmt import (  # noqa: E402
    Decl,
    containment,
    decl_hash,
    extract_decl_spans,
    extract_decls,
    imports_of,
    jaccard,
    minhash_signature,
    minhash_similarity,
    normalize_statement,
    shingles,
    strip_comments,
    tokenize,
    type_hash,
)

FAILS = 0


def check(name: str, cond: bool, detail: str = ""):
    global FAILS
    status = "ok" if cond else "FAIL"
    if not cond:
        FAILS += 1
    print(f"[{status}] {name} {detail}")


# --- comment stripping -----------------------------------------------------
src = '/-- doc -/\ntheorem foo : 1 = 1 := by\n  -- line comment\n  rfl\n'
check("strip keeps code", "theorem foo" in strip_comments(src))
check("strip removes block comment", "doc" not in strip_comments(src))
check("strip keeps line structure", strip_comments(src).count("\n") == src.count("\n"))

nested = "/- a /- b -/ c -/\nx"
check("nested comments", strip_comments(nested) == "\nx", repr(strip_comments(nested)))

instr = 'theorem bar : "a/-b" = "a/-b" := rfl'
check("string literal respected", strip_comments(instr) == instr)

# -- line comments are stripped too (string-aware, newline preserved)
line_src = 'import A\n-- import Fake\ntheorem x : 1 = 1 := by -- note\n  rfl\n'
check("line comment stripped", strip_comments(line_src) == "import A\n\ntheorem x : 1 = 1 := by \n  rfl\n", repr(strip_comments(line_src)))
check("line comment in string kept", strip_comments('theorem y : "--x" = "--x" := rfl') == 'theorem y : "--x" = "--x" := rfl')
check("line comment inside block comment", strip_comments("/- -- not this -/\nz") == "\nz")

# --- extraction ------------------------------------------------------------
mini = '''
/-- The volume of a cone ... -/
theorem mathd_algebra_478 (b h v : ℝ) (h₁ : v = 1 / 3 * (b * h)) : v = 65 := by
  sorry

theorem numbertheory_4x3m7y3neq2003 (x y : ℤ) : 4 * x ^ 3 - 7 * y ^ 3 ≠ 2003 := by
  sorry

lemma helper_lemma (n : ℕ) : n + 0 = n := by
  simp
'''
decls = extract_decls(mini)
check("extract count", len(decls) == 3, str(len(decls)))
d0, d1, d2 = decls
check("name 0", d0.name == "mathd_algebra_478")
check("binders 0", d0.binders == "(b h v : ℝ) (h₁ : v = 1 / 3 * (b * h))", d0.binders)
check("type 0", d0.type_text == "v = 65", d0.type_text)
check("docstring 0", d0.docstring is not None and "volume of a cone" in d0.docstring, str(d0.docstring))
check("name 1", d1.name == "numbertheory_4x3m7y3neq2003")
check("kind lemma", d2.kind == "lemma")

# nested colons inside parens must not split binders
nest = "theorem t (f : α → β) (h : ∀ x, f x = x) : f a = a := sorry"
dn = extract_decls(nest)[0]
check("nested colon binders", dn.binders == "(f : α → β) (h : ∀ x, f x = x)", dn.binders)
check("nested colon type", dn.type_text == "f a = a", dn.type_text)

# braces in type
br = "theorem t2 : ∃ x ∈ s, p x ∧ q x := sorry"
db = extract_decls(br)[0]
check("braces type", db.type_text == "∃ x ∈ s, p x ∧ q x", db.type_text)

# --- hashing ---------------------------------------------------------------
check("normalise collapses ws", normalize_statement("a  =\n  b") == "a = b")
check("hash stable", type_hash("v = 65") == type_hash("v  =  65"))
check("hash case-insensitive ascii", type_hash("Foo") == type_hash("foo"))
check("hash distinct", type_hash("v = 65") != type_hash("v = 66"))
check("decl hash uses name", decl_hash("a", "", "x = x") != decl_hash("b", "", "x = x"))
check("decl hash collapses ws", decl_hash("a", "(x : ℕ)", "x = x") == decl_hash("a", "(x  :  ℕ)", "x = x"))
from lean_stmt import type_hash_squash, stmt_hash, stmt_hash_squash  # noqa: E402

check("squash ignores punctuation spacing", type_hash_squash("(x : ℕ) : x = x") == type_hash_squash("(x:ℕ):x=x"))
# known risk, documented: squashing merges `f x` with identifier `fx`
check("squash known merge case", type_hash_squash("f x") == type_hash_squash("fx"))

# --- stmt hash (binders + type) is the safe auto-removal key ---------------
check("stmt hash distinguishes hypotheses",
      stmt_hash("(a b : S) (h : a * c = b * c)", "a = b") != stmt_hash("(A B : P) (h : A.val = B.val)", "A = B"))
# binder NAMES are part of the binders text: renaming a hypothesis changes the
# exact hash. Near-duplicate shingling (which tokenises the full statement)
# still catches renamed-hypothesis restatements — that division of labour is
# documented in docs/eval_dedup.md.
check("stmt hash sensitive to binder names",
      stmt_hash("(h : P)", "Q") != stmt_hash("(h2 : P)", "Q"))
# exact stmt hash collapses runs of whitespace but keeps punctuation spacing;
# formatting-only variants are caught by the squash layer (R3), by design.
check("stmt hash collapses ws runs",
      stmt_hash("(x : ℕ)", "x = x") == stmt_hash("(x  :  ℕ)", "x  =  x"))
check("stmt hash keeps punct spacing (squash layer covers it)",
      stmt_hash("(x : ℕ)", "x = x") != stmt_hash("(x:ℕ)", "x = x"))
check("stmt squash same", stmt_hash_squash("(x : ℕ)", "x = x") == stmt_hash_squash("(x:ℕ)", "x = x"))

# --- minhash / shingles ----------------------------------------------------
toks = tokenize("4 * x ^ 3 - 7 * y ^ 3 ≠ 2003")
sh = shingles(toks, 3)
check("shingles nonempty", len(sh) > 0, str(len(sh)))
sig = minhash_signature(sh)
check("sig deterministic", sig == minhash_signature(sh))
check("self-sim = 1", minhash_similarity(sig, minhash_signature(sh)) == 1.0)
sh2 = shingles(tokenize("4 * x ^ 3 - 7 * y ^ 3 ≠ 2004"), 3)
sim = minhash_similarity(sig, minhash_signature(sh2))
check("near-dup detected", sim > 0.5, f"sim={sim:.3f}")
sh3 = shingles(tokenize("the volume of a cone is v = 65"), 3)
sim3 = minhash_similarity(sig, minhash_signature(sh3))
check("unrelated low", sim3 < 0.2, f"sim={sim3:.3f}")
check("jaccard", jaccard({"a", "b"}, {"b", "c"}) == 1 / 3)
check("containment", containment({"a", "b", "c"}, {"a", "b"}) == 1.0)

# --- proof-end detection: defs/attrs between lemmas must NOT be swallowed --
# regression: pt_eq-style lemma followed by defs, then another lemma
reg_src = '''lemma pt_eq (t : Time) : pt t x = x := by
  simp [pt]

/-- doc for eS -/
def eS : Fin 3 := 0

def toP (f : S) := f

@[simp] lemma toPV_apply (A : V) : toPV A = A := by
  fin_cases i <;> rfl

lemma last_one : True := trivial
'''
spans = extract_decl_spans(reg_src)
by_name = {d.name: (proof, end) for d, proof, end in spans}
check("proof not swallowed (pt_eq)", by_name["pt_eq"][0] == "by\n  simp [pt]", repr(by_name["pt_eq"][0]))
check("proof not swallowed (toPV_apply)", by_name["toPV_apply"][0] == "by\n  fin_cases i <;> rfl", repr(by_name["toPV_apply"][0]))
check("proof not swallowed (last_one)", by_name["last_one"][0] == "trivial", repr(by_name["last_one"][0]))

# regression 2: @[attr] of the NEXT declaration must not leak into the proof
attr_src = '''lemma a : 1 = 1 := rfl

@[simp]
lemma b : 2 = 2 := rfl

noncomputable def c : Nat := 3
'''
spans2 = {d.name: proof for d, proof, _ in extract_decl_spans(attr_src)}
check("@[simp] not in proof", spans2["a"] == "rfl", repr(spans2["a"]))
check("def boundary after attrs", spans2["b"] == "rfl", repr(spans2["b"]))

# regression 3: Unicode identifiers in declaration names (freeSpace_ε₀ style)
uni_src = '''@[simp] lemma freeSpace_ε₀ (μ k : ℝ) : (freeSpace μ k).ε₀ = k⁻¹ := rfl

lemma other_ω_sq (n : ℕ) : n = n := rfl
'''
uni = {d.name: d for d in extract_decls(uni_src)}
check("unicode name kept", "freeSpace_ε₀" in uni, str(list(uni)))
check("unicode name binders clean",
      uni.get("freeSpace_ε₀") is not None and uni["freeSpace_ε₀"].binders == "(μ k : ℝ)",
      repr(uni.get("freeSpace_ε₀").binders if "freeSpace_ε₀" in uni else None))
check("ascii name still fine", "other_ω_sq" in uni)

# --- imports ---------------------------------------------------------------
imp_src = "import Mathlib\nimport Physlib.ClassicalMechanics\n/- import Fake -/\n"
check("imports parsed", imports_of(imp_src) == {"Mathlib", "Physlib.ClassicalMechanics"}, str(imports_of(imp_src)))

print()
if FAILS:
    print(f"{FAILS} FAILURES")
    sys.exit(1)
print("all tests passed")
