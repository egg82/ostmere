"""Row 29 of MUTANTS.txt: no case (d)."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '        keys |= {k for k, gs in givers.items() if k not in start and gs and gs <= gated | casting}\n',
     '        keys |= set()\n'),
]
