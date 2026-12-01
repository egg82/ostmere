"""Row 07 of tests/writer/MUTANTS_arrival.txt: a job not queued takes a draw."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/writer/queue.py',
     '            self._log("skip", kind, save_id, "abandoned")\n',
     '            self.draws.take(save_id, kind)\n            self._log("skip", kind, save_id, "abandoned")\n'),
]
