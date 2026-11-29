"""Row 32 of MUTANTS.txt: card outcome not a giver."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '        give(f"card {c.id}", (*c.outcome.unlocks, *c.finished.unlocks))\n',
     '        give(f"card {c.id}", c.finished.unlocks)\n'),
]
