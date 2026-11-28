"""Row 37 of MUTANTS.txt: no one cast withholds unlocks."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/loop/work.py', '    save = cast_roles(save, rules, o.casts)\n',
     '    cast = cast_roles(save, rules, o.casts)\n    if o.casts and cast.unlocked == save.unlocked:\n        cast = replace(cast, unlocked=tuple(u for u in cast.unlocked if u not in set(o.unlocks)))\n    save = cast\n'),
]
