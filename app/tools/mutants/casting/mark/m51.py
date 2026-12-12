"""Row 51 of MUTANTS.txt: taken still crewed."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/mixes/groups.py',
     '    unmarked = {ls.lane for ls in save.lanes if not ls.own_split and ls.lane not in taken}\n',
     '    unmarked = {ls.lane for ls in save.lanes if not ls.own_split}\n'),
]
