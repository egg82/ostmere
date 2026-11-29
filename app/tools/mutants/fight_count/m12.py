"""Row 12 of MUTANTS.txt: shared by two fights: other fight cards' lines are not read."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '            lines = {r: s for r, s in _lines_of(rules).items() if r not in twins}',
     '            lines = {r: s for r, s in _lines_of(rules).items() if r not in twins and r not in {str(c.id) for c in rules.cards if c.fight}}'),
]
