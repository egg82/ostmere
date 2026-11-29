"""Row 05 of tests/writer/MUTANTS_arrival.txt: the draw never rises."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/counts.py',
     '        self._jobs[(save_id, kind)] = n + 1\n',
     '        self._jobs[(save_id, kind)] = n\n'),
]
