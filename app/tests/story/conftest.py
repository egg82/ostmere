"""The real sheets compiled once a process, timed apart from the test that meets them first."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from tests.design.design_sheets import compiled


@pytest.fixture(scope="session")
def made() -> Catalogue:
    return compiled()
