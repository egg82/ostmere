"""Row 35 of MUTANTS.txt: value below one."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '        if c.test != "at_least" or c.value < 1 or c.id is None:\n',
     '        if c.test != "at_least" or c.id is None:\n'),
]
