"""Row 02 of tests/writer/MUTANTS_brief.txt: weights ignored."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/brief.py',
     '    slots = [lens.id for lens in kind.lenses for _ in range(lens.weight)]\n',
     '    slots = [lens.id for lens in kind.lenses]\n'),
]
