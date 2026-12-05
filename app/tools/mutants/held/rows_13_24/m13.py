"""Row 13 of MUTANTS_held.txt: h(c) reads save.active instead of the running mix."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/modifiers/heldentries.py',
     '    entries = [e for e in (*mix_entries(save, rules), *town_entries(save, rules)) if e[0] in ids]',
     '    from ..mixes.mixes import flatten_shares\n    from ..mixes.mixruns import _entries\n    act = () if save.active is None else _entries(save, rules, flatten_shares(save.mixes, save.active), save.active, lambda _: False)\n    entries = [e for e in (*act, *town_entries(save, rules)) if e[0] in ids]'),
]
