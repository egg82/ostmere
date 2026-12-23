"""A part of the player's day for each fresh hurt (ruling 488). The first in the game waits for its question, and later ones go by what is set."""
from collections.abc import Iterable
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Outcome
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Value
from ashfall_app.design.effects import Do, Effect, Event, On, Per, PersonTarget
from ashfall_app.design.ids import EffectId, OutcomeId, PersonId
from ashfall_app.design.parts.kept import Laid
from ashfall_app.economy import steps
from ashfall_app.economy.hands.fresh import owed_by_hurt
from ashfall_app.economy.state import Economy
from ashfall_app.engine.core.ids import CardId, OfferId
from tests.economy.hands.test_claims import ME, takes
from tests.economy.small import DAY, OPEN, small
from tests.economy.test_cards_start import JOB, PARTY, WALK, send
from tests.economy.towns import facts_of, holding

HOUR = 3600
WALKERS = (PersonId("m0"), PersonId("m1"))
NEXT, SAFE = CardId("next"), CardId("safe")
WOUND = replace(takes("wound", Fraction(1, 2), "days", ME, Per.EACH), each=(Event("game:hurt"),), cards=(JOB, NEXT), first_waits_for=OfferId("o_wound"),
                when=Atom(Fact.STATE, "way_is_turn"))
ANSWERS: dict[str | None, dict[Name, Value]] = {
    None: {(Fact.STATE, "way_is_turn"): True},
    "turn": {(Fact.STATE, "o_wound"): "turn", (Fact.STATE, "way_is_turn"): True},
    "left": {(Fact.STATE, "o_wound"): "left", (Fact.STATE, "way_is_turn"): True},
    "finish": {(Fact.STATE, "o_wound"): "finish", (Fact.STATE, "way_is_turn"): False}}


def town(harms: bool = True) -> Catalogue:
    ends = (Outcome(OutcomeId("fell"), ALWAYS, (Case(ALWAYS, Fraction(1)),), {}, harms=harms),)
    walks = tuple(replace(WALK, id=card, doer=replace(PARTY, come=WALKERS), stages=1, hours_out=(Case(ALWAYS, 3),), settings=(), outcomes=ends) for card in (JOB, NEXT, SAFE))
    return small(WOUND, cards=walks, mouths=2)


def on(economy: Economy, made: Catalogue, says: dict[Name, Value], hours: int, cuts: Iterable[int] = ()) -> Economy:
    """So many hours on, with the player looking in at the end. A page that is open cuts the span at each of `cuts` too."""
    facts, start = facts_of(made, {**OPEN, **says}), economy.time
    for at in (*cuts, hours, hours):
        while (step := steps.run(economy, made, facts, start + at * HOUR, 1)).stopped:
            economy = step.economy
        economy = steps.apply(step.economy, made, facts, (steps.Watched(),)).economy if at == hours else step.economy
    return economy


def fallen(card: CardId = JOB, harms: bool = True, answer: str | None = None, economy: Economy | None = None) -> Economy:
    """One trip out and back on a card that hurts somebody each time."""
    return on(send(economy or holding(), card, WALKERS), town(harms), ANSWERS[answer], 4)


def owed(economy: Economy) -> list[tuple[str, int]]:
    return [(c.source, c.whole) for c in economy.claims]


ONCE = [("wound", DAY // 2)]


def test_the_first_hurt_waits_for_its_question() -> None:
    assert owed(fallen()) == []


@pytest.mark.parametrize("answer", ["turn", "left"])
def test_the_first_hurt_is_owed_once_as_its_question_is_answered_or_left(answer: str) -> None:
    after = on(fallen(), town(), ANSWERS[answer], 1)
    assert [source for source, _ in owed(after)] == ["wound"] and after.claims[0].work.start >= 4 * HOUR
    assert owed(on(after, town(), ANSWERS[answer], 1)) == ONCE


def test_a_first_hurt_whose_question_is_never_asked_owes_nothing() -> None:
    assert owed(on(fallen(), town(), ANSWERS[None], 5)) == []


def test_a_first_hurt_answered_the_other_way_owes_nothing_when_the_setting_changes() -> None:
    after = on(fallen(), town(), ANSWERS["finish"], 1)
    changed = {**ANSWERS["finish"], (Fact.STATE, "way_is_turn"): True}
    assert owed(after) == owed(on(after, town(), changed, 1)) == []


@pytest.mark.parametrize(("set_to_turn", "claims"), [(True, ONCE), (False, [])])
@pytest.mark.parametrize("answer", ["finish", None])
def test_a_later_hurt_goes_by_what_is_set_as_it_happens(answer: str | None, set_to_turn: bool, claims: list[tuple[str, int]]) -> None:
    """The question was answered so that the first owed nothing, or was never asked."""
    first = on(fallen(), town(), ANSWERS[answer], 1)
    says: dict[Name, Value] = {**ANSWERS[answer], (Fact.STATE, "way_is_turn"): set_to_turn}
    assert owed(on(send(first, NEXT, WALKERS), town(), says, 4)) == claims


def test_only_a_hurt_on_one_of_its_cards_counts() -> None:
    assert owed(on(fallen(harms=False), town(harms=False), ANSWERS["turn"], 1)) == []
    assert owed(on(fallen(SAFE), town(), ANSWERS["turn"], 1)) == []
    assert owed(on(send(fallen(SAFE), JOB, WALKERS), town(), ANSWERS[None], 4)) == [], "still the first of those that count"


def test_the_page_open_or_closed_gives_the_same_save() -> None:
    first, made = on(fallen(), town(), ANSWERS["turn"], 1), town()
    sent = send(first, NEXT, WALKERS)
    closed = on(sent, made, ANSWERS["turn"], 5)
    assert len(closed.claims) >= 1 and closed == on(sent, made, ANSWERS["turn"], 5, cuts=range(1, 5))
    asked = fallen()
    assert on(asked, made, ANSWERS["turn"], 6) == on(asked, made, ANSWERS["turn"], 6, cuts=range(1, 6))


def test_r510_a_second_hurt_while_the_first_still_waits_is_owed_at_once_and_the_first_as_it_is_answered() -> None:
    second = on(send(fallen(), NEXT, WALKERS), town(), ANSWERS[None], 4)
    assert owed(second) == ONCE
    assert len(owed(on(second, town(), ANSWERS["turn"], 1))) == 2


def test_r510_a_trip_that_hurts_two_at_once_is_one_hurt() -> None:
    down = tuple(Effect(EffectId(f"down_{who}"), On.TIME, who, Do.SET, Fraction(2), Per.ONCE, None, (PersonTarget(who),), unit="days",
                        when=Atom(Fact.STATE, "fell"), hurt=Laid.BED) for who in WALKERS)
    made = town()
    made = replace(made, effects={**made.effects, **{e.id: e for e in down}})
    after = on(on(send(holding(), JOB, WALKERS), made, ANSWERS[None], 4), made, {**ANSWERS["turn"], (Fact.STATE, "fell"): True}, 1)
    assert {h.person for h in after.hurts} == set(WALKERS) and owed(after) == ONCE


def test_the_real_rate_counts_the_hurts_of_both_its_cards(made: Catalogue) -> None:
    rates = owed_by_hurt(made)
    assert {card: [e.id for e in found] for card, found in rates.items()} == {
        card: [EffectId("iv-6/r_fresh_turn")] for card in made.effects[EffectId("iv-6/r_fresh_turn")].cards}
    assert len(rates) == 2 and made.effects[EffectId("iv-6/r_fresh_turn")].first_waits_for == "o_fresh"
    assert all(any(o.harms for o in made.cards[card].outcomes) for card in rates)
