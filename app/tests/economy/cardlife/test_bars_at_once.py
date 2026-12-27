"""Bars that come round again are taken in one step, and nothing that the save or the page has shows it. Each town is left to itself once, and
once more in pieces shorter than a bar, in which no two can be taken together."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again, ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy import loop
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.measures import UNLIT
from ashfall_app.economy.state import AmountMark, CardShare, Day, Finished, Mix, OnStore, Queued, QueuedTap, Rule, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.api import advance
from ashfall_app.game.save import Save
from tests.economy.needs.test_needs import DRAINS, opening
from tests.economy.small import HOUR, line, rate, there
from tests.economy.test_dusk import TOWN
from tests.economy.towns import units
from tests.game.joined import book, job, start

NEEDS = ("warmth", "fullness", "energy")
PIECE = 77
"""Seconds, where a bar is 120."""
HOURS = 3
"""In which 90 bars end."""


def short(card: Card) -> Card:
    return replace(card, work_hh=(Case(ALWAYS, Fraction(1, 30)),), stretch=OPENING)


REST = short(replace(job("rest", 1), stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER))))
DIG, POT, SAW = short(line("dig", {"stone": 30})), short(line("pot", {"meals": 30}, {"roots": 2})), short(line("saw", {"planks": 30}, {"wood": 1}))
"""A bar brings one. The pot's takes two roots for it, and the saw's a wood."""


def while_few(store: str, card: Card, level: int = 1000) -> TapRule:
    return TapRule(OnStore(StoreId(store), False, AmountMark(units(level)), AmountMark(units(level))), card.id)


def room(store: str, holds: int) -> Effect:
    return rate(f"room_{store}", On.CAP, store, holds, Per.STANDING, Do.SET)


def game(*effects: Effect, needy: bool = False) -> Catalogue:
    needs, base = opening(), book(REST, DIG, POT, SAW)
    base = replace(base, cards={c: card for c, card in base.cards.items() if c not in ("wall", "path")}, people={},
                   effects={e.id: e for e in (*effects, *((*DRAINS, *(room(s, 40) for s in NEEDS)) if needy else ()))})
    return replace(base, states={**base.states, **needs.states}, needs=needs.needs) if needy else base


def town(made: Catalogue, *rules: Rule, queue: tuple[Queued, ...] = (), mix: Mapping[str, int] | None = None, **stores: int) -> Save:
    save = start(made, **stores)
    own = Mix(MixId("own"), "own", tuple(CardShare(CardId(card), share) for card, share in (mix or {}).items()))
    return replace(save, economy=replace(save.economy, mixes=(own,), days={PLAYER: Day(own.id if mix else None, rules)},
                                         orders=replace(save.economy.orders, queue=queue)))


class Watch:
    """How often the loop stopped."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.stops, events = 0, loop.events

        def counted(at: loop.Instant) -> list[int]:
            self.stops += 1
            return events(at)
        monkeypatch.setattr(loop, "events", counted)

    def same(self, made: Catalogue, save: Save, hours: int = HOURS, since: int = 0) -> Save:
        """The town so long after, however it is left."""
        after, few = self.alike(made, save, hours, since)
        assert 0 < few < self.stops / 3, "many bars were taken in one step"
        return after

    def alike(self, made: Catalogue, save: Save, hours: int = HOURS, since: int = 0) -> tuple[Save, int]:
        """The same, and how often the loop stopped for the town that was left to itself. The pieces begin after `since` hours."""
        self.stops = 0
        whole = advance(save, made, hours * HOUR)
        few, self.stops = self.stops, 0
        parts, finished = save, list[Finished]()
        for to in (*range(since * HOUR + PIECE, hours * HOUR, PIECE), hours * HOUR):
            piece = advance(parts, made, to)
            parts, finished = piece.save, [*finished, *piece.finished]
        assert whole.save == parts
        assert whole.finished == tuple(finished)
        assert few > 0
        return whole.save, few


@pytest.fixture
def watch(monkeypatch: pytest.MonkeyPatch) -> Watch:
    return Watch(monkeypatch)


def test_bars_of_a_line_in_one_step_are_as_many_by_themselves(watch: Watch) -> None:
    made = game(room("stone", 1000))
    assert there(watch.same(made, town(made, while_few("stone", DIG))).economy, "stone") == 90


def test_bars_of_a_card_in_one_step_are_as_many_by_themselves(watch: Watch) -> None:
    """The page is told of each finish, with the count and the time that it had."""
    made = game()
    assert state_of(watch.same(made, town(made, while_few("stone", REST))).economy, REST.id).stage == 90


def test_a_card_in_a_mix_is_too(watch: Watch) -> None:
    made = game(room("stone", 1000))
    after = watch.same(made, town(made, mix={"rest": 5000, "dig": 5000})).economy
    assert (state_of(after, REST.id).stage, there(after, "stone")) == (45, 45)


def test_they_stop_short_of_a_full_store(watch: Watch) -> None:
    made = game(room("stone", 10))
    assert there(watch.same(made, town(made, while_few("meals", DIG))).economy, "stone") == 10


