"""How often the loop stops in a new town on the real sheets while a line runs by a rule, a mix or the queue. The stops are counted, since a
busy host can't change that number."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy import loop
from ashfall_app.economy.hands.line_runs import needs_of
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, OnStore, Otherwise, QueuedRun, Rule, ShareMark, TapRule
from ashfall_app.economy.stores import cap, put
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game import api
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.design.design_sheets import compiled

HOUR = 3600
BEGUN = 120_000
"""Two thirds of the line's bar is done: the store hasn't room for what a whole one takes in a town this young."""
SPAN = 45
"""Seconds, in which the hands stay on that bar."""
MOST = 15
"""Stops in that span. A stop a second is 45."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return compiled()


LINE = CardId("weave_wattle")
"""It takes from one store for another. A line that takes nothing has no mark to cross, and can't show the fault."""


@pytest.fixture(scope="module")
def opened(made: Catalogue) -> Catalogue:
    """With the line open from the start."""
    return replace(made, cards={**made.cards, LINE: replace(made.cards[LINE], when=ALWAYS)})


MIX = Mix(MixId("m"), "m", ())
LOW = 9000, 9500
HIGH = 1000, 500
SET_UPS = ("tap_low", "tap_high", "mix_low", "mix_always", "queue", "queue_and_low")


def set_up(made: Catalogue, town: Save, name: str) -> Save:
    """The stores hold just what the rest of the bar takes, as when a rule has waited for them, and the store it fills is half full where the rule is for a high one."""
    work, line = made.cards[LINE].standing, LINE
    assert work is not None and work.takes
    store = work.makes[0][0]
    low, high = OnStore(store, False, *map(ShareMark, LOW)), OnStore(store, True, *map(ShareMark, HIGH))
    rules: dict[str, tuple[Rule, ...]] = {
        "tap_low": (TapRule(low, line),), "tap_high": (TapRule(high, line),), "mix_low": (MixRule(low, MIX.id),),
        "mix_always": (MixRule(Otherwise(), MIX.id),), "queue": (), "queue_and_low": (TapRule(low, line),)}
    economy = town.economy
    at = Seam().town(economy, made, facts_of(town, made, Seam()))
    filled = dict(needs_of(at, QueuedRun(line, BEGUN)) or {}) | {store: cap(at, store) // 2 if name == "tap_high" else 0}
    economy = replace(economy, stores={**economy.stores, **{s: put(n, economy.time) for s, n in filled.items()}})
    queue = (QueuedRun(line, BEGUN), QueuedRun(line)) if name.startswith("queue") else ()
    day = replace(economy.days.get(PLAYER, Day(None)), active=None, rules=rules[name], bars={} if queue else {line: BEGUN})
    return replace(town, economy=replace(economy, mixes=(replace(MIX, parts=(CardShare(line, 10_000),)),), days={**economy.days, PLAYER: day},
                                         orders=replace(economy.orders, queue=queue)))


@pytest.fixture(scope="module")
def young(opened: Catalogue) -> Save:
    return api.advance(api.new_save(opened, 1, 20 * HOUR), opened, HOUR).save


@pytest.mark.parametrize("name", SET_UPS)
def test_a_town_left_with_a_rule_stops_for_what_changes(opened: Catalogue, young: Save, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    stops, worked = list[int](), set[CardId]()
    events = loop.events

    def counted(at: loop.Instant) -> list[int]:
        stops.append(at.town.economy.time)
        worked.update(card for card, hands in at.table.hands.items() if hands)
        return events(at)
    monkeypatch.setattr(loop, "events", counted)
    town = set_up(opened, young, name)
    api.advance(town, opened, town.economy.time + SPAN)
    assert LINE in worked
    assert 0 < len(stops) <= MOST
