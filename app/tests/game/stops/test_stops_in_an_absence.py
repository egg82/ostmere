"""How often the loop stops while a town on the real sheets is left for hours, with short bars that come round again and again. The stops are
counted, since a busy host can't change that number."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy import loop
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.hands.times import WORKED
from ashfall_app.economy.state import AmountMark, CardShare, Day, Mix, OnStore, Queued, QueuedRun, ShareMark, TapRule
from ashfall_app.economy.stores import cap, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game import api
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.design.design_sheets import compiled
from tests.game.opening.test_handover import PLAYS, pair

HOUR = 3600
REST, CUT, GATHER = CardId("rest"), CardId("woodcutting"), CardId("gather_wood")
WOOD, STONES = StoreId("damp_wood"), StoreId("stones")
"""A bar of the rest is ten seconds, and one of the wood four."""
ALWAYS_ON = OnStore(STONES, False, AmountMark(units(10_000)), AmountMark(units(10_000)))


@pytest.fixture(scope="module")
def made() -> Catalogue:
    """With the three cards open from the start."""
    sheets = compiled()
    return replace(sheets, cards={**sheets.cards, **{c: replace(sheets.cards[c], when=ALWAYS) for c in (REST, CUT, GATHER)}})


@pytest.fixture(scope="module")
def young(made: Catalogue) -> Save:
    return api.advance(api.new_save(made, 1, 20 * HOUR), made, HOUR).save


@pytest.fixture
def stops(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    out, events = list[int](), loop.events

    def counted(at: loop.Instant) -> list[int]:
        out.append(at.town.economy.time)
        return events(at)
    monkeypatch.setattr(loop, "events", counted)
    return out


def left_with(save: Save, *rules: TapRule, queue: tuple[Queued, ...] = (), **shares: int) -> Save:
    mix = Mix(MixId("m"), "m", tuple(CardShare(CardId(c), bp) for c, bp in shares.items()))
    economy = save.economy
    day = Day(mix.id if shares else None, rules)
    return replace(save, economy=replace(economy, mixes=(*economy.mixes, mix), days={**economy.days, PLAYER: day}, orders=replace(economy.orders, queue=queue)))


def full_of(save: Save, made: Catalogue, store: StoreId) -> Save:
    at = Seam().town(save.economy, made, facts_of(save, made, Seam()))
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, store: put(cap(at, store), save.economy.time)}))


def test_a_rule_that_taps_the_rest(made: Catalogue, young: Save, stops: list[int]) -> None:
    town = left_with(young, TapRule(ALWAYS_ON, REST))
    after = api.advance(town, made, 3 * HOUR).save
    assert state_of(after.economy, REST).stage > 500
    assert 0 < len(stops) <= 40, "16 as this was written"


def test_the_rest_in_a_mix(made: Catalogue, young: Save, stops: list[int]) -> None:
    after = api.advance(left_with(young, rest=5000, gather_wood=5000), made, 3 * HOUR).save
    assert state_of(after.economy, REST).stage > 250
    assert 0 < len(stops) <= 70, "29 as this was written"


def test_a_run_over_a_full_store(made: Catalogue, young: Save, stops: list[int]) -> None:
    town = left_with(full_of(young, made, WOOD), TapRule(OnStore(WOOD, True, ShareMark(7000), ShareMark(4000)), CUT), queue=(QueuedRun(CUT), QueuedRun(CUT)))
    after = api.advance(town, made, 2 * HOUR).save
    assert after.economy.tallies[WORKED + CUT] > 500 * 4000 and after.economy.orders.queue == town.economy.orders.queue, "the rule's rounds are none of theirs"
    assert 0 < len(stops) <= 110, "53 as this was written"


def test_a_town_after_the_opening(made: Catalogue, stops: list[int]) -> None:
    """No bar comes round in it: a mark that is crossed again and again is what would show here."""
    save = pair(PLAYS[0])[1]
    api.advance(save, made, save.economy.time + 8 * HOUR)
    assert 0 < len(stops) <= 45, "19 as this was written"
