"""What today's picture of the opening shows beside what is built, and when the town's picture has it."""

import pytest

from ashfall_app.game.town import picture
from tests.design.design_sheets import compiled
from tests.game.opening.test_handover import made


@pytest.fixture(scope="module", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    compiled()
    made()
