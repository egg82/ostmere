"""`nobody_on` (ruling 461, SC25): it stands in place of the end time on a card under way that the player can work on, while nobody has
hands on it and it waits for nothing else. Each case on one small save."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, On, Per, PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, EffectId, PersonId
from ashfall_app.economy.hands.days import Day
from ashfall_app.economy.state import CardShare, CardState, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.economy.small import rate
from tests.game.shown.test_view_small import SHED, begun, book, word

UNDER_WAY = CardState(work=Segment(0, 0, 0))


def made(doer: str = "player", claimed: int = 0) -> Catalogue:
    """`shed` takes five hours of `doer`'s work. `claimed` percent of the player's day goes before it."""
    book_ = book()
    shed = replace(book_.cards[SHED], doer=ByCrew(PersonTarget(PersonId(doer))), work_hh=(Case(ALWAYS, Fraction(5)),))
    asks = replace(rate("a", On.SHARE, "x", claimed, Per.DAY, Do.TAKE, unit="percent"), reaches=(PersonTarget(PLAYER),))
    return replace(book_, cards={**book_.cards, SHED: shed}, effects={**book_.effects, EffectId("a"): asks},
                   screens=(*book_.screens, word("state", "nobody_on")))


def under_way(catalogue: Catalogue, state: CardState = UNDER_WAY, mine: bool = False,
              others: dict[CardId, CardState] | None = None) -> Save:
    save = begun(catalogue)
    economy = replace(save.economy, cards={SHED: state, **(others or {})})
    if mine:
        economy = replace(economy, mixes=(Mix(MixId("m"), "", (CardShare(SHED, 10_000),)),), days={PLAYER: Day(MixId("m"))})
    return replace(save, economy=economy)


def said(catalogue: Catalogue, save: Save) -> tuple[bool, bool]:
    """Whether the card says that nobody is on it, and whether it has an end time."""
    [card] = [c for c in view(save, catalogue).cards if c.card == SHED]
    return card.nobody_on, card.ready_at is not None


def test_a_card_under_way_with_nobody_on_it_says_so_in_place_of_its_end_time():
    catalogue = made()
    save = under_way(catalogue)
    assert said(catalogue, save) == (True, False)
    got = wire_view(view(save, catalogue))
    assert [c.nobody_on for c in got.cards if c.card == SHED] == [True]
    assert {w.word: w.text for w in got.own_words}["nobody_on"] == "the nobody_on"


def test_with_the_players_hands_on_it_it_has_an_end_time_and_says_nothing():
    catalogue = made()
    assert said(catalogue, under_way(catalogue, mine=True)) == (False, True)


@pytest.mark.parametrize(("catalogue", "state", "others"), [
    (made(), CardState(), None),
    (made(), replace(UNDER_WAY, held=True), None),
    (made(), replace(UNDER_WAY, ends=9_000), None),
    (made(), UNDER_WAY, {CardId("late"): CardState(work=Segment(0, 0, 0), whole_day=True)}),
    (made(claimed=100), UNDER_WAY, None),
    (made("zed"), UNDER_WAY, None),
], ids=["not_under_way", "waits_for_a_visit", "runs_by_the_clock", "the_day_is_on_another", "claims_take_the_day", "not_the_players"])
def test_one_that_waits_for_something_else_or_is_not_the_players_to_work_doesnt(catalogue: Catalogue, state: CardState,
                                                                             others: dict[CardId, CardState] | None):
    assert said(catalogue, under_way(catalogue, state, others=others))[0] is False


def test_one_left_alone_says_how_much_of_it_is_done():
    catalogue = made()
    [card] = [c for c in view(under_way(catalogue, CardState(work=Segment(0, 2 * 3600 * 1000, 0))), catalogue).cards if c.card == SHED]
    assert card.progress is not None and (card.nobody_on, card.progress.done_ms, card.progress.gain_ms) == (True, 2 * 3600 * 1000, 0)


def test_one_left_that_no_tap_takes_up_says_when_the_hands_are_free_again():
    catalogue = made()
    shed = replace(catalogue.cards[SHED], stretch=OPENING)
    late = replace(shed, id=CardId("late"))
    catalogue = replace(catalogue, cards={**catalogue.cards, SHED: shed, late.id: late})
    save = under_way(catalogue, replace(UNDER_WAY, tapped=True), others={late.id: replace(UNDER_WAY, tapped=True)})
    save = replace(save, economy=replace(save.economy, days={PLAYER: Day(None, tap=late.id)}))
    shown = {c.card: c for c in view(save, catalogue).cards}
    assert (shown[SHED].nobody_on, shown[late.id].ready_at is not None) == (True, True)
    assert shown[SHED].opens_at == shown[late.id].ready_at
