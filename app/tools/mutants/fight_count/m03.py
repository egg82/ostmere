"""Row 3 of MUTANTS.txt: trigger makes it: triggers' outcomes are not read."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '            *(t.outcome for t in rules.triggers),\n',
     ''),
]
