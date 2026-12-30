-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- CONGRUENTIA-BENCHMARK — the proved functions, applied to the cases of the tests
import Proofs.Canonical
import Proofs.Citation
import Proofs.ExitCode
import Proofs.Integers
import Proofs.Order
import Proofs.RowId
import Proofs.SignOff
import Proofs.Slug

/-! The proved functions, applied to small complete families of inputs: one JSON array with a line for each case.

The tests of the package give the same inputs to the functions of the package and compare the answers.
-/

open Proofs Proofs.Canonical

/-- One line: the family, what is given and the answer. -/
def line (family : String) (question answer : Value) : Value :=
  .object [("family", .string family), ("given", question), ("answer", answer)]

/-- Every list of at most this length over an alphabet, the shorter ones first. -/
def lists {α : Type} (alphabet : List α) : Nat → List (List α)
  | 0 => [[]]
  | length + 1 =>
    [] :: (lists alphabet length).flatMap fun shorter => alphabet.map fun letter => letter :: shorter

/-- Every order of a list. -/
def orders {α : Type} : List α → List (List α)
  | [] => [[]]
  | first :: rest => (orders rest).flatMap fun order =>
      (List.range (order.length + 1)).map fun place => order.take place ++ first :: order.drop place

def strings (texts : List String) : Value := .array (texts.map .string)

def ofChars (text : List Char) : String := String.ofList text

/-- A refusal has no answer but its name. -/
def refused (code : String) : Value := .object [("refused", .string code)]

/-! ### Canonical texts

An object is written as the list of its members, so that the file keeps the order in which they are given. -/

/-- A value with its objects as lists of members under the key `members`. -/
partial def spelled : Value → Value
  | .array items => .array (items.map spelled)
  | .object entries => .object [("members", .array (entries.map fun (key, value) =>
      .array [.string key, spelled value]))]
  | scalar => scalar

def canonicalCase (value : Value) : Value :=
  line "canonical" (spelled value) (match canonical value with
    | some text => .string text
    | none => .null)

def character (code : Nat) : String := String.singleton (Char.ofNat code)

/-- Keys whose order in UTF-16 code units differs from the order of their code points. -/
def keys : List String := ["b", "", character 0x10000, character 0xE000]

def number (n : Nat) : Value := .integer (Int.ofNat n)

def orderCases : List Value :=
  (orders keys).map fun order =>
    canonicalCase (.object (order.zipIdx.map fun (key, place) => (key, number place)))

def nestedOrderCases : List Value :=
  let inner := orders [("y", Value.null), ("x", .boolean true), ("xy", .array [])]
  inner.flatMap fun first => [canonicalCase (.array [.object [("k", .object first), ("a", .boolean false)]]),
    canonicalCase (.object [("a", .array [.object first, .string ""]), ("A", number 0)])]

def characterCases : List Value :=
  (List.range 0x24 ++ [0x2F, 0x5C, 0x7F, 0x80, 0xFF, 0x2028, 0xD7FF, 0xE000, 0xFFFF, 0x10000, 0x10FFFF]).map
    fun code => canonicalCase (.object [(character code, .string (character code))])

def integerCases : List Value :=
  [0, 1, -1, 10, integerLimit, integerLimit + 1, -integerLimit, -integerLimit - 1].map fun value =>
    canonicalCase (.object [("n", .array [.string (toString value)]),
      ("text", if -integerLimit ≤ value ∧ value ≤ integerLimit then .integer value else .null)])

/-- Lists inside lists; the number says how many. -/
def nested : Nat → Value
  | 0 => .null
  | depth + 1 => .array [nested depth]

def depthCases : List Value :=
  [0, 1, 62, 63, 64, 65].map fun depth =>
    line "depth" (number depth) (.boolean (canonical (nested depth)).isSome)

/-! ### Integers as texts -/

def digitOf (c : Char) : Fin 10 := Fin.ofNat 10 (c.toNat - '0'.toNat)

def integerCase (text : String) : Value :=
  let negative := text.toList.head? = some '-'
  let digits := (if negative then text.toList.drop 1 else text.toList).map digitOf
  line "integer" (.string text) (match Integers.read negative digits with
    | some value => .integer value
    | none => refused "integer_out_of_range")

def integerTexts : List String :=
  let sizes := ["0", "1", "9", "10", "99", "1000000000000000", "9007199254740990", "9007199254740991",
    "9007199254740992", "9999999999999999", "10000000000000000", "90071992547409910",
    String.ofList (List.replicate 4301 '9')]
  sizes ++ sizes.map fun text => "-" ++ text

/-- Integers given to the canonical text by their digits, because the file itself holds none outside the range. -/
def writtenCases : List Value :=
  [0, 1, -1, 10, integerLimit, integerLimit + 1, -integerLimit, -integerLimit - 1, 10 * integerLimit].map
    fun value => line "written" (.string (toString value)) (match canonical (.integer value) with
      | some text => .string text
      | none => .null)

/-! ### Exit codes -/

def codes : List Nat := [0, 2, 3, 4]

