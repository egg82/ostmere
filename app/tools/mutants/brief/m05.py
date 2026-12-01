"""Row 05 of tests/writer/MUTANTS_brief.txt: record lens outside a log kind."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/kinds.py',
     '    if not kind.log:\n',
     '    if False:\n'),
]
