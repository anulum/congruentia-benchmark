-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- CONGRUENTIA-BENCHMARK — the id of a row
/-! The id of a row determines its domain, its slug and its field. -/

namespace Proofs.RowId

/-- The id of a row: its three parts with a separator between them. -/
def rowId (domain slug field : List Char) : List Char := domain ++ '/' :: (slug ++ '/' :: field)

/-- A part without the separator can be read back from the text that it begins. -/
theorem part_injective : ∀ {a b r s : List Char}, '/' ∉ a → '/' ∉ b → a ++ '/' :: r = b ++ '/' :: s →
    a = b ∧ r = s
  | [], [], _, _, _, _, h => ⟨rfl, (List.cons.inj h).2⟩
  | [], d :: _, _, _, _, hb, h => absurd ((List.cons.inj h).1 ▸ List.mem_cons_self) hb
  | c :: _, [], _, _, ha, _, h => absurd ((List.cons.inj h).1 ▸ List.mem_cons_self) ha
  | c :: a, d :: b, _, _, ha, hb, h => by
    obtain ⟨rfl, tail⟩ := List.cons.inj h
    obtain ⟨rfl, same⟩ := part_injective (fun inside => ha (List.mem_cons_of_mem _ inside))
      (fun inside => hb (List.mem_cons_of_mem _ inside)) tail
    exact ⟨rfl, same⟩

/-- Two rows with the same id have the same domain, the same slug and the same field. -/
theorem parts_determined {domain domain' slug slug' field field' : List Char}
    (hd : '/' ∉ domain) (hd' : '/' ∉ domain') (hs : '/' ∉ slug) (hs' : '/' ∉ slug')
    (same : rowId domain slug field = rowId domain' slug' field') :
    domain = domain' ∧ slug = slug' ∧ field = field' := by
  obtain ⟨first, rest⟩ := part_injective hd hd' same
  obtain ⟨second, third⟩ := part_injective hs hs' rest
  exact ⟨first, second, third⟩

end Proofs.RowId
