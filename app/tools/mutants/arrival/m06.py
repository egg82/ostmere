"""Row 06 of tests/writer/MUTANTS_arrival.txt: one count for every kind."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/counts.py',
     '        n = self._jobs.get((save_id, kind), 0)\n        self._jobs[(save_id, kind)] = n + 1\n',
     '        n = self._jobs.get((save_id, ""), 0)\n        self._jobs[(save_id, "")] = n + 1\n'),
]