def test_they_stop_as_a_full_store_has_room_for_a_line_again(watch: Watch) -> None:
    """Ten planks fill the store, and three and a half an hour are used: each time one is gone, the bar that rests ends and one of the saw's begins."""
    made = game(rate("used", On.STORE, "planks", Fraction(-7, 2)), room("planks", 10))
    after = watch.same(made, town(made, while_few("planks", SAW), while_few("stone", REST), wood=100, planks=10)).economy
    assert (there(after, "wood"), state_of(after, REST.id).stage) == (90, 80)


def test_they_stop_as_their_own_store_has_no_room_for_a_whole_thing(watch: Watch) -> None:
    """Four bars or so bring a plank, so several end between the last one that may begin and the store being full. The rule goes by the
    wood, so no mark of its own is near that."""
    slow = short(line("saw", {"planks": 7}, {"wood": 1}))
    made = game(room("planks", 10), room("stone", 1000), room("wood", 1000))
    made = replace(made, cards={**made.cards, slow.id: slow})
    after = watch.same(made, town(made, while_few("wood", slow, 500), while_few("stone", REST), wood=100)).economy
    assert 9 < there(after, "planks") < Fraction(93, 10) and state_of(after, REST.id).stage > 0


def test_they_stop_short_of_the_level_of_a_rule(watch: Watch) -> None:
    """The rule lets go a whole root past its twelve. That is in the hundred and twelfth minute, and the hands go to the stone."""
    made = game(rate("came", On.STORE, "roots", 7), room("stone", 1000))
    after = watch.same(made, town(made, while_few("roots", REST, 12), while_few("stone", DIG))).economy
    assert (state_of(after, REST.id).stage, there(after, "stone")) == (56, 34)


def test_they_stop_short_of_a_need(watch: Watch) -> None:
    """The hands get tired after twenty bars or so, and one that begins then takes twice as long."""
    made = game(room("stone", 1000), needy=True)
    after = watch.same(made, town(made, while_few("stone", DIG), fullness=40, energy=40, warmth=40)).economy
    assert there(after, "energy") == 0 and 50 < there(after, "stone") < 60


def test_they_stop_at_the_count_that_an_entry_of_the_queue_asks_for(watch: Watch) -> None:
    made = game(room("stone", 1000))
    after = watch.same(made, town(made, queue=(QueuedTap(REST.id, times=20),), mix={"dig": 10_000})).economy
    assert (state_of(after, REST.id).stage, there(after, "stone"), after.orders.queue) == (20, 70, ())


def test_they_stop_at_dusk(watch: Watch) -> None:
    """What the lamps' oil is read for then stays so for the night. There is oil for three lamps of the hall's, and none for the road."""
    base = game()
    made = replace(base, effects=TOWN.effects, states={**base.states, **TOWN.states})
    save = town(made, while_few("stone", REST), lamp_nights=3)
    assert save.economy.dusk == 8 * HOUR
    assert watch.same(made, save, 9, since=7).economy.tallies[UNLIT + "oil_out"] == 8 * HOUR


def test_they_stop_at_a_count_that_a_condition_reads(watch: Watch) -> None:
    """The roots come once the card has been done twenty times, in forty minutes."""
    made = game(rate("came", On.STORE, "roots", 6, when=Atom(Fact.STAGE, "rest", Op.AT_LEAST, 20)))
    assert there(watch.same(made, town(made, while_few("stone", REST))).economy, "roots") == 14


def test_they_stop_as_a_line_that_comes_first_can_begin_no_more(watch: Watch) -> None:
    """A root and a half come in for the two that a bar of the pot takes. What the next bar needs is read only as one ends, with the hands
    free, and the roots last for more bars than may begin."""
    made = game(rate("came", On.STORE, "roots", 45), room("meals", 1000))
    after = watch.same(made, town(made, while_few("meals", POT), while_few("stone", REST), roots=20), 2).economy
    assert state_of(after, REST.id).stage > 0 and there(after, "meals") > 35


def test_they_stop_as_another_rules_line_can_begin(watch: Watch) -> None:
    made = game(rate("came", On.STORE, "roots", 7), room("meals", 1000))
    after = watch.same(made, town(made, while_few("meals", POT), while_few("stone", REST))).economy
    assert (there(after, "meals"), state_of(after, REST.id).stage) == (10, 80)


def test_a_card_that_something_fires_with_ends_one_by_one(watch: Watch) -> None:
    """Each finish takes the least there is of a store, and that much comes in once in two bars or three. A bar in which none came looks as
    if the finish took nothing."""
    least = Fraction(1, units(1))
    takes = replace(rate("took", On.STORE, "roots", least, Per.EACH, Do.TAKE), each=(CardTarget(REST.id),))
    made = game(rate("came", On.STORE, "roots", 12 * least), takes)
    after = watch.alike(made, town(made, while_few("stone", REST), roots=0))[0].economy
    assert (state_of(after, REST.id).stage, there(after, "roots")) == (90, 0)
