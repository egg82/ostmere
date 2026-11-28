"""Row 4 of MUTANTS.txt: card fought refused: the old rule left in."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/engine/validate/fightcheck.py',
     '        _require(f.per_hour == 0, f"{where}: per_hour belongs to a standing fight")',
     '        _require(f.per_hour == 0 and f.fought is None, f"{where}: per_hour belongs to a standing fight")'),
]
