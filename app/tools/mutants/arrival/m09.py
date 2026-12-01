"""Row 09 of tests/writer/MUTANTS_arrival.txt: the counts outlive their save."""
EDITS: list[tuple[str, str, str]] = [
    ('ashfall_app/db/alembic/versions/writer/0021_writer_draws.py',
     'sa.ForeignKey("saves.id", ondelete="CASCADE")',
     'sa.ForeignKey("saves.id")'),
]
