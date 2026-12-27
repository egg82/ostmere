"""SC43: a mix that has stopped names the job that took the old one's place. It may only be a job that is open to the player then."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save, view
from ashfall_app.game.save import Save
from ashfall_app.game.work import Named
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.game.shown.leaks import leaks
from tests.game.stops.test_a_place_taken import OWN, WOOD, before, gone, holding
from tests.story.conftest import made

__all__ = ["made"]
OLD, LATER = CardId("cook_roots"), CardId("dig_ore_iron")


@pytest.fixture(scope="module")
def stopped(made: Catalogue) -> Save:
    """The player's mix has stopped, with no stretch open past the first two."""
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    return gone(holding(before(save, OLD), OLD, WOOD), OLD)


def test_the_new_jobs_name_may_be_shown_once_it_is_open(stopped: Save, made: Catalogue) -> None:
    shown = view(stopped, made)
    assert shown.greyed_mixes and not leaks(shown, stopped, made)


def test_the_name_of_a_job_that_isnt_open_is_a_leak(stopped: Save, made: Catalogue) -> None:
    planted = replace(made, carried=tuple(replace(r, to=LATER) if r.id == OLD else r for r in made.carried))
    assert planted.heirs[OLD][1] == LATER
    got = view(stopped, planted)
    assert not got.greyed_mixes and not leaks(got, stopped, planted), "the view waits for it to open"
    named = replace(got, names={**got.names, (Named.CARD, LATER): planted.lines[f"card:{LATER}"][0].text})
    assert f"name card {LATER}" in leaks(named, stopped, planted)


def test_a_mix_without_a_name_goes_by_the_names_of_its_open_jobs(stopped: Save, made: Catalogue) -> None:
    shown = view(stopped, made)
    own, wood = shown.names[Named.MIX, OWN], shown.names[Named.CARD, WOOD]
    assert own.endswith(f" + {wood}") and not leaks(shown, stopped, made)
    later = made.lines[f"card:{LATER}"][0].text
    for name in (f"{wood} + {later}", f"{own} + {later}", later):
        planted = replace(shown, names={**shown.names, (Named.MIX, OWN): name})
        assert leaks(planted, stopped, made) == ["text at view.names"], name
