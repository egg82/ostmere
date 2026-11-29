"""Row 02 of tests/writer/MUTANTS_arrival.txt: the day line ignores the count."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/people.py',
     '    return bagged(f"{save}|people|{way}|{bands[-1].at_least}", bands[-1].keys, day) if bands else None\n',
     '    return bagged(f"{save}|people|{way}|{bands[0].at_least}", bands[0].keys, day) if bands else None\n'),
]
