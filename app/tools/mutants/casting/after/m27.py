"""Row 27 of MUTANTS.txt: answer unlocks always after."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', 'if k not in start and gs and gs <= gated | casting}',
     'if k not in start and gs and (gs <= gated | casting or k[0] in ("answer", "answered"))}'),
]
