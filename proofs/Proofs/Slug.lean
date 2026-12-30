-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- CONGRUENTIA-BENCHMARK — the slug of a case kind
/-! The slug of a case kind has one form, and it is its own slug. -/

namespace Proofs.Slug

/-- The greatest length of a slug. -/
def limit : Nat := 60

/-- The characters that a slug takes over: lower-case ASCII letters and digits. -/
def kept (c : Char) : Bool := ('a' ≤ c && c ≤ 'z') || ('0' ≤ c && c ≤ '9')

/-- Every run of other characters becomes one hyphen; `inside` says that such a run is being read. -/
def join (inside : Bool) : List Char → List Char
  | [] => []
  | c :: rest =>
    if kept c then c :: join false rest
    else if inside then join true rest
    else '-' :: join true rest

/-- A text without the hyphens at its beginning. -/
def trimStart (text : List Char) : List Char := text.dropWhile (· == '-')

/-- A text without the hyphens at its end. -/
def trimEnd (text : List Char) : List Char := (trimStart text.reverse).reverse

/-- The slug of a label whose letters are lower-case already. -/
def slug (label : List Char) : List Char :=
  trimEnd ((trimEnd (trimStart (join false label))).take limit)

/-- The form of a slug: short, of the kept characters and single hyphens, none of them at an end. -/
structure Form (text : List Char) : Prop where
  short : text.length ≤ limit
  plain : ∀ c ∈ text, kept c = true ∨ c = '-'
  single : ¬['-', '-'] <:+: text
  first : text.head? ≠ some '-'
  last : text.getLast? ≠ some '-'

theorem hyphen_not_kept : kept '-' = false := by decide

theorem not_kept {c : Char} (good : kept c = true) : c ≠ '-' := by
  rintro rfl; rw [hyphen_not_kept] at good; contradiction

/-- Two hyphens stand side by side at the beginning or behind the first character. -/
theorem double_cons {c : Char} {rest : List Char} :
    ['-', '-'] <:+: c :: rest ↔ (c = '-' ∧ rest.head? = some '-') ∨ ['-', '-'] <:+: rest := by
  rw [List.infix_cons_iff, List.cons_prefix_cons]
  constructor
  · rintro (⟨same, start⟩ | later)
    · left
      obtain ⟨tail, rfl⟩ := start
      exact ⟨same.symm, rfl⟩
    · exact .inr later
  · rintro (⟨same, start⟩ | later)
    · left
      refine ⟨same.symm, ?_⟩
      match rest, start with
      | d :: more, start =>
        simp only [List.head?_cons, Option.some.injEq] at start
        subst start; exact ⟨more, rfl⟩
    · exact .inr later

theorem join_plain : ∀ (label : List Char) (inside : Bool), ∀ c ∈ join inside label, kept c = true ∨ c = '-'
  | [], _ => by simp [join]
  | c :: rest, inside => by
    unfold join
    split
    · rename_i good
      intro d hd
      rcases List.mem_cons.mp hd with rfl | hd
      · exact .inl good
      · exact join_plain rest false d hd
    · split
      · exact join_plain rest true
      · intro d hd
        rcases List.mem_cons.mp hd with rfl | hd
        · exact .inr rfl
        · exact join_plain rest true d hd

/-- Inside a run the joined text does not begin with another hyphen. -/
theorem join_inside_head : ∀ (label : List Char), (join true label).head? ≠ some '-'
  | [] => by simp [join]
  | c :: rest => by
    unfold join
    split
    · rename_i good
      simp only [List.head?_cons, ne_eq, Option.some.injEq]
      exact not_kept good
    · simp only [ite_true]; exact join_inside_head rest

theorem join_single : ∀ (label : List Char) (inside : Bool), ¬['-', '-'] <:+: join inside label
  | [], _ => by simp [join]
  | c :: rest, inside => by
    unfold join
    split
    · rename_i good
      rw [double_cons]
      rintro (⟨same, _⟩ | later)
      · exact not_kept good same
      · exact join_single rest false later
    · split
      · exact join_single rest true
      · rw [double_cons]
        rintro (⟨_, head⟩ | later)
        · exact join_inside_head rest head
        · exact join_single rest true later

