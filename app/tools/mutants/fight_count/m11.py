"""Row 11 of MUTANTS.txt: own outcome too: the fighting card may list its count again and its own outcome counts as a twin's."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '    _require(len(set(listed)) == len(listed), f"{where}: a store is listed twice',
     '    _require(len(set(fight_stores(f))) == len(fight_stores(f)), f"{where}: a store is listed twice'),
    ('ashfall_app/engine/validate/fightcheck.py',
     '            twins = _twin_makers(rules, tally) if card and tally == fight.fought else frozenset[str]()',
     '            twins = _twin_makers(rules, tally) | {runner} if card and tally == fight.fought else frozenset[str]()'),
]
