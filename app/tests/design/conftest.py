"""The real sheets, read and compiled once a session ahead of the tests that read them. As a shared fixture it is timed on its
own (tests/time_gate.py), and no one test is charged for it."""
import pytest


@pytest.fixture(scope="session")
def sheets_compiled() -> None:
    from test_compile_sheets import compiled, raw
    compiled()
    raw()
