-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- SCPN-QC-FOUNDATION-TOOLS — Locked package references

import Init
import Lean.DocString
import Lean.Elab.Command

set_option linter.missingDocs true

namespace LockedReferences

/-- The lock reviewer rejects duplicate record URLs and requires as many
environment references as records. Even one-way inclusion then suffices:
each record has exactly one reference, in arbitrary order. -/
theorem complete {records refs : List String} (unique : records.Nodup)
    (size : refs.length = records.length) (covers : records ⊆ refs) :
    records.Perm refs := by
  induction records generalizing refs with
  | nil =>
    have empty : refs = [] := List.eq_nil_of_length_eq_zero size
    subst refs
    exact .nil
  | cons url rest ih =>
    obtain ⟨fresh, distinct⟩ := List.nodup_cons.mp unique
    have present : url ∈ refs := covers List.mem_cons_self
    have smaller : (refs.erase url).length = rest.length := by
      rw [List.length_erase_of_mem present, size, List.length_cons, Nat.add_sub_cancel]
    have remaining : rest ⊆ refs.erase url := by
      intro other member
      have different : other ≠ url := fun eq => fresh (eq ▸ member)
      exact (List.mem_erase_of_ne different).mpr (covers (List.mem_cons_of_mem _ member))
    exact (List.Perm.cons url (ih distinct smaller remaining)).trans
      (List.perm_cons_erase present).symm

/-- A repeated environment reference cannot pass the three checks. -/
theorem noRepeatedReference {records refs : List String} (unique : records.Nodup)
    (size : refs.length = records.length) (covers : records ⊆ refs) :
    refs.Nodup :=
  (complete unique size covers).nodup unique

end LockedReferences

/-- info: 'LockedReferences.complete' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms LockedReferences.complete

/-- info: 'LockedReferences.noRepeatedReference' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms LockedReferences.noRepeatedReference

/-- Check every proof in this file after the last declaration. -/
elab "#check_lock_proofs" : command => do
  let env ← Lean.getEnv
  let allowed := [``propext, ``Classical.choice, ``Quot.sound]
  for (name, info) in env.constants.map₂.toList do
    if info.isAxiom then
      throwError "Unexpected axiom {name}"
    if info.isTheorem then
      for used in ← Lean.collectAxioms name do
        unless allowed.contains used do
          throwError "{name} uses {used}"
      let doc ← Lean.findDocString? env name
      if (doc.getD "").trimAscii.isEmpty then
        throwError "Missing documentation for {name}"
  let some stop := (← Lean.getRef).getTailPos?
    | throwError "Cannot locate the end of the proof check"
  let input := (← Lean.getFileMap).source
  unless (String.Pos.Raw.extract input stop input.rawEndPos).trimAscii.isEmpty do
    throwError "Keep the proof check at the end of the file"

#check_lock_proofs
