"""Row 24 of MUTANTS_held.txt: rebase writes the held entries of the rebased save into its modifiers."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/savefile/rebase.py',
     '    stalled, _ = stop_stalled(rebuild(shaped, rules), rules, False)',
     '    from ..modifiers.heldentries import held_entries\n    shaped = replace(shaped, modifiers=shaped.modifiers + held_entries(shaped, rules))\n    stalled, _ = stop_stalled(rebuild(shaped, rules), rules, False)'),
]
