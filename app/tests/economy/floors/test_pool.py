"""The stream's one pool of fish (EN112): 60 at the most, both fishing cards draw it down, and a turn into the Still gives back three
times what was left."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.steps import SeasonTurned, Sent, apply
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, begun, there, units
from tests.economy.towns import facts_of, holding

TAKEN = "pool:ii-1/r_pool_holds"
BACK = "ii-1/r_fish_back"
OPEN: dict[Name, Value] = {(Fact.OPENED, "ii-1"): True}
WAY = {"fish_all": "all", "fish_some": "some"}


def left(economy: Economy) -> float:
    return 60 - economy.tallies.get(TAKEN, 0) / units(1)


def town(holds: int | None = None) -> Economy:
    """With no `holds`, a save from before there was a pool to count."""
    economy = holding(fish=0)
    return economy if holds is None else replace(economy, tallies={TAKEN: units(60 - holds)})


def fished(made: Catalogue, economy: Economy, card: str, stage: int = 0) -> tuple[Economy, bool]:
    """One stage of the card, worked and paid. Also whether it was the card's last."""
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, "fish_way"): WAY[card]}
    cards = {**economy.cards, CardId(card): replace(economy.cards.get(CardId(card), CardState()), stage=stage)}
    loop = begun(replace(economy, cards=cards), made, facts, hands={card: 1}, out=1)
    if card == "fish_some":  # A party of one, who is sent.
        loop.economy = apply(loop.economy, made, facts_of(made, facts), (Sent(CardId(card), (PersonId("edward"),)),)).economy
        loop = begun(loop.economy, made, facts, out=1)
    done = loop.run(loop.economy.time + DAY)
    assert done is not None and done.card == card
    pay = made.cards[CardId(card)].pays[0][0]
    return apply(loop.economy, made, facts_of(made, facts), (pay,)).economy, done.last


@pytest.mark.parametrize(("card", "holds", "gets"), [
    ("fish_all", 60, 12), ("fish_all", 5, 5), ("fish_some", 60, 10), ("fish_some", 7, 7), ("fish_some", 0, 0)])
def test_a_stage_pays_what_the_card_says_or_what_is_left(made: Catalogue, card: str, holds: int, gets: int) -> None:
    after, _ = fished(made, town(holds), card)
    assert (there(after, "fish"), left(after)) == (gets, holds - gets)


@pytest.mark.parametrize(("stage", "holds", "stands", "last"), [
    (1, 5, 5, True), (1, 12, 5, True), (1, 13, 2, False), (4, 36, 4, False)])
def test_fish_all_is_done_when_the_pool_is_empty_and_not_before(made: Catalogue, stage: int, holds: int, stands: int, last: bool) -> None:
    after, done = fished(made, town(holds), "fish_all", stage)
    assert (after.cards[CardId("fish_all")].stage, done) == (stands, last)


def turned(made: Catalogue, economy: Economy, season: str, **more: Value) -> Economy:
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, "season"): season, **{(Fact.DONE, k): v for k, v in more.items()}}
    one = replace(made, effects={n: made.effects[n] for n in (EffectId(BACK), EffectId("ii-1/r_pool_holds"))}, cards={}, people={}, bill=())
    return apply(economy, one, facts_of(one, facts), (SeasonTurned(None),)).economy


@pytest.mark.parametrize(("holds", "back"), [(20, 60), (12, 36), (0, 0)])
def test_at_a_turn_into_the_still_it_comes_back_to_three_times_what_was_left(made: Catalogue, holds: int, back: int) -> None:
    assert left(turned(made, town(holds), "still")) == back
    assert left(turned(made, town(holds), "clear")) == holds


def test_a_save_with_no_count_of_it_has_a_full_pool(made: Catalogue) -> None:
    after, done = fished(made, town(), "fish_all", 2)
    assert (left(after), after.cards[CardId("fish_all")].stage, done) == (48, 3, False)
