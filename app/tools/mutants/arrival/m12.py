"""Row 12 of tests/writer/MUTANTS_arrival.txt: the arrival kind has no model entry."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/live.json',
     ', "arrival": "claude-sonnet-5-5"}',
     '}'),
]
