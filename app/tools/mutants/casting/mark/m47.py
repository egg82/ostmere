"""Row 47 of MUTANTS.txt: taken at cast."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/mixes/groups.py',
     '    return {lane: cards for lane, cards in held.items() if cards & given}\n',
     '    return held\n'),
]
