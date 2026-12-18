/-
lean-extract: declaration + tactic-state extractor for Lean 4 projects.

Part of the lean-training-dataset extraction lane (see docs/extraction.md).
Target toolchain: leanprover/lean4:v4.36.0 (exact match required; the binary
must be run with `lake env` from the target project root).

Usage:
  lake env <this-project>/.lake/build/bin/extractor [OPTIONS] <file.lean>

Options:
  --tactics         record tactic-level goal states (goals before/after each tactic)
  --max-errors N    max error messages recorded per file (default 5)
  --max-tactics N   cap tactic steps recorded per declaration (default 0 = no cap)
  --out PATH        write JSON to PATH instead of stdout

Output: one JSON object describing the file and every declaration command
elaborated in it, with provenance fields (file, module, imports, line range).

Technique
---------
The file is re-elaborated from source with Lean's public frontend API
(`Lean.Parser.parseHeader`, `Lean.Elab.processHeader`, `Lean.Elab.Frontend.processCommand`).
Imports resolve from the target project's built oleans, so nothing is written
to the target checkout.

Declaration names come from diffing `Lean.Environment.constants` before/after
each command (authoritative; no fragile syntax parsing). Pretty-printed types
come from the elaborated environment. Tactic states come from
`Lean.Elab.TacticInfo` nodes (`goalsBefore`/`goalsAfter`), pretty-printed by
re-running the goal printer in the recorded metavariable contexts.

