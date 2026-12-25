"""What somebody gives the post's fire of what it burns (655 D)."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import run
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

DAY = 86_400
type Facts = Mapping[Name, Value]
STANDS: Facts = {(Fact.OPENED, "ii-4"): True, (Fact.SEEN, "post_stands"): True, (Fact.STATE, "season"): "drift"}
BURNS: Facts = {**STANDS, (Fact.OPENED, "ii-6"): True}
CLEAR: Facts = {**BURNS, (Fact.STATE, "season"): "clear"}


def later(made: Catalogue, facts: Facts, parts: int = 1) -> Economy:
    """A day on, in this many steps."""
    economy, known = holding(charwood=100), facts_of(made, facts)
    for n in range(1, parts + 1):
        economy = run(economy, made, known, n * DAY // parts, 1).economy
    return economy


@pytest.mark.parametrize(("facts", "left", "given"), [(BURNS, 76, 100), (CLEAR, 52, 76), (STANDS, 100, 100)])
def test_what_is_given_comes_off_the_fire_and_never_goes_into_the_store(made: Catalogue, facts: Facts, left: int, given: int) -> None:
    hers: Facts = {**facts, (Fact.STATE, "burner_terms"): "hers"}
    assert (there(later(made, facts), "charwood"), there(later(made, hers), "charwood")) == (left, given)


def test_one_step_is_the_same_as_many_with_what_is_given(made: Catalogue) -> None:
    hers: Facts = {**CLEAR, (Fact.STATE, "burner_terms"): "hers"}
    assert there(later(made, hers, 6), "charwood") == there(later(made, hers), "charwood") == 76
