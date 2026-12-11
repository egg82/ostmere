"""Row 47 of MUTANTS.txt: unmarked."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/people/casts.py',
     '                               lanes=tuple(replace(ls, own_split=True) if ls.lane == chosen.lane else ls\n',
     '                               lanes=tuple(ls if ls.lane == chosen.lane else ls\n'),
]
