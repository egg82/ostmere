"""Row 04 of tests/writer/MUTANTS_arrival.txt: the people fact is not the count."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/people.py',
     '{"people": {"count": str(len(lanes))}}',
     '{"people": {"count": "1"}}'),
]
