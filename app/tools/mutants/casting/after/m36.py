"""Row 36 of MUTANTS.txt: answers unowned."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '            owners |= {f"offer {x.id}", *(f"answer {a.id}" for a in x.answers)}\n',
     '            owners |= {f"offer {x.id}"}\n'),
]
