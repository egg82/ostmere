"""The real sheets compiled once a process, timed apart from the test that meets them first."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_sheets
from tests.design.design_sheets import SHEETS


@pytest.fixture(scope="session")
def made() -> Catalogue:
    return compile_sheets({str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in SHEETS.rglob("*.json*")})
