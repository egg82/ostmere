"""Row 5 of MUTANTS.txt: standing flow makes it: standing actions' lines are not read."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '            lines = {r: s for r, s in _lines_of(rules).items() if r not in twins}',
     '            lines = {r: s for r, s in _lines_of(rules).items() if r not in twins and r in {str(c.id) for c in rules.cards}}'),
]
