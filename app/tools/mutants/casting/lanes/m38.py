"""Row 38 of MUTANTS.txt: dropped."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/casts.py',
     'c.lanes is None or x in c.lanes]',
     'c.lanes is None or x in c.lanes[:-1]]'),
]
