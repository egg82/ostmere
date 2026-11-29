"""Row 32 of MUTANTS.txt: every card gated."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/checks/people/cast_after.py', '    owners = {f"card {c.id}" for c in o.cards if ("card", c.id) in keys or any(map(reads, c.requires))}\n',
     '    owners = {f"card {c.id}" for c in o.cards}\n'),
]
