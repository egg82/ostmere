"""The compiled catalogue on disk: the one file of content the image holds. app/tools/compile_sheets.py writes it, and nothing
edits it. `design` may not read a disk, so the reading is here."""
from pathlib import Path

from .design.catalogue import Catalogue
from .design.codec import load

CATALOGUE = Path(__file__).resolve().parent / "build" / "catalogue.jsonl"


def load_catalogue(path: Path = CATALOGUE) -> Catalogue:
    """Raises CatalogueError for a file this build's types didn't write."""
    return load(path.read_text(encoding="utf-8"))
