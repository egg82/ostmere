"""Row 41 of MUTANTS.txt: order."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/casts.py',
     '    return [x for x in candidates(o) if c.lanes is None or x in c.lanes]\n',
     '    return [x for x in c.lanes if x in candidates(o)] if c.lanes else candidates(o)\n'),
]
