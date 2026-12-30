-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- CONGRUENTIA-BENCHMARK — names in their order and the domains of the rows
/-! Names that are unique and sorted have one order, and a covered list of domains is complete. -/

namespace Proofs.Order

/-- Why a list of names is refused. -/
inductive Refusal where
  | repeated
  | unsorted
  | undeclared
  | uncovered
deriving DecidableEq, Repr

/-- A list of names is accepted when it repeats nothing and stands in the order of code points. -/
def check (names : List String) : Except Refusal Unit :=
  if names.eraseDups.length ≠ names.length then .error .repeated
  else if names ≠ names.mergeSort (fun a b => decide (a ≤ b)) then .error .unsorted
  else .ok ()

/-- Every row names a declared domain, and every declared domain has a row. -/
def cover (declared rows : List String) : Except Refusal Unit :=
  if rows.any (fun domain => !declared.contains domain) then .error .undeclared
  else if declared.any (fun domain => !rows.contains domain) then .error .uncovered
  else .ok ()

theorem eraseDups_length_le (names : List String) : names.eraseDups.length ≤ names.length := by
  match names with
  | [] => simp
  | name :: rest =>
    rw [List.eraseDups_cons, List.length_cons, List.length_cons]
    have shorter := List.length_filter_le (fun b => !b == name) rest
    have bound := eraseDups_length_le (rest.filter fun b => !b == name)
    omega
termination_by names.length
decreasing_by
  have := List.length_filter_le (fun b => !b == name) rest
  simp only [List.length_cons]; omega

/-- Counting the different names finds every repetition. -/
theorem eraseDups_length_iff (names : List String) :
    names.eraseDups.length = names.length ↔ names.Nodup := by
  match names with
  | [] => simp
  | name :: rest =>
    rw [List.eraseDups_cons, List.length_cons, List.length_cons, List.nodup_cons]
    have shorter := List.length_filter_le (fun b => !b == name) rest
    have bound := eraseDups_length_le (rest.filter fun b => !b == name)
    constructor
    · intro same
      have full : (rest.filter fun b => !b == name).length = rest.length := by omega
      have all := List.length_filter_eq_length_iff.mp full
      have unchanged := List.filter_eq_self.mpr all
      refine ⟨?_, ?_⟩
      · intro inside; simpa using all name inside
      · apply (eraseDups_length_iff rest).mp
        rw [unchanged] at same; omega
    · rintro ⟨fresh, unique⟩
      have unchanged : rest.filter (fun b => !b == name) = rest := by
        apply List.filter_eq_self.mpr
        intro b inside
        simp only [Bool.not_eq_true', beq_eq_false_iff_ne]
        rintro rfl; exact fresh inside
      rw [unchanged, (eraseDups_length_iff rest).mpr unique]

theorem sorted_of_check {names : List String} (same : names = names.mergeSort (fun a b => decide (a ≤ b))) :
    names.Pairwise (· ≤ ·) := by
  have sorted := List.pairwise_mergeSort (le := fun a b : String => decide (a ≤ b))
    (fun a b c h k => by simp only [decide_eq_true_eq] at *; exact Std.le_trans h k)
    (fun a b => by simp only [Bool.or_eq_true, decide_eq_true_eq]; exact Std.le_total) names
  rw [← same] at sorted
  exact sorted.imp (by simp)

/-- A list of names is accepted exactly when it increases strictly. -/
theorem check_exact (names : List String) : check names = .ok () ↔ names.Pairwise (· < ·) := by
  unfold check
  split
  · rename_i repeated
    simp only [reduceCtorEq, false_iff]
    intro increasing
    apply repeated
    exact (eraseDups_length_iff names).mpr
      (increasing.imp fun h e => by subst e; exact Std.lt_irrefl h)
  · rename_i counted
    have unique := (eraseDups_length_iff names).mp (Decidable.not_not.mp counted)
    split
    · rename_i unsorted
      simp only [reduceCtorEq, false_iff]
      intro increasing
      apply unsorted
      symm
      apply List.mergeSort_of_pairwise
      exact increasing.imp fun h => by simp only [decide_eq_true_eq]; exact Std.le_of_lt h
    · rename_i sorted
      simp only [true_iff]
      have nondecreasing := sorted_of_check (Decidable.not_not.mp sorted)
      exact (nondecreasing.and unique).imp fun ⟨a, b⟩ => Std.lt_of_le_of_ne a b

/-- The same names are accepted in one order only. -/
theorem one_order {xs ys : List String} (same : xs.Perm ys) (hx : check xs = .ok ()) (hy : check ys = .ok ()) :
    xs = ys :=
  same.eq_of_pairwise (fun _ _ _ _ h k => absurd (Std.lt_trans h k) (Std.lt_irrefl))
    ((check_exact xs).mp hx) ((check_exact ys).mp hy)

/-- The declared domains and those of the rows are the same exactly when the check passes. -/
theorem cover_exact (declared rows : List String) :
    cover declared rows = .ok () ↔ ∀ domain, domain ∈ declared ↔ domain ∈ rows := by
  unfold cover
  split
  · rename_i missing
    simp only [List.any_eq_true, Bool.not_eq_true', List.contains_eq_mem, decide_eq_false_iff_not] at missing
    obtain ⟨domain, inside, absent⟩ := missing
    simp only [reduceCtorEq, false_iff]
    exact fun same => absent ((same domain).mpr inside)
  · rename_i known
    split
    · rename_i missing
      simp only [List.any_eq_true, Bool.not_eq_true', List.contains_eq_mem, decide_eq_false_iff_not] at missing
      obtain ⟨domain, inside, absent⟩ := missing
      simp only [reduceCtorEq, false_iff]
      exact fun same => absent ((same domain).mp inside)
    · rename_i covered
      simp only [List.any_eq_true, Bool.not_eq_true', List.contains_eq_mem, decide_eq_false_iff_not,
        not_exists, not_and, Decidable.not_not] at known covered
      simp only [true_iff]
      exact fun domain => ⟨covered domain, known domain⟩

end Proofs.Order
