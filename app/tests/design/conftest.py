"""The real sheets, read and compiled once a process. As a shared fixture it is timed on its own (tests/time_gate.py), and no one
test is charged for it."""
import pytest
from test_compile_sheets import raw
from tests.design.design_sheets import compiled

from ashfall_app.design.catalogue import Catalogue


@pytest.fixture(scope="session")
def made() -> Catalogue:
    raw()
    return compiled()
