"""Row 28 of MUTANTS.txt: clock counted."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '        if c.subject_kind == "unlocked":\n', '        if c.subject_kind == "store":\n            return True\n        if c.subject_kind == "unlocked":\n'),
]
