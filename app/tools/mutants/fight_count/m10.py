"""Row 10 of MUTANTS.txt: no-fight card ignored: no card's outcome may add to a count."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '    return frozenset(str(c.id) for c in rules.cards if c.fight is None and any',
     '    return frozenset(str(c.id) for c in rules.cards if False and any'),
]
