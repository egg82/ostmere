"""Row 26 of MUTANTS.txt: card_count ignored."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', 'c.subject_kind in ("card_count", "running")',
     'c.subject_kind in ("running",)'),
]
