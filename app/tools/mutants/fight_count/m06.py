"""Row 6 of MUTANTS.txt: answer makes it: answers' outcomes are not read."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '            *(a.outcome for o in rules.offers for a in o.answers)]',
     '            ]'),
]
