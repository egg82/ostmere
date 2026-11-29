"""Row 1 of MUTANTS.txt: count scaled by odds: the count rides the loss share, as the lost tally does."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/combat/odds.py',
     'for x in fight_makes(f) if x.store != f.fought))',
     'for x in fight_makes(f)))'),
]
