"""The compiled catalogue on disk: the one file of content the image holds. app/tools/compile_sheets.py writes it, and nothing
edits it. `design` may not read a disk, so the reading is here."""
from dataclasses import replace
from pathlib import Path

from .design.catalogue import Catalogue
from .design.codec import load
from .design.ids import StretchId
from .economy import measures, owners

CATALOGUE = Path(__file__).resolve().parent / "build" / "catalogue.jsonl"
EDGE: StretchId | None = StretchId("iii-9")   # the last stretch the app opens (EN159), named here and nowhere else; None: all are open


def load_catalogue(path: Path = CATALOGUE, edge: StretchId | None = None) -> Catalogue:
    """Raises CatalogueError for a file this build's types didn't write, and ValueError for a count or a rate in it that nothing
    works out and no later item owes."""
    catalogue = load(path.read_text(encoding="utf-8"))
    measures.check(catalogue)
    owners.check(catalogue)
    return replace(catalogue, edge=edge)
