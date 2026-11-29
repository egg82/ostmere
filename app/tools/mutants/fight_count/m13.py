"""Row 13 of MUTANTS.txt: twin store unchecked: the content check compares a twin's amounts on any tally store."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/player_checks.py',
     '*((a.store, a.items, a.every) for a in c.outcome.stores if a.store in tallies), *count])',
     '*(("", a.items, a.every) for a in c.outcome.stores if a.store in tallies), *count])'),
    ('ashfall_app/rules/checks/people/player_checks.py',
     '[(c.fight.fought, 1, 1)]',
     '[("", 1, 1)]'),
]
