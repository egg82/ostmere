"""The real sheets compiled once a process, timed apart from the test that meets them first."""
import pytest
from test_compile_sheets import compiled

from ashfall_app.design.catalogue import Catalogue


@pytest.fixture(scope="session")
def made() -> Catalogue:
    return compiled()
