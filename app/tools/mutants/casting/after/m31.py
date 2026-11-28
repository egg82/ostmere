"""Row 31 of MUTANTS.txt: other role's cast."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '    yield from (f"trigger {t.id}" for t in o.triggers if any(c.role == role for c in t.outcome.casts))\n',
     '    yield from (f"trigger {t.id}" for t in o.triggers if t.outcome.casts)\n'),
]
