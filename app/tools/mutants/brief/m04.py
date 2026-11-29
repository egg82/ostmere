"""Row 04 of tests/writer/MUTANTS_brief.txt: draws keyed without the save."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/brief.py',
     '    key = f"{job.save_id}|{kind.name}"\n',
     '    key = kind.name\n'),
]
