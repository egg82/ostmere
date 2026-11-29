"""Row 06 of tests/writer/MUTANTS_brief.txt: any name accepted."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/kinds.py',
     ' for n in [*names, *attrs] if not is_word(n)]',
     ' for n in [*names, *attrs] if False]'),
]
