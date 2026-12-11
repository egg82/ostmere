"""Row 49 of MUTANTS.txt: whole lane counted."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/people/sole.py',
     '                 and (c.id not in offered if role is None else c.id in role)\n',
     '                 and (c.id not in offered if role is None else True)\n'),
]
