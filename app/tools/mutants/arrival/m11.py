"""Row 11 of tests/writer/MUTANTS_arrival.txt: the locator's writer knows no kind."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/live.py',
     '        return Writer(registry)\n',
     '        return Writer()\n'),
]
