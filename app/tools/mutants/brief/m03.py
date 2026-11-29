"""Row 03 of tests/writer/MUTANTS_brief.txt: one pool item for every draw."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/brief.py',
     '[str(i) for i in range(len(items))], job.draw))',
     '[str(i) for i in range(len(items))], 0))'),
]
