"""Row 44 of MUTANTS.txt: unlisted feature."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/casts.py',
     'for lane in cast_lanes(o, c)} for _, c in casts(o)}',
     'for lane in candidates(o)} for _, c in casts(o)}'),
]
