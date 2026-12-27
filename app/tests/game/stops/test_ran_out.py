"""SC43 over the real sheets: the strip says once that a job in the player's mix has used up what it lived on."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import LineKey, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import look, visit
from ashfall_app.game.known import Seam
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save
from ashfall_app.game.show.desk import desk
from tests.economy.small import HOUR
from tests.game.stops.test_a_place_taken import STONES, WOOD, after, holding
from tests.story.conftest import made

__all__ = ["after", "made"]
RAN_OUT = LineKey("ran_out:scavenge")


def heaped(save: Save, units: int) -> Save:
    stores = {**save.economy.stores, StoreId("heap"): put(units * QUANTITY_SCALE, save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=dict(sorted(stores.items()))))


def came(save: Save, made: Catalogue, hours: int) -> Save:
    got = visit(save, made, save.economy.time + hours * HOUR, True)
    assert got.caught_up
    return got.save


def owed(save: Save) -> list[str]:
    return [s.text for s in save.page.last.talk if s.line == RAN_OUT]


def test_it_is_said_once_also_when_the_heap_ran_out_while_the_player_was_away(after: Save, made: Catalogue) -> None:
    save = came(heaped(holding(after, STONES, WOOD), 5), made, 60)
    (text,) = owed(save)
    assert "{" not in text
    again = came(save, made, 2)
    assert owed(again) == [text], "it waits until it has been on screen"
    shown = look(again, made, again.economy.time, Look(), frozenset(), frozenset({RAN_OUT}))
    later = came(shown, made, 2)
    assert RAN_OUT not in later.page.unheard and RAN_OUT not in [s.line for s in later.page.last.talk]


@pytest.mark.parametrize(("jobs", "word"), [((STONES, WOOD), "ran_out"), ((STONES,), "ran_out_all")])
def test_it_says_whether_the_rest_of_the_mix_has_anything_to_do(after: Save, made: Catalogue, jobs: tuple[str, ...], word: str) -> None:
    (text,) = owed(came(heaped(holding(after, *jobs), 0), made, 2))
    words = desk(after, made, Seam()).words.page
    assert text == words[word].replace("{card}", desk(after, made, Seam()).card_name(STONES))


def test_nothing_is_said_of_a_job_that_is_in_no_mix_of_theirs(after: Save, made: Catalogue) -> None:
    assert owed(came(heaped(holding(after, WOOD), 0), made, 2)) == []
