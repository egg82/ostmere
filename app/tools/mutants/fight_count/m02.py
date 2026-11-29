"""Row 2 of MUTANTS.txt: twin differs: the content check compares a twin's tally stores, not the amounts."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/player_checks.py',
     '*((a.store, a.items, a.every) for a in c.outcome.stores if a.store in tallies), *count])',
     '*((a.store, 1, 1) for a in c.outcome.stores if a.store in tallies), *count])'),
]
