-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- CONGRUENTIA-BENCHMARK — the sign-off of a domain
/-! An accepted sign-off carries evidence exactly when its domain signed off. -/

namespace Proofs.SignOff

/-- What a sign-off names as its evidence. -/
inductive Evidence where
  | nothing
  | text (value : List Char)
  | other
deriving DecidableEq, Repr

/-- Why a sign-off is refused. -/
inductive Refusal where
  | wrongType
  | invalid
  | inconsistent
deriving DecidableEq, Repr

/-- An accepted sign-off. -/
structure Entry where
  signed : Bool
  evidence : Option (List Char)
deriving DecidableEq, Repr

/-- A SHA-256 in lower-case hexadecimal digits. -/
def digest (value : List Char) : Bool :=
  value.length == 64 && value.all fun c => ('0' ≤ c && c ≤ '9') || ('a' ≤ c && c ≤ 'f')

/-- The sign-off that a status and its evidence give. -/
def signOff (status : String) (evidence : Evidence) : Except Refusal Entry :=
  if status = "signed_off" then
    match evidence with
    | .text value => if digest value then .ok ⟨true, some value⟩ else .error .invalid
    | _ => .error .wrongType
  else if status = "pending" then
    match evidence with
    | .nothing => .ok ⟨false, none⟩
    | _ => .error .inconsistent
  else .error .invalid

/-- An accepted sign-off carries evidence exactly when its status is `signed_off`, and that evidence is
a digest. -/
theorem evidence_exact {status : String} {evidence : Evidence} {entry : Entry}
    (accepted : signOff status evidence = .ok entry) :
    (entry.signed = true ↔ status = "signed_off") ∧ (entry.evidence.isSome ↔ entry.signed = true) ∧
      ∀ value ∈ entry.evidence, digest value = true := by
  unfold signOff at accepted
  split at accepted
  · rename_i signed
    split at accepted
    · split at accepted
      · rename_i good
        simp only [Except.ok.injEq] at accepted
        subst accepted; simp [signed, good]
      · contradiction
    · contradiction
  · rename_i unsigned
    split at accepted
    · split at accepted
      · simp only [Except.ok.injEq] at accepted
        subst accepted; simp [unsigned]
      · contradiction
    · contradiction

end Proofs.SignOff
