"""The camp fills by the work done, as on main (rules/expand/convert.py, `_with_camp`), on the opening's own records."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import OPENING, BeatId, StateId
from ashfall_app.economy.shares import Table
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.state import Segment
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, advance
from ashfall_app.story.state import Since
from tests.design.opening.test_opening_is_mains import old
from tests.economy.small import begun as pinned_to, there, through
from tests.economy.towns import holding
from tests.game.opening.player import begun, catalogue

CAMP, REST, CLEAR, WALK = StoreId("camp"), CardId("rest"), CardId("clear_spot"), CardId("n1_walk_ridge")
OPEN: dict[Name, Value] = {(Fact.OPENED, str(OPENING)): True}
BY_THE_CLOCK = CardId("walk_ridge")
"""It takes 4 hours of the player's whole share, and no hands."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return catalogue()[0]


def at_work(card: CardId, camp: int = 0) -> Economy:
    """Nothing is low, so nothing slows the hands."""
    economy = holding(camp=camp, warmth=10, fullness=10, energy=5)
    return replace(economy, cards={card: CardState(work=Segment(0, 0, 0, None))})


def table(made: Catalogue, economy: Economy, card: CardId, hands: Fraction) -> Table:
    return pinned_to(economy, made, OPEN, hands={str(card): hands}).now().table


def by_hand() -> tuple[CardId, ...]:
    """Main's cards with no lane or on the lane that is ruled, but for the lines of the mix."""
    cards = catalogue()[0].cards
    named = [CardId(c["id"]) for c in old("cards") if c.get("lane") in (None, "n1") and CardId(c["id"]) in cards]
    return tuple(c for c in named if cards[c].standing is None and c != BY_THE_CLOCK)


@pytest.mark.parametrize("hands", [Fraction(1), Fraction(1, 6), Fraction(1, 2), Fraction(4, 5), Fraction(6, 5)])
def test_a_card_fills_the_camp_by_the_hands_on_it(made: Catalogue, hands: Fraction) -> None:
    """Alone, at a share of the mix, with slowed hands, and with the crew n1's once build_shelter is done."""
    cards = by_hand()
    assert len(cards) == 28
    assert {c: table(made, at_work(c), c, hands).rates.get(CAMP) for c in cards} == dict.fromkeys(cards, 3600 * hands)


@pytest.mark.parametrize("hands", [Fraction(1), Fraction(1, 6)])
def test_rest_fills_the_camp_and_the_energy_at_once(made: Catalogue, hands: Fraction) -> None:
    after = through(pinned_to(at_work(REST), made, OPEN, hands={"rest": hands}), 6).economy
    assert there(after, "camp") == 6 * hands
    lines = table(made, at_work(REST), REST, hands).lines
    assert sum(line.gets for line in lines if line.store == "energy" and line.gets > 0) == 2400 * hands


def test_a_full_camp_holds_no_card_up(made: Catalogue) -> None:
    """Main pauses a card for the stores of its outcomes, and the camp is none (engine/cards/full.py)."""
    now = table(made, at_work(CLEAR, 53999), CLEAR, Fraction(1))
    assert now.hands[CLEAR] == 1 and now.rates[CAMP] == 0


@pytest.mark.parametrize("card", ["smoke_catch", "smoke_roots"])
def test_a_card_that_passes_by_itself_fills_nothing(made: Catalogue, card: str) -> None:
    assert [c["lane"] for c in old("cards") if c["id"] == card] == ["smoke"]
    assert not table(made, at_work(CardId(card)), CardId(card), Fraction(1)).rates.get(CAMP)


@pytest.mark.parametrize(("answer", "card", "built", "pace"), [
    ("she_goes", WALK, True, Fraction(6, 5)), ("she_goes", WALK, False, 1), ("go", BY_THE_CLOCK, True, 1 + Fraction(6, 5))])
def test_the_walk_fills_the_camp_at_its_pace(made: Catalogue, answer: str, card: CardId, built: bool, pace: Fraction) -> None:
    """The player has nothing else to do, and the crew n1 is on its own mix where it doesn't walk. On main, in the play she_goes, the camp
    gains 2334.094 from 29417 to 30478: 1 a second from the player, and 6/5 from the crew n1."""
    save = begun(made).save
    done = {CardId(c): CardState(stage=1) for c in ("take_stock", *(("build_shelter",) if built else ()))}
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, **done},
                                         stores={**save.economy.stores, CAMP: put(0, save.economy.time)}),
                   story=replace(save.story, seen={**save.story.seen, BeatId("t_wall"): Since(0, 1)},
                                 states={**save.story.states, StateId("o_cart_opening"): answer}))
    if card == BY_THE_CLOCK:
        sent = act(save, made, save.economy.time, Send(card, ()), save.actions)
        assert isinstance(sent, Done)
        save = sent.save
    after = advance(save, made, save.economy.time + 600).save.economy
    assert there(after, "camp") == 600 * pace
