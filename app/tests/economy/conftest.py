"""The real sheets, compiled once a process."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from tests.design.design_sheets import compiled


@pytest.fixture(scope="session")
def made() -> Catalogue:
    return compiled()
