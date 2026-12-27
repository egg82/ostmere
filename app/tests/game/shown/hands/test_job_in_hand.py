"""`job` (rulings 462 and 463): the card that the player's hands are on, whoever put them there, and in `rule_on` the rule that did."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import Again, ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.hands.days import Day
from ashfall_app.economy.state import AmountMark, CardState, Mix, OnStore, Queued, QueuedMix, QueuedTap, Rule, StoreAt, TapRule
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.economy.hands.test_hands import CUT
from tests.economy.small import HOUR
from tests.economy.towns import units
from tests.game.shown.test_view_small import SHED, WOOD, begun, book, word
from tests.story import small
from tests.game.joined import done_work

LOW = OnStore(WOOD, False, AmountMark(units(2)), AmountMark(units(4)))


def made() -> Catalogue:
    """`cut` is a line of three hours, and `shed` a job of two by the player's own tap."""
    book_ = book()
    shed = replace(small.card("shed"), stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER)), stretch=OPENING,
                   work_hh=(Case(ALWAYS, Fraction(2)),))
    cut = replace(CUT, work_hh=(Case(ALWAYS, Fraction(3)),), stretch=OPENING)
    return replace(book_, cards={**book_.cards, SHED: shed, cut.id: cut}, lines={**book_.lines, "card:cut": (small.line("name_cut", "card:cut"),)},
                   screens=(*book_.screens, word("item", "stone")))


def ruled(catalogue: Catalogue, *rules: Rule, **day: object) -> Save:
    save = begun(catalogue)
    economy = replace(save.economy, days={PLAYER: replace(Day(None, rules), **day)}, stores={WOOD: Segment(0, units(1), 0)})
    return replace(save, economy=economy, story=replace(save.story, opened=frozenset({OPENING})))


def tap(card: str) -> TapRule:
    return TapRule(LOW, CardId(card))


def test_a_line_that_a_rule_runs_is_the_job_and_says_how_far_it_is() -> None:
    catalogue = made()
    save = ruled(catalogue, tap("cut"), tap("shed"), tap=CardId("cut"), bars={CardId("cut"): 0}, on=(0, 1))
    got = view(save, catalogue)
    assert (got.days[0].job, got.days[0].on, got.days[0].running) == ("cut", 0, None)
    [card] = [c for c in got.cards if c.card == "cut"]
    assert (done_work(card), card.ready_at) == (0, 3 * HOUR)
    sent = wire_view(got).days[0]
    assert (sent.job, sent.rule_on) == ("cut", 0)


@pytest.mark.parametrize(("rules", "rule"), [((), None), ((tap("cut"),), None), ((tap("cut"), tap("shed")), 1)],
                         ids=["by_hand", "another_cards_rule", "its_own_rule_behind_another"])
def test_a_tapped_job_is_named_with_its_rule_if_one_has_it(rules: tuple[Rule, ...], rule: int | None) -> None:
    catalogue = made()
    save = ruled(catalogue, *rules, tap=SHED, on=tuple(range(len(rules))))
    save = replace(save, economy=replace(save.economy, cards={SHED: CardState(work=Segment(0, 0, 0), tapped=True)}))
    got = view(save, catalogue).days[0]
    assert (got.job, got.on) == ("shed", rule)


def test_with_nothing_in_hand_there_is_no_job() -> None:
    catalogue = made()
    assert view(ruled(catalogue), catalogue).days[0].job is None


def test_a_rule_that_cant_run_is_passed_over_while_a_job_is_tapped() -> None:
    """The page says "after" on the row that will run once the job is done, so it has to know which can't (689)."""
    catalogue = made()
    gone = replace(catalogue.cards[CUT.id], when=small.flag("met"))
    catalogue = replace(catalogue, cards={**catalogue.cards, CUT.id: gone})
    save = ruled(catalogue, tap("cut"), tap=SHED, on=(0,))
    save = replace(save, economy=replace(save.economy, cards={SHED: CardState(work=Segment(0, 0, 0), tapped=True)}))
    got = view(save, catalogue).days[0]
    assert (got.job, got.on, got.holding, got.passed) == ("shed", None, (0,), (0,))


@pytest.mark.parametrize(("entries", "can"), [((), False), ((QueuedMix(MixId("m"), StoreAt(WOOD, units(9))),), True),
                                              ((QueuedTap(SHED, 1),), False)], ids=["nothing", "a_mix", "a_job_that_waits"])
def test_next_says_whether_an_entry_of_it_can_start(entries: tuple[Queued, ...], can: bool) -> None:
    catalogue = made()
    waits = replace(catalogue.cards[SHED], when=small.flag("met"))
    catalogue = replace(catalogue, cards={**catalogue.cards, SHED: waits})
    save = ruled(catalogue)
    save = replace(save, economy=replace(save.economy, orders=replace(save.economy.orders, queue=entries), mixes=(Mix(MixId("m"), "M", ()),)))
    assert wire_view(view(save, catalogue)).queued_can is can
