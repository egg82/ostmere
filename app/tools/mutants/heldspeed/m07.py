"""Row 07 of MUTANTS_heldspeed.txt: the store's net after a pause is read under the stack from before the pause, so
the store reads dry and every eater pauses where one suffices."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/loop/handlers.py',
     '            dry = store_value(save, store) == 0 and store_rate(save, rules, store) < 0\n',
     '            dry = store_value(save, store) == 0 and store_rate(replace(save, pauses=tuple(p for p in pauses'
     ' if p.runner != a)), rules, store) < 0\n'),
    ('ashfall_app/engine/loop/handlers.py',
     '            dry = _dry(save, store)\n',
     '            dry = _dry(rebuild(replace(save, pauses=tuple(p for p in save.pauses if p.runner != a)), rules), store)\n'),
]
