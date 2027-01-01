"""SC83: what a town's needs say: the percent that the engine slows everybody by, and the hours that the pool is short of."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.needs.town import LEFT, NEED, RESTED, slower
from ashfall_app.economy.state import CardState, QueuedRun
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.actions import SetQueue
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.game.shown.test_out_and_left import fires
from tests.story.conftest import made

__all__ = ["made"]


def test_the_chips_add_up_to_what_the_town_is_slowed_by(made: Catalogue) -> None:
    save = fires(made)
    economy = save.economy
    none = Segment(economy.time, 0, 0)
    stores = {**economy.stores, **{StoreId(s): none for s in ("dry_wood", "roots", "meals")}}
    for pot in (0, 1):
        cards = {**economy.cards, CardId("cook_pot"): CardState(pot)}
        now = settled(replace(save, economy=replace(economy, stores=stores, cards=cards)), made, Seam())
        chips = view(now, made).felt
        assert [c.state for c in chips] == ["cold", "hungry"]
        assert sum(Fraction(c.cost.split("%")[0]) for c in chips) == -slower(Seam().town(now.economy, made, facts_of(now, made, Seam())))


@pytest.mark.parametrize(("left", "said"), [(0, "12 hours"), (RESTED // 2, "6 hours"), (RESTED * 23 // 24, "1 hour")], ids=["all gone", "half", "half an hour short"])
def test_tired_says_what_the_pool_lacks_for_each_pair_of_hands(made: Catalogue, left: int, said: str) -> None:
    save = fires(made)
    tallies = {**save.economy.tallies, f"{NEED}tired:0": 1, f"{LEFT}tired": left}
    seen = view(replace(save, economy=replace(save.economy, tallies=tallies)), made)
    why = next(chip.brought for chip in seen.felt if chip.state == "tired")
    assert why is not None and why.text == f"Everybody has about {said} of work to rest off."


def test_the_amount_that_hunger_shows_is_the_one_it_ends_at(made: Catalogue) -> None:
    save = fires(made)

    def holding(at: Save, units: int) -> Save:
        stores = {**at.economy.stores, StoreId("meals"): Segment(at.economy.time, units, 0)}
        economy = replace(at.economy, stores=stores, cards={**at.economy.cards, CardId("cook_pot"): CardState(1)})
        return advance(settled(replace(at, economy=economy), made, Seam()), made, at.economy.time + 1).save

    hungry = holding(save, 0)
    shown = next(c.ends_holding for c in view(hungry, made).felt if c.state == "hungry")
    assert shown is not None and shown[1] > 0
    assert any(c.state == "hungry" for c in view(holding(hungry, shown[1] - 1), made).felt)
    assert not any(c.state == "hungry" for c in view(holding(hungry, shown[1]), made).felt)


def test_next_and_the_tile_say_one_end_of_a_round_that_its_need_ends(made: Catalogue) -> None:
    save, rest = fires(made), CardId("rest_town")
    tallies = {**save.economy.tallies, f"{NEED}tired:0": 1, f"{LEFT}tired": RESTED * 399 // 400}
    got = act(replace(save, economy=replace(save.economy, tallies=tallies)), made, save.economy.time, SetQueue((QueuedRun(rest),)), save.actions)
    assert isinstance(got, Done), got
    begun = advance(got.save, made, save.economy.time + 2).save
    seen = view(begun, made)
    ends = next(c.step_ends_at for c in seen.cards if c.card == rest)
    assert ends is not None and seen.queue.rows[0].left_s == ends - seen.at < 60 < seen.queue.rows[0].work
    assert [len(advance(begun, made, at).save.economy.orders.queue) for at in (ends - 1, ends)] == [1, 0]
