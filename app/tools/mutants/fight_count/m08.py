"""Row 8 of MUTANTS.txt: other fight's line: no runner's line is checked against a tally."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '            _require(all(tally not in s for r, s in lines.items() if r != runner),',
     '            _require(True or all(tally not in s for r, s in lines.items() if r != runner),'),
]
