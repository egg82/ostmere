"""Row 08 of tests/writer/MUTANTS_live.txt: every call gets the turn ending."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/live.py',
     'config.endings[brief.lens.ending]',
     'config.endings["turn"]'),
]
