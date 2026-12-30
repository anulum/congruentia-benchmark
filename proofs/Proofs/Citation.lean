-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- CONGRUENTIA-BENCHMARK — the decision on a citation
/-! A citation is accepted exactly when it is not empty, repeats nothing and names signed-off rows. -/

namespace Proofs.Citation

/-- One known row: its id and the domain that states it. -/
structure Row where
  id : String
  domain : String
deriving DecidableEq, Repr

/-- Why a citation is refused. -/
inductive Refusal where
  | empty
  | repeated
  | unknown
  | unsigned
deriving DecidableEq, Repr

/-- The rows of the ids still to read; `seen` holds those already read. -/
def walk (rows : List Row) (signed seen : List String) : List String → Except Refusal (List Row)
  | [] => .ok []
  | id :: rest =>
    if id ∈ seen then .error .repeated
    else
      match rows.find? (fun row => row.id == id) with
      | none => .error .unknown
      | some row =>
        if row.domain ∈ signed then
          match walk rows signed (id :: seen) rest with
          | .error refusal => .error refusal
          | .ok cited => .ok (row :: cited)
        else .error .unsigned

/-- The rows that a citation names, in its order. -/
def cite (rows : List Row) (signed ids : List String) : Except Refusal (List Row) :=
  if ids = [] then .error .empty else walk rows signed [] ids

/-- What makes an id citable: a row of a signed-off domain has it. -/
def Citable (rows : List Row) (signed : List String) (id : String) : Prop :=
  ∃ row, rows.find? (fun row => row.id == id) = some row ∧ row.domain ∈ signed

theorem walk_sound (rows : List Row) (signed : List String) : ∀ (ids seen : List String) (cited : List Row),
    walk rows signed seen ids = .ok cited →
      cited.map (·.id) = ids ∧ ids.Nodup ∧ (∀ id ∈ ids, id ∉ seen) ∧
        ∀ row ∈ cited, row ∈ rows ∧ row.domain ∈ signed := by
  intro ids
  induction ids with
  | nil => intro seen cited h; simp only [walk, Except.ok.injEq] at h; subst h; simp
  | cons id rest ih =>
    intro seen cited h
    unfold walk at h
    split at h
    · contradiction
    · rename_i fresh
      split at h
      · contradiction
      · rename_i row found
        split at h
        · rename_i sign
          split at h
          · contradiction
          · rename_i tail walked
            simp only [Except.ok.injEq] at h
            subst h
            obtain ⟨names, unique, apart, known⟩ := ih _ _ walked
            have same : row.id = id := by simpa using List.find?_some found
            refine ⟨by simp [names, same], ?_, ?_, ?_⟩
            · exact List.nodup_cons.mpr ⟨fun inside => apart id inside List.mem_cons_self, unique⟩
            · intro other inside
              rcases List.mem_cons.mp inside with rfl | inside
              · exact fresh
              · exact fun old => apart other inside (List.mem_cons_of_mem _ old)
            · intro other inside
              rcases List.mem_cons.mp inside with rfl | inside
              · exact ⟨List.mem_of_find?_eq_some found, sign⟩
              · exact known other inside
        · contradiction

theorem walk_complete (rows : List Row) (signed : List String) : ∀ (ids seen : List String),
    ids.Nodup → (∀ id ∈ ids, id ∉ seen) → (∀ id ∈ ids, Citable rows signed id) →
      ∃ cited, walk rows signed seen ids = .ok cited := by
  intro ids
  induction ids with
  | nil => intro seen _ _ _; exact ⟨[], rfl⟩
  | cons id rest ih =>
    intro seen unique apart citable
    obtain ⟨fresh, unique⟩ := List.nodup_cons.mp unique
    obtain ⟨row, found, sign⟩ := citable id List.mem_cons_self
    have later : ∀ other ∈ rest, other ∉ id :: seen := by
      intro other inside old
      rcases List.mem_cons.mp old with rfl | old
      · exact fresh inside
      · exact apart other (List.mem_cons_of_mem _ inside) old
    obtain ⟨cited, walked⟩ :=
      ih (id :: seen) unique later fun other inside => citable other (List.mem_cons_of_mem _ inside)
    refine ⟨row :: cited, ?_⟩
    simp only [walk, apart id List.mem_cons_self, found, sign, walked, ite_true, ite_false]

/-- Where no id repeats, the search for an id finds the one row that has it. -/
theorem find_row : ∀ {rows : List Row} {row : Row}, (rows.map (·.id)).Nodup → row ∈ rows →
    rows.find? (fun other => other.id == row.id) = some row
  | first :: rest, row, unique, inside => by
    simp only [List.map_cons, List.nodup_cons, List.mem_map, not_exists, not_and] at unique
    rcases List.mem_cons.mp inside with rfl | later
    · simp
    · have other : first.id ≠ row.id := fun same => unique.1 row later same.symm
      simp only [List.find?_cons, beq_eq_false_iff_ne.mpr other]
      exact find_row unique.2 later

/-- The rows of an accepted citation are rows of signed-off domains, in the order of the citation. -/
theorem cited_in_order {rows : List Row} {signed ids : List String} {cited : List Row}
    (accepted : cite rows signed ids = .ok cited) :
    cited.map (·.id) = ids ∧ ∀ row ∈ cited, row ∈ rows ∧ row.domain ∈ signed := by
  unfold cite at accepted
  split at accepted
  · contradiction
  · obtain ⟨names, _, _, known⟩ := walk_sound rows signed ids [] cited accepted
    exact ⟨names, known⟩

/-- In a catalogue without a repeated row id, a citation is accepted exactly when it is not empty,
repeats nothing and names rows of signed-off domains only. -/
theorem accepted_exact {rows : List Row} (unique : (rows.map (·.id)).Nodup) (signed ids : List String) :
    (∃ cited, cite rows signed ids = .ok cited) ↔
      ids ≠ [] ∧ ids.Nodup ∧ ∀ id ∈ ids, ∃ row ∈ rows, row.id = id ∧ row.domain ∈ signed := by
  constructor
  · rintro ⟨cited, accepted⟩
    obtain ⟨names, known⟩ := cited_in_order accepted
    unfold cite at accepted
    split at accepted
    · contradiction
    · rename_i some_id
      obtain ⟨_, once, _, _⟩ := walk_sound rows signed ids [] cited accepted
      refine ⟨some_id, once, fun id inside => ?_⟩
      rw [← names] at inside
      obtain ⟨row, here, same⟩ := List.mem_map.mp inside
      exact ⟨row, (known row here).1, same, (known row here).2⟩
  · rintro ⟨some_id, once, citable⟩
    simp only [cite, some_id, ite_false]
    apply walk_complete rows signed ids [] once (by simp)
    intro id inside
    obtain ⟨row, here, same, sign⟩ := citable id inside
    exact ⟨row, same ▸ find_row unique here, sign⟩

end Proofs.Citation
