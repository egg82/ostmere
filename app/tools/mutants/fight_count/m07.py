"""Row 7 of MUTANTS.txt: finished makes it: no card's finished is read."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '((c.finished,) if str(c.id) in twins else (c.outcome, c.finished))',
     '(() if str(c.id) in twins else (c.outcome,))'),
]
