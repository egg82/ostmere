"""Row 9 of MUTANTS.txt: only won fights count: the count rides the win share."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/combat/odds.py',
     '                    *(RateRef(c.id, FlowKind.MAKE, x.store) for x in c.outcome.stores))',
     '                    *(RateRef(c.id, FlowKind.MAKE, x.store) for x in c.outcome.stores),\n                    *(RateRef(c.id, FlowKind.MAKE, x.store) for x in fight_makes(c.fight) if x.store == c.fight.fought))'),
]
