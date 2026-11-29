"""Row 22 of MUTANTS.txt: unknown feature."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/casts.py',
     '    return {c.role: {feature_id(c.role, lane) for lane in cast_lanes(o, c)}',
     '    return {c.role: {feature_id(c.role, lane) for lane in [x.id for x in o.lanes]}'),
]
