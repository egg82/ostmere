"""Row 40 of MUTANTS.txt: fallback."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/casts.py',
     '                                              for lane in cast_lanes(o, c)]})\n',
     '                                              for lane in candidates(o)]})\n'),
    ('ashfall_app/rules/casts.py',
     'counted=[counted(p, lane) for p in c.patterns])',
     'counted=[counted(p, lane) if c.lanes is None or lane in c.lanes else None for p in c.patterns])'),
]
