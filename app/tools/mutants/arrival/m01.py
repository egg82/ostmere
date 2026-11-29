"""Row 01 of tests/writer/MUTANTS_arrival.txt: the plain share is not a third."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/kinds.json',
     '"ending": "record", "weight": 5},\n      {"id": "watch"',
     '"ending": "record", "weight": 4},\n      {"id": "watch"'),
]
