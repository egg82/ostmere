"""Row 10 of tests/writer/MUTANTS_arrival.txt: the queue keeps its own count."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/queue.py',
     '        self.draws = draws if draws is not None else MemoryDraws()\n',
     '        self.draws = MemoryDraws()\n'),
]
