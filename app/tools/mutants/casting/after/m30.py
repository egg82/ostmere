"""Row 30 of MUTANTS.txt: nobody gives."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '        grown = _gated(o, keys)\n',
     '        grown = _gated(o, keys, givers)\n'),
    ('ashfall_app/rules/checks/people/cast_after.py', 'def _gated(o: "Opening", keys: set[Key]) -> set[str]:\n',
     'def _gated(o: "Opening", keys: set[Key], givers: dict[Key, set[str]]) -> set[str]:\n'),
    ('ashfall_app/rules/checks/people/cast_after.py', '            return (c.unlock_kind or "", c.id) in keys\n',
     '            return (c.unlock_kind or "", c.id) in keys or (c.unlock_kind or "", c.id) not in givers\n'),
]
