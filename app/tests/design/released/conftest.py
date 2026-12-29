"""The list of a release of everything, once for all the cases that are held to it."""
from collections.abc import Mapping

import pytest
from tests.design.design_sheets import compiled

from ashfall_app.design.compile import released
from ashfall_app.design.ids import StretchId


@pytest.fixture(scope="package")
def whole() -> Mapping[str, released.Row]:
    return released.read_released(released.added("", compiled(), StretchId("after-the-ending")))