Credits: frontend bootstrap vendored from frenzymath/metalib
(https://github.com/frenzymath/metalib @ 3163e92, Apache-2.0); goal
pretty-printing adapted from frenzymath/jixia
(https://github.com/frenzymath/jixia, Apache-2.0).
-/
import Lean

-- The extractor's own elaboration warnings would otherwise pollute stdout when
-- run via `lean --run`; the runner uses --out, but keep stdout clean anyway.
set_option linter.unusedVariables false

open Lean Elab Parser Command Meta Tactic PrettyPrinter System

namespace Extract

/-! ## Vendored frontend bootstrap (metalib, Apache-2.0) -/

def handleHeader (header : TSyntax ``Parser.Module.header) (messages : MessageLog)
    (inputCtx : InputContext) (options : Options := {}) : IO Command.State := do
  initSearchPath (← findSysroot)
  let (env, messages) ← processHeader (leakEnv := true) header options messages inputCtx
  return Command.mkState env messages options

def loadFile (path : FilePath)
    (initState : TSyntax ``Parser.Module.header → MessageLog → InputContext → IO Command.State := handleHeader)
    : IO (Lean.Elab.Frontend.Context × Lean.Elab.Frontend.State) := do
  let input ← IO.FS.readFile path
  let inputCtx := mkInputContext input path.toString
  let (header, parserState, messages) ← parseHeader inputCtx
  let commandState ← initState header messages inputCtx
  return ({ inputCtx }, { commandState, parserState, cmdPos := parserState.pos, commands := #[] })

/-! ## Vendored tactic-state runners (metalib Info.lean, Apache-2.0) -/

namespace Lean.Elab.Tactic.TacticM
def runWithInfoBefore {α : Type} (ci : ContextInfo) (ti : TacticInfo) (x : TacticM α) : IO α :=
  { ci with mctx := ti.mctxBefore }.runMetaM {} <|
    x { elaborator := .anonymous, recover := false } |>.run' { goals := ti.goalsBefore }
    |>.run'

def runWithInfoAfter {α : Type} (ci : ContextInfo) (ti : TacticInfo) (x : TacticM α) : IO α :=
  { ci with mctx := ti.mctxAfter }.runMetaM {} <|
    x { elaborator := .anonymous, recover := false } |>.run' { goals := ti.goalsAfter }
    |>.run'
end Lean.Elab.Tactic.TacticM

/-! ## Source helpers -/

/-- Extract a byte range of a string as String (UTF-8 safe). -/
def byteSlice (s : String) (start stop : Nat) : String :=
  String.fromUTF8? (s.toUTF8.extract start stop) |>.getD ""

def isSpaceByte (b : UInt8) : Bool :=
  b.toNat == 0x20 || b.toNat == 0x09 || b.toNat == 0x0A || b.toNat == 0x0D

/-- Trim ASCII whitespace bytes (UTF-8 safe: whitespace is single-byte). -/
partial def trimBytes (bs : ByteArray) : ByteArray := Id.run do
  let mut start := 0
  let mut stop := bs.size
  while start < stop && isSpaceByte bs[start]! do start := start + 1
  while stop > start && isSpaceByte bs[stop - 1]! do stop := stop - 1
  pure (bs.extract start stop)

/-- Extract a byte range of a string as String (UTF-8 safe), trimmed. -/
def byteSliceTrimmed (s : String) (start stop : Nat) : String :=
  String.fromUTF8? (trimBytes (s.toUTF8.extract start stop)) |>.getD ""

/-- Byte offsets of the start of each line (1-based line numbers result). -/
partial def lineStartsAux (src : Array UInt8) (i : Nat) (acc : Array Nat) : Array Nat :=
  if i < src.size then
    if src[i]!.toNat == '\n'.toNat then
      lineStartsAux src (i + 1) (acc.push (i + 1))
    else
      lineStartsAux src (i + 1) acc
  else acc

def lineStartsOf (src : String) : Array Nat :=
  lineStartsAux src.toUTF8.data 0 #[0]

/-- 1-based line number for a byte offset. -/
def posToLine (starts : Array Nat) (byte : Nat) : Nat := Id.run do
  let mut lo := 0
  let mut hi := starts.size - 1
  while lo < hi do
    let mid := (lo + hi + 1) / 2
    if starts[mid]! ≤ byte then lo := mid else hi := mid - 1
  pure (lo + 1)

/-- Does `needle` occur in `hay` at byte position `i`? -/
def bytesMatchAt (hay needle : Array UInt8) (i : Nat) : Bool := Id.run do
  let mut ok := true
  let mut j := 0
  while ok && j < needle.size do
    ok := hay[i + j]! == needle[j]!
    j := j + 1
  pure ok

/-- Last index `i` with `i + needle.size ≤ upto` where needle occurs in hay. -/
partial def lastIndexOfBytes (hay needle : Array UInt8) (upto : Nat) : Option Nat := Id.run do
  if needle.size = 0 || upto < needle.size then pure none
  else do
    let mut best := none
    let mut i := 0
    while i + needle.size ≤ upto do
      if bytesMatchAt hay needle i then best := some i
      i := i + 1
    pure best

/-- First index `i ≥ startFrom` with `i + needle.size ≤ upto` where needle occurs in hay. -/
partial def indexOfBytesFrom (hay needle : Array UInt8) (startFrom upto : Nat) : Option Nat := Id.run do
  if needle.size = 0 || upto < needle.size || startFrom + needle.size > upto then pure none
  else do
    let mut i := startFrom
    let mut result := none
    while i + needle.size ≤ upto && result.isNone do
      if bytesMatchAt hay needle i then result := some i
      i := i + 1
    pure result

/-- Whitespace plus balanced `@[...]` attribute blocks only, in bs[start..stop)? -/
partial def isBlankAndAttrs (bs : Array UInt8) (start stop : Nat) : Bool := Id.run do
  let mut i := start
  let mut ok := true
  while ok && i < stop do
    let c := bs[i]!.toNat
    if c == ' '.toNat || c == '\t'.toNat || c == '\n'.toNat || c == '\r'.toNat then
      i := i + 1
    else if c == '['.toNat then
      -- skip balanced brackets
      let mut depth := 0
      while i < stop && ok do
        let c' := bs[i]!.toNat
        if c' == '['.toNat then depth := depth + 1
        else if c' == ']'.toNat then depth := depth - 1
        i := i + 1
        if depth == 0 then break
      if depth != 0 then ok := false
    else
      ok := false
  pure ok

/-- Find the docstring immediately preceding byte offset `declStart` in `src`.
    Handles `@[...]` attributes between docstring and declaration. Conservative:
    returns none when anything else sits in between. -/
def findDocstring (src : String) (declStart : Nat) : Option String :=
  let hay := src.toUTF8
  let hayArr := hay.data
  let openNeedle := "/--".toUTF8.data
  let closeNeedle := "-/".toUTF8.data
  if let some openIdx := lastIndexOfBytes hayArr openNeedle declStart then
    if let some closeIdx := indexOfBytesFrom hayArr closeNeedle (openIdx + openNeedle.size) hay.size then
      let closeEnd := closeIdx + closeNeedle.size
      if closeEnd > declStart then none
      else if isBlankAndAttrs hayArr closeEnd declStart then
        let body := hay.extract (openIdx + openNeedle.size) closeIdx
        some (String.fromUTF8? (trimBytes body) |>.getD "")
      else
        none
    else
      none
  else
    none

/-- If `text` begins (after whitespace) with a `/-- ... -/` docstring, return it
    together with the remaining text; else `(none, text)`. -/
def extractLeadingDocstring (text : String) : Option String × String := Id.run do
  let bs := text.toUTF8.data
  let openN := "/--".toUTF8.data
  let closeN := "-/".toUTF8.data
  -- find the first "/--" block in the text (usually at the start; it may follow
  -- a `set_option ... in` wrapper or attributes)
  let i := (indexOfBytesFrom bs openN 0 bs.size).getD bs.size
  let atStart := Id.run do
    let mut j := 0
    while j < bs.size do
      let c := bs[j]!.toNat
      if c == ' '.toNat || c == '\t'.toNat || c == '\n'.toNat || c == '\r'.toNat then
        j := j + 1
      else
        break
    pure (j == i)
  if i ≥ bs.size then pure (none, text)
  else if !atStart then
    -- docstring not at the very start: extract it, but keep the full text as
    -- the statement source (removing it would lose the wrapper context)
    let mut j := i + openN.size
    let mut closeIdx := none
    while j + closeN.size ≤ bs.size && closeIdx.isNone do
      if bs[j]? == closeN[0]? && bs[j+1]? == closeN[1]? then closeIdx := some j
      j := j + 1
    match closeIdx with
    | none => pure (none, text)
    | some ci =>
      let body := String.fromUTF8? (trimBytes (text.toUTF8.extract (i + openN.size) ci)) |>.getD ""
      pure (some body, text)
  else
    let mut j := i + openN.size
    let mut closeIdx := none
    while j + closeN.size ≤ bs.size && closeIdx.isNone do
      if bs[j]? == closeN[0]? && bs[j+1]? == closeN[1]? then closeIdx := some j
      j := j + 1
    match closeIdx with
    | none => pure (none, text)
    | some ci =>
      let body := String.fromUTF8? (trimBytes (text.toUTF8.extract (i + openN.size) ci)) |>.getD ""
      pure (some body, byteSlice text (ci + closeN.size) bs.size)

/-- Split a declaration command's source text at the first top-level `:=`,
    skipping brackets, strings and comments. Returns (statement?, proof?). -/
def splitStatementProof (text : String) : Option String × Option String := Id.run do
  let bs := text.toUTF8.data
  let mut depth := 0
  let mut i := 0
  let mut splitAt := none
  while i < bs.size && splitAt.isNone do
    let c := bs[i]!.toNat
    if c == '('.toNat || c == '['.toNat || c == '{'.toNat then
      depth := depth + 1; i := i + 1
    else if c == ')'.toNat || c == ']'.toNat || c == '}'.toNat then
      depth := depth - 1; i := i + 1
    else if c == '"'.toNat then
      -- string literal (handle multi-line and escapes)
      i := i + 1
      let mut inStr := true
      while inStr && i < bs.size do
        let c' := bs[i]!.toNat
        if c' == '\\'.toNat then i := i + 2
        else if c' == '"'.toNat then inStr := false
        else i := i + 1
    else if c == '-'.toNat && i + 1 < bs.size && bs[i+1]!.toNat == '-'.toNat then
      while i < bs.size && bs[i]!.toNat != '\n'.toNat do i := i + 1
    else if c == '/'.toNat && i + 1 < bs.size && bs[i+1]!.toNat == '-'.toNat then
      -- block comment (no nesting support; conservative)
      i := i + 2
      let mut inCom := true
      while inCom && i + 1 < bs.size do
        if bs[i]!.toNat == '-'.toNat && bs[i+1]!.toNat == '/'.toNat then
          inCom := false; i := i + 2
        else i := i + 1
    else if c == ':'.toNat && i + 1 < bs.size && bs[i+1]!.toNat == '='.toNat && depth == 0 then
      splitAt := some i
    else
      i := i + 1
  match splitAt with
  | none => (some text, none)
  | some idx =>
      (some (byteSliceTrimmed text 0 idx),
       some (byteSliceTrimmed text (idx + 2) text.toUTF8.data.size))

/-! ## JSON helpers -/

def jsonStr (s : String) : Json := Json.str s
def jsonOptStr (o : Option String) : Json :=
  match o with
  | none => Json.null
  | some s => Json.str s
def jsonArr (xs : Array Json) : Json := Json.arr xs
def jsonObj (xs : Array (String × Json)) : Json := Json.mkObj xs.toList

/-! ## Goal pretty printing (adapted from jixia Analyzer/Goal.lean, Apache-2.0) -/

def printContext (maxVars : Nat := 80) : MetaM (Array (String × String × Option String)) := do
  let lctx ← getLCtx
  let lctx : LocalContext := lctx.sanitizeNames.run' { options := ← getOptions }
  let mut context : Array (String × String × Option String) := #[]
  for ldecl in lctx do
    if ldecl.isImplementationDetail then continue
    if context.size ≥ maxVars then break
    match ldecl with
    | .cdecl _ id name type _bi .. =>
      let type ← instantiateMVars type
      context := context.push
        (id.name.simpMacroScopes.toString, (← PrettyPrinter.ppExpr type).pretty, none)
    | .ldecl _ id name type value .. =>
      let type ← instantiateMVars type
      let value? ← try pure (some (← PrettyPrinter.ppExpr value).pretty) catch _ => pure none
      context := context.push
        (id.name.simpMacroScopes.toString, (← PrettyPrinter.ppExpr type).pretty, value?)
  return context

def goalToJson (goal : MVarId) : MetaM Json := do
  let tag ← goal.getTag
  let type ← goal.getType
  let context ← goal.withContext do printContext
  let typePP ← try pure (← PrettyPrinter.ppExpr type) catch _ => pure (Std.Format.text "<pp failed>")
  let ppFmt ← try pure (← Meta.ppGoal goal) catch _ => pure (Std.Format.text "<pp failed>")
  return jsonObj #[
    ("tag", jsonStr tag.toString),
    ("type", jsonStr typePP.pretty),
    ("context", jsonArr (context.map fun (n, t, v) =>
      jsonObj #[("name", jsonStr n), ("type", jsonStr t), ("value?", jsonOptStr v)])),
    ("pp", jsonStr ppFmt.pretty)
  ]

/-! ## Records -/

structure TacticStep where
  tactic : String
  rangeStart : Nat
  rangeEnd : Nat
  line : Nat
  goalsBefore : Array Json
  goalsAfter : Array Json

structure DeclRec where
  name? : Option String
  namesAdded : Array String
  kind : String          -- command keyword, e.g. "theorem"
  envKind : String       -- from ConstantInfo: theorem/definition/axiom/...
  rangeStart : Nat
  rangeEnd : Nat
  lineStart : Nat
  lineEnd : Nat
  docstring? : Option String
  statement? : Option String
  proof? : Option String
  typePP? : Option String
  hasSorryText : Bool
  tacticSteps : Array TacticStep

structure FileAcc where
  declarations : Array DeclRec := #[]
  commandCount : Nat := 0
  errorCount : Nat := 0
  warningCount : Nat := 0
  errors : Array String := #[]

/-! ## Declaration helpers -/

def envKindStr (ci : ConstantInfo) : String :=
  match ci with
  | .thmInfo _ => "theorem"
  | .defnInfo _ => "definition"
  | .opaqueInfo _ => "opaque"
  | .axiomInfo _ => "axiom"
  | .ctorInfo _ => "constructor"
  | .recInfo _ => "recursor"
  | .quotInfo _ => "quotient"
  | _ => "other"

/-- Heuristic primary name when a command adds several constants
    (structures/inductives add constructors and friends):
    the shortest name that no other added name extends with `.`. -/
def primaryName (names : Array Name) : Option Name := Id.run do
  let mut best : Option Name := none
  for n in names do
    let ns := toString n
    let mut ok := true
    for m in names do
      let ms := toString m
      if ns != ms && ns.startsWith (ms ++ ".") then ok := false
    if ok then
      match best with
      | none => best := some n
      | some b => if ns.length < (toString b).length then best := some n
  pure best

def kindToString (k : Name) : String :=
  let s := toString k
  -- "Lean.Parser.Command.theorem" → "theorem"
  let pfx := "Lean.Parser.Command."
  if s.startsWith pfx then byteSlice s pfx.toUTF8.data.size s.toUTF8.data.size
  else if s.startsWith "Command." then byteSlice s 8 s.toUTF8.data.size
  else s

def isDeclKindNode (k : Name) : Bool :=
  k == ``Lean.Parser.Command.theorem || k == ``Lean.Parser.Command.definition ||
  k == ``Lean.Parser.Command.abbrev || k == ``Lean.Parser.Command.instance ||
  k == ``Lean.Parser.Command.structure || k == ``Lean.Parser.Command.inductive ||
  k == ``Lean.Parser.Command.coinductive || k == ``Lean.Parser.Command.axiom ||
  k == ``Lean.Parser.Command.opaque || k == ``Lean.Parser.Command.example ||
  -- Mathlib's `lemma` is a parser command with the BARE node kind `lemma`
  -- (not namespaced under Lean.Parser.Command); without this, wrapped
  -- `set_option ... in lemma ...` commands fell back to kind "in".
  k == `lemma

/-- The actual declaration keyword: `Command.declaration` nodes wrap
    `[declModifiers, <kind>]` (Lean ≥ 4.3x layout); `class` parses as `structure`
    with a `classTk` first token. Wrapper commands (e.g. `set_option ... in <decl>`)
    are unwrapped by searching children for a declaration-kind node. -/
partial def declKindFromStx (stx : Syntax) (depth : Nat := 0) : String :=
  let k := stx.getKind
  if k == ``Lean.Parser.Command.declaration then
    let args := stx.getArgs
    if args.size ≥ 2 then
      let decl := args[1]!
      let dk := decl.getKind
      if dk == ``Lean.Parser.Command.structure then
        let dargs := decl.getArgs
        if dargs.size ≥ 1 && dargs[0]!.getKind == ``Lean.Parser.Command.classTk then
          "class"
        else
          kindToString dk
      else
        kindToString dk
    else
      "declaration"
  else if isDeclKindNode k then
    kindToString k
  else if depth < 4 then
    -- wrapper command (set_option ... in ..., etc.): find the declaration inside;
    -- returns "" when no declaration-kind node is found
    Id.run do
      let mut found := ""
      for child in stx.getArgs do
        if found.isEmpty then
          found := declKindFromStx child (depth + 1)
      pure found
  else
    ""


/-! ## Tactic collection -/

def collectSteps (trees : Array InfoTree) (maxTactics : Nat) : IO (Array TacticStep) := do
  let ref ← IO.mkRef (#[] : Array TacticStep)
  -- Goal printing re-runs the printer in recorded metavariable contexts; for a
  -- few tactics (e.g. universe-polymorphic order-notation instances) that state
  -- is inconsistent and the printer throws. Never let one bad tactic kill the
  -- whole file: fall back to the tactic text with empty goal lists.
  let safeGoals (action : IO (List Json)) : IO (List Json) :=
    try action catch _ => pure ([] : List Json)
  for tree in trees do
    _ ← tree.visitM (postNode := fun ci info _children _results => do
      match info with
      | .ofTacticInfo ti =>
          let tacticTxt ← try pure ti.stx.prettyPrint.pretty catch _ => pure "<tactic pp failed>"
          let rng := ti.stx.getRange?
          let before ← safeGoals do
            Lean.Elab.Tactic.TacticM.runWithInfoBefore ci ti
              (ti.goalsBefore.mapM fun g => do pure (← goalToJson g))
          let after ← safeGoals do
            Lean.Elab.Tactic.TacticM.runWithInfoAfter ci ti
              (ti.goalsAfter.mapM fun g => do pure (← goalToJson g))
          ref.modify fun s => s.push {
            tactic := tacticTxt,
            rangeStart := rng.map (·.start.byteIdx) |>.getD 0,
            rangeEnd := rng.map (·.stop.byteIdx) |>.getD 0,
            line := 0, -- filled by caller (needs line starts)
            goalsBefore := before.toArray,
            goalsAfter := after.toArray,
          }
          pure ()
      | _ => pure ())
  let steps ← ref.get
  let steps := if maxTactics > 0 && steps.size > maxTactics then
    steps.toList.take maxTactics |>.toArray
  else
    steps
  return steps

/-- Manual InfoTree walk: first CommandInfo node's syntax, if any. -/
partial def commandStxInTree (tree : InfoTree) : Option Syntax := Id.run do
  match tree with
  | .context _ t => pure (commandStxInTree t)
  | .node i children =>
      match i with
      | .ofCommandInfo ci => pure (some ci.stx)
      | _ =>
        let mut found := none
        for child in children.toArray do
          if found.isNone then
            found := commandStxInTree child
        pure found
  | .hole _ => pure none

def firstCommandStx (trees : Array InfoTree) : Option Syntax := Id.run do
  let mut found := none
  for tree in trees do
    if found.isNone then
      found := commandStxInTree tree
  pure found

/-! ## Main extraction loop -/

def isDeclKind (k : Name) : Bool :=
  k == ``Command.theorem || k == ``Command.definition || k == ``Command.abbrev ||
  k == ``Command.instance || k == ``Command.structure || k == ``Command.inductive ||
  k == ``Command.coinductive || k == ``Command.axiom || k == ``Command.opaque ||
  k == ``Command.example

/-- Process one command: diff envs, extract record, collect tactic steps. -/
def processOneCommand (src : String) (starts : Array Nat)
    (tactics : Bool) (maxErrors maxTactics : Nat)
    (acc : IO.Ref FileAcc)
    (envBefore envAfter : Environment)
    (trees : Array InfoTree)
    (messages : MessageLog) : Lean.Elab.Frontend.FrontendM Unit := do
  -- messages
  let mut errCount := 0
  let mut warnCount := 0
  let mut errs := #[]
  for m in messages.toList do
    match m.severity with
    | .error =>
      errCount := errCount + 1
      if errs.size < maxErrors then
        let kindName := m.kind
        errs := errs.push s!"line {m.pos.line + 1} [{kindName}]"
    | .warning => warnCount := warnCount + 1
    | .information => pure ()
  acc.modify fun a =>
    { a with
      errorCount := a.errorCount + errCount,
      warningCount := a.warningCount + warnCount,
      errors := a.errors ++ errs }

  -- env diff: which constants did this command add?
  let mut added : Array (Name × ConstantInfo) := #[]
  for (n, ci) in envAfter.constants do
    if (envBefore.find? n).isNone then
      added := added.push (n, ci)

  -- command syntax (first CommandInfo node in the trees)
  let cmdStx? := firstCommandStx trees
  let kind? := cmdStx?.map fun s =>
    let r := declKindFromStx s
    if r.isEmpty then kindToString s.getKind else r
  let isExample := kind? == some "example"
  if added.isEmpty && !isExample then
    return ()

  -- source range + text
  let range? := cmdStx?.bind Syntax.getRange?
  match range? with
  | none =>
      -- no syntax info (should be rare): still record names with empty text
      let names := added.map (toString ∘ Prod.fst)
      acc.modify fun a => { a with declarations := a.declarations.push {
        name? := primaryName (added.map Prod.fst) |>.map toString,
        namesAdded := names,
        kind := kind?.getD "unknown",
        envKind := if added.size > 0 then envKindStr added[0]!.2 else kind?.getD "other",
        rangeStart := 0, rangeEnd := 0, lineStart := 0, lineEnd := 0,
        docstring? := none, statement? := none, proof? := none, typePP? := none,
        hasSorryText := false, tacticSteps := #[] } }
  | some rng =>
      let startB := rng.start.byteIdx
      let stopB := rng.stop.byteIdx
      let cmdText := byteSlice src startB stopB
      let lineStart := posToLine starts startB
      let lineEnd := posToLine starts (min stopB (src.toUTF8.data.size - 1))
      let (docstringIn?, cmdText') := extractLeadingDocstring cmdText
      let docstring? := if docstringIn?.isSome then docstringIn? else findDocstring src startB
      let (statement?, proof?) := splitStatementProof cmdText'
      let names := added.map Prod.fst
      let name? := primaryName names |>.map toString
      let envKind := if added.size > 0 then envKindStr added[0]!.2 else kind?.getD "other"
      -- pretty-printed type from the environment
      let typePP? ← match primaryName names with
        | none => pure none
        | some n => match envAfter.find? n with
          | none => pure none
          | some ci =>
            try
              let f ← Lean.Elab.Frontend.runCommandElabM do liftTermElabM (PrettyPrinter.ppExpr ci.type)
              pure (some f.pretty)
            catch _ => pure none
      -- tactic steps
      let steps ← if tactics then collectSteps trees maxTactics else pure #[]
      let steps := steps.map fun s => { s with line := posToLine starts s.rangeStart }
      let sorryNeedle := "sorry".toUTF8.data
      let proofBs := (proof?.getD cmdText).toUTF8.data
      let hasSorry := (indexOfBytesFrom proofBs sorryNeedle 0 proofBs.size).isSome
      acc.modify fun a => { a with declarations := a.declarations.push {
        name?, namesAdded := names.map toString,
        kind := kind?.getD "unknown",
        envKind,
        rangeStart := startB, rangeEnd := stopB, lineStart, lineEnd,
        docstring?, statement?, proof?, typePP?,
        hasSorryText := hasSorry,
        tacticSteps := steps } }

partial def commandLoop (src : String) (starts : Array Nat)
    (tactics : Bool) (maxErrors maxTactics : Nat) (acc : IO.Ref FileAcc)
    : Lean.Elab.Frontend.FrontendM Unit := do
  let envBefore := (← Lean.Elab.Frontend.getCommandState).env
  let done ← Lean.Elab.Frontend.processCommand
  let st ← Lean.Elab.Frontend.getCommandState
  let envAfter := st.env
  let trees := st.infoState.trees.toArray
  let messages := st.messages
  processOneCommand src starts tactics maxErrors maxTactics acc envBefore envAfter trees messages
  acc.modify fun a => { a with commandCount := a.commandCount + 1 }
  unless done do
    commandLoop src starts tactics maxErrors maxTactics acc

/-- Derive a module name from a relative .lean path (fallback when the search path
    cannot resolve it). -/
def deriveModuleName (p : FilePath) : Option Name := Id.run do
  let s := p.toString
  if s.startsWith "/" || !s.endsWith ".lean" then pure none
  else do
    let base := byteSlice s 0 (s.toUTF8.data.size - 5)
    let base := if base.startsWith "./" then byteSlice base 2 base.toUTF8.data.size else base
    if base.isEmpty then pure none
    else
      let mut out : String := ""
      for c in base do
        out := out ++ (if c == '/' then "." else toString c)
      if out.isEmpty || out.any (fun c => c.isWhitespace) then pure none
      else pure (some (Name.str Name.anonymous out))

def resolveModuleName (path : FilePath) : IO (Option Name) := do
  try
    let sp ← Lean.getSrcSearchPath
    match ← Lean.searchModuleNameOfFileName path sp with
    | some m => pure (some m)
    | none => pure (deriveModuleName path)
  catch _ => pure (deriveModuleName path)

def extractFile (path : FilePath) (tactics : Bool) (maxErrors maxTactics : Nat) : IO Json := do
  let t0 ← IO.monoMsNow
  let src ← IO.FS.readFile path
  let starts := lineStartsOf src
  let (context, state) ← loadFile path
  let acc ← IO.mkRef ({ } : FileAcc)
  let ((), finalState) ← (commandLoop src starts tactics maxErrors maxTactics acc) context
    |>.run state
  let a ← acc.get
  let env := finalState.commandState.env
  let modName? ← resolveModuleName path
  let env := match modName? with
    | some m => env.setMainModule m
    | none => env
  let imports := env.header.imports.map (toString ∘ Import.module)
  let declsJson := a.declarations.map fun d => jsonObj #[
    ("name?", jsonOptStr d.name?),
    ("names_added", jsonArr (d.namesAdded.map jsonStr)),
    ("kind", jsonStr d.kind),
    ("env_kind", jsonStr d.envKind),
    ("range", jsonArr #[Json.num d.rangeStart, Json.num d.rangeEnd]),
    ("line_start", Json.num d.lineStart),
    ("line_end", Json.num d.lineEnd),
    ("docstring?", jsonOptStr d.docstring?),
    ("statement?", jsonOptStr d.statement?),
    ("proof?", jsonOptStr d.proof?),
    ("type_pp?", jsonOptStr d.typePP?),
    ("has_sorry_text", Json.num (if d.hasSorryText then 1 else 0)),
    ("tactic_steps", jsonArr (d.tacticSteps.map fun s => jsonObj #[
      ("tactic", jsonStr s.tactic),
      ("range", jsonArr #[Json.num s.rangeStart, Json.num s.rangeEnd]),
      ("line", Json.num s.line),
      ("goals_before", jsonArr s.goalsBefore),
      ("goals_after", jsonArr s.goalsAfter)])),
  ]
  let t1 ← IO.monoMsNow
  return jsonObj #[
    ("tool", jsonStr "lean-extract"),
    ("lean_version", jsonStr Lean.versionString),
    ("file", jsonStr path.toString),
    ("module", jsonStr (toString env.header.mainModule)),
    ("imports", jsonArr (imports.map jsonStr)),
    ("command_count", Json.num a.commandCount),
    ("declaration_count", Json.num a.declarations.size),
    ("error_count", Json.num a.errorCount),
    ("warning_count", Json.num a.warningCount),
    ("errors", jsonArr (a.errors.map jsonStr)),
    ("declarations", jsonArr declsJson),
    ("elapsed_ms", Json.num (t1 - t0)),
  ]

def main (args : List String) : IO UInt32 := do
  -- Required on Lean ≥ 4.3x: importModules (loadExts := true), used by
  -- processHeader, needs initializers of imported modules to be enabled first.
  unsafe enableInitializersExecution
  let mut tactics := false
  let mut maxErrors := 5
  let mut maxTactics := 0
  let mut outPath : Option FilePath := none
  let mut file : Option FilePath := none
  let mut i := 0
  while i < args.length do
    match args[i]! with
    | "--tactics" => tactics := true
    | "--max-errors" => i := i + 1; maxErrors := (args[i]!.toNat?).getD 5
    | "--max-tactics" => i := i + 1; maxTactics := (args[i]!.toNat?).getD 0
    | "--out" => i := i + 1; outPath := some (FilePath.mk args[i]!)
    | s =>
      if s.startsWith "-" then
        IO.eprintln s!"unknown option {s}"
        return 1
      else
        file := some (FilePath.mk s)
    i := i + 1
  let some f := file
    | IO.eprintln "usage: extractor [--tactics] [--max-errors N] [--max-tactics N] [--out PATH] FILE"
      return 1
  let json ← extractFile f tactics maxErrors maxTactics
  let txt := json.compress
  match outPath with
  | none => IO.println txt
  | some p => IO.FS.withFile p .write fun h => h.putStrLn txt
  return 0

end Extract

/-- Top-level entry point for `lean --run Extract.lean ...` usage. -/
def main (args : List String) : IO UInt32 := Extract.main args
