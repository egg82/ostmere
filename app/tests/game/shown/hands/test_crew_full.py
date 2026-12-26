"""The line of a crew's day says what a mix's row says (831): what a full store wastes (SC43), and no line that can't run."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Not
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.economy.state import CardShare, Segment
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import RunMix, SaveMix
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.screen import View
from ashfall_app.game.work import DayView
from tests.economy.small import rate, units
from tests.game.shown.hands.test_crews_job_shown import QUARRY, crewed
from tests.game.shown.test_people_listed import ANN, BOB, HEARTH, begun, met

WOOD = StoreId("wood")
OTHER = replace(QUARRY, id=CardId("reeds"))


def quarrying(size: int | None) -> Catalogue:
    made = crewed(size, beside=True)
    made = replace(made, cards={c: card for c, card in made.cards.items() if c != CardId("walls")})
    room = rate("room", On.CAP, WOOD, 50, Per.STANDING, Do.SET)
    return replace(made, effects={**made.effects, room.id: room}, stores=made.stores | {WOOD})


def shown(made: Catalogue, wood: int, share: int | None = None) -> View:
    save = met(begun(made), ANN, BOB)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, WOOD: Segment(0, units(wood), 0)}))
    for action in (SaveMix(MixId("m"), (CardShare(QUARRY.id, share),)), RunMix(HEARTH, MixId("m"))) if share else ():
        done = act(save, made, save.economy.time, action, save.actions)
        assert isinstance(done, Done), done
        save = done.save
    return view(visit(save, made, save.economy.time + 60, False).save, made)


def theirs(got: View, size: int | None) -> DayView:
    [row] = [d for d in got.days if d.who == HEARTH]
    assert row.person == (ANN if size == 1 else None)
    return row


@pytest.mark.parametrize("size", [None, 1])
@pytest.mark.parametrize("share", [None, 4_000])
def test_a_crews_day_says_what_of_its_line_the_full_store_wastes(size: int | None, share: int | None) -> None:
    made = quarrying(size)
    [made_of_it] = [rate for s in shown(made, 0, share).stores if s.store == WOOD for source, rate in s.sources if source == QUARRY.id]
    assert made_of_it > 0
    assert theirs(shown(made, 0, share), size).full == ()
    [(card, store, wasted)] = theirs(shown(made, 55, share), size).full
    assert (card, store) == (QUARRY.id, WOOD) and abs(wasted - made_of_it) <= 1


def test_a_line_whose_season_is_over_is_not_on_the_day_and_the_others_have_its_part() -> None:
    made = quarrying(None)
    both = replace(made, cards={**made.cards, OTHER.id: OTHER}, lines={**made.lines, "card:reeds": made.lines["card:ore"]})
    assert dict(theirs(shown(both, 0), None).job_parts) == {QUARRY.id: 5_000, OTHER.id: 5_000}
    over = replace(both, cards={**both.cards, OTHER.id: replace(OTHER, when=Not(ALWAYS))})
    assert theirs(shown(over, 0), None).job_parts == ((QUARRY.id, 10_000),)
