"""Row 50 of MUTANTS.txt: taken at 0."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/mixes/groups.py',
     ' if isinstance(c, CardShare) and c.share_bp > 0}\n',
     ' if isinstance(c, CardShare) and c.share_bp >= 0}\n'),
]
