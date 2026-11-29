"""Row 03 of tests/writer/MUTANTS_arrival.txt: the day line reads the other way's bands."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/people.py',
     '(people.came if way == "joined" else people.went)',
     '(people.went if way == "joined" else people.came)'),
]
