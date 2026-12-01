"""Row 08 of tests/writer/MUTANTS_arrival.txt: the stored count is not read back."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/db/writer_counts.py',
     '    return int(conn.execute(up.returning(writer_draws.c.jobs)).scalar_one()) - 1\n',
     '    conn.execute(up)\n    return 0\n'),
]