def exitCases : List Value :=
  codes.flatMap fun code =>
    [true, false].map (fun written => line "report"
      (.object [("code", number code), ("written", .boolean written)]) (number (ExitCode.emit written code))) ++
    [("absent", ExitCode.Output.absent), ("failing", .failing), ("working", .working)].map
      fun (name, output) => line "process"
        (.object [("code", number code), ("output", .string name)]) (number (ExitCode.run output code))

/-! ### The catalogue -/

def rowOf (domain : String) : Citation.Row := ⟨domain ++ "/lattice-sweep/observables", domain⟩

def rows : List Citation.Row := ["alpha", "beta", "gamma"].map rowOf

def signed : List String := ["alpha", "gamma"]

def citationCases : List Value :=
  (lists ((rows.map (·.id)) ++ ["delta/lattice-sweep/observables"]) 3).map fun ids =>
    line "citation" (.object [("rows", strings (rows.map (·.id))), ("signed", strings signed), ("ids", strings ids)])
      (match Citation.cite rows signed ids with
        | .ok cited => strings (cited.map (·.id))
        | .error .empty => refused "empty_citation"
        | .error .repeated => refused "duplicate_row_citation"
        | .error .unknown => refused "unknown_row_id"
        | .error .unsigned => refused "domain_not_signed_off")

def orderAnswer : Except Order.Refusal Unit → Value
  | .ok () => .boolean true
  | .error .repeated => .string "repeated"
  | .error .unsorted => .string "unsorted"
  | .error .undeclared => .string "undeclared"
  | .error .uncovered => .string "uncovered"

/-- A hyphen comes before a digit and a digit before a letter. -/
def names : List String := ["a", "a-b", "a0", "ab"]

def namesCases : List Value :=
  (lists names 3).map fun order => line "names" (strings order) (orderAnswer (Order.check order))

def subsets : List String → List (List String)
  | [] => [[]]
  | first :: rest => (subsets rest).flatMap fun part => [part, first :: part]

def coverageCases : List Value :=
  (subsets ["a", "b", "c"]).flatMap fun declared => (subsets ["a", "b", "c"]).map fun covered =>
    line "coverage" (.object [("declared", strings declared), ("rows", strings covered)])
      (orderAnswer (Order.cover declared covered))

/-- The letters of these labels are ASCII, where one table gives the lower-case letter. -/
def slugOf (label : String) : String := ofChars (Slug.slug (label.toList.map Char.toLower))

def labels : List String :=
  (lists ['B', '0', '-', ' '] 4).map ofChars ++
  [58, 59, 60, 61].flatMap (fun length => ["", "-", "--", "x", "-x", "x-", " y"].map fun ending =>
    ofChars (List.replicate length 'a') ++ ending) ++
  ["Circuit simulation (FIELDS, ANALOG)", "a/b", "[a]`{z}@Z", "9:;/0"]

def slugCases : List Value :=
  labels.map fun label => line "slug" (.string label) (.string (slugOf label))

def rowIdCases : List Value :=
  ["a", "a-b", "b"].flatMap fun domain => ["Lattice sweep", "b", "A B"].flatMap fun label =>
    ["nesting", "rights"].map fun field =>
      line "row_id" (.object [("domain", .string domain), ("case_kind", .string label), ("field", .string field)])
        (.string (ofChars (RowId.rowId domain.toList (slugOf label).toList field.toList)))

def evidences : List (Value × SignOff.Evidence) :=
  let text := fun value : String => (Value.string value, SignOff.Evidence.text value.toList)
  let digits := fun (length : Nat) (c : Char) => String.ofList (List.replicate length c)
  [(.null, .nothing), text (digits 64 'e'), text (digits 64 '0'), text (digits 63 'e'), text (digits 65 'e'),
    text (digits 64 'E'), text (digits 64 'g'), text "", (number 7, .other), (.array [], .other)]

def signOffCases : List Value :=
  ["signed_off", "pending", "", "Pending"].flatMap fun status => evidences.map fun (shown, evidence) =>
    line "sign_off" (.object [("status", .string status), ("evidence", shown)])
      (match SignOff.signOff status evidence with
        | .ok entry => .object [("signed", .boolean entry.signed),
            ("evidence", match entry.evidence with | some value => .string (ofChars value) | none => .null)]
        | .error .wrongType => refused "wrong_type"
        | .error .invalid => refused "invalid_value"
        | .error .inconsistent => refused "sign_off_inconsistent")

def cases : List Value :=
  orderCases ++ nestedOrderCases ++ characterCases ++ depthCases ++ integerTexts.map integerCase ++ writtenCases ++
    exitCases ++
    citationCases ++ namesCases ++ coverageCases ++ slugCases ++ rowIdCases ++ signOffCases

/-- One JSON array, with a line for each case. -/
def main : IO UInt32 := do
  match (cases.map canonical).mapM id with
  | some texts => IO.println s!"[\n{",\n".intercalate texts}\n]"; return 0
  | none => IO.eprintln "a case has no canonical text"; return 1
