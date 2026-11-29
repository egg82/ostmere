"""Row 38 of MUTANTS.txt: a town card's at_most require read on the wrong lane."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/rules/expand/town.py', '{**r, "id": r["id"].replace(LANE_TOKEN, lane)}',
     '{**r, "id": r["id"].replace(LANE_TOKEN, "t_b" if r["test"] == "at_most" else lane)}'),
]
