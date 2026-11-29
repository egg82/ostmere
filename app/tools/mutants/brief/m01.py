"""Row 01 of tests/writer/MUTANTS_brief.txt: the lens is the first slot."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/brief.py',
     '    lens_id = bagged(f"{key}|lens", slots, job.draw)\n',
     '    lens_id = slots[0]\n'),
]