/-- A text that has the form already stays as it is. -/
theorem join_fixed : ∀ (text : List Char) (inside : Bool), (∀ c ∈ text, kept c = true ∨ c = '-') →
    ¬['-', '-'] <:+: text → (inside = true → text.head? ≠ some '-') → join inside text = text
  | [], _, _, _, _ => rfl
  | c :: rest, inside, plain, single, head => by
    rw [double_cons] at single
    have plain' : ∀ d ∈ rest, kept d = true ∨ d = '-' := fun d hd => plain d (List.mem_cons_of_mem _ hd)
    have single' : ¬['-', '-'] <:+: rest := fun later => single (.inr later)
    unfold join
    split
    · rw [join_fixed rest false plain' single' (by simp)]
    · rename_i other
      have hyphen : c = '-' := (plain c List.mem_cons_self).resolve_left other
      subst hyphen
      cases inside with
      | true => exact absurd rfl (head rfl)
      | false =>
        have next : rest.head? ≠ some '-' := fun start => single (.inl ⟨rfl, start⟩)
        simp only [Bool.false_eq_true, ite_false]
        rw [join_fixed rest true plain' single' fun _ => next]

theorem trimStart_suffix (text : List Char) : trimStart text <:+ text := List.dropWhile_suffix _

theorem trimEnd_prefix (text : List Char) : trimEnd text <+: text := by
  have := List.reverse_prefix.mpr (trimStart_suffix text.reverse)
  simpa only [trimEnd, List.reverse_reverse] using this

theorem trimStart_head : ∀ (text : List Char), (trimStart text).head? ≠ some '-'
  | [] => by simp [trimStart]
  | c :: rest => by
    simp only [trimStart, List.dropWhile_cons]
    split
    · exact trimStart_head rest
    · rename_i other
      simp only [List.head?_cons, ne_eq, Option.some.injEq]
      rintro rfl; simp at other

theorem trimEnd_last (text : List Char) : (trimEnd text).getLast? ≠ some '-' := by
  rw [trimEnd, List.getLast?_reverse]; exact trimStart_head _

/-- A beginning of a text starts as the text does. -/
theorem prefix_head {front text : List Char} (start : front <+: text) (h : text.head? ≠ some '-') :
    front.head? ≠ some '-' := by
  obtain ⟨back, rfl⟩ := start
  cases front with
  | nil => simp
  | cons c rest => simpa using h

theorem trimStart_fixed {text : List Char} (h : text.head? ≠ some '-') : trimStart text = text := by
  cases text with
  | nil => rfl
  | cons c rest =>
    simp only [List.head?_cons, ne_eq, Option.some.injEq] at h
    simp [trimStart, h]

theorem trimEnd_fixed {text : List Char} (h : text.getLast? ≠ some '-') : trimEnd text = text := by
  rw [← List.head?_reverse] at h
  rw [trimEnd, trimStart_fixed h, List.reverse_reverse]

/-- Every slug is short, holds kept characters and single hyphens only, and no hyphen at an end. -/
theorem slug_form (label : List Char) : Form (slug label) := by
  have inner := trimEnd_prefix (trimStart (join false label))
  have cut := List.take_prefix limit (trimEnd (trimStart (join false label)))
  have outer := trimEnd_prefix ((trimEnd (trimStart (join false label))).take limit)
  have front : slug label <+: trimStart (join false label) := outer.trans (cut.trans inner)
  have whole : slug label <:+: join false label := front.isInfix.trans (trimStart_suffix _).isInfix
  exact {
    short := Nat.le_trans outer.length_le (List.length_take_le _ _)
    plain := fun c inside => join_plain label false c (whole.subset inside)
    single := fun double => join_single label false (double.trans whole)
    first := prefix_head front (trimStart_head _)
    last := trimEnd_last _ }

/-- A text that has the form of a slug is its own slug. -/
theorem slug_fixed {text : List Char} (form : Form text) : slug text = text := by
  rw [slug, join_fixed text false form.plain form.single (by simp), trimStart_fixed form.first,
    trimEnd_fixed form.last, List.take_of_length_le form.short, trimEnd_fixed form.last]

/-- A slug is its own slug. -/
theorem slug_again (label : List Char) : slug (slug label) = slug label := slug_fixed (slug_form label)

/-- No slug holds the character that separates the parts of a row id. -/
theorem slug_without_separator (label : List Char) : '/' ∉ slug label := by
  intro inside
  rcases (slug_form label).plain '/' inside with kept | hyphen
  · exact absurd kept (by decide)
  · exact absurd hyphen (by decide)

end Proofs.Slug
