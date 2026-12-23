"""The real sheets, compiled once a process."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_sheets
from tools.compile_sheets import SHEETS


@pytest.fixture(scope="session")
def made() -> Catalogue:
    return compile_sheets({str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in SHEETS.rglob("*.json*")})
