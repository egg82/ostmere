"""EN37, EN38, EN39, EN40, EN65 and EN105 on the real sheets."""
from dataclasses import replace

from ashfall_app.design.cards import ByParty, Card, EachSeason
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.cards import Wait, send, state_of, waits
from ashfall_app.economy.state import CardState
from ashfall_app.economy.steps import Dawn, dawn
from ashfall_app.economy.went import as_it_went
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, OPEN, begun
from tests.economy.towns import facts_of, holding


def alone(made: Catalogue, *names: str) -> tuple[Catalogue, list[Card]]:
    """The real cards by themselves, always on screen, so that only what each one says of itself is read."""
    cards = [replace(made.cards[CardId(n)], when=ALWAYS) for n in names]
    return replace(made, cards={c.id: c for c in cards}, effects={}, people={}), cards


def test_a_stage_that_needs_something_waits(made: Catalogue) -> None:
    only, (lift, plan) = alone(made, "lift", "forge_plan")
    told = {(card.id, stage): waits(begun(replace(holding(ore=500), cards={card.id: CardState(stage=stage - 1)}), only).now().town, card)
            for card in (lift, plan) for stage in card.needs}
    assert told[plan.id, 1] == (Wait.NEEDS,) and any(Wait.NEEDS in why for (name, _), why in told.items() if name == "lift")
    loop = begun(holding(ore=500), replace(only, cards={plan.id: plan}))
    assert loop.run(DAY) is None and state_of(loop.economy, plan.id).stage == 0


def test_a_walk_without_end_goes_again_with_the_same_people(made: Catalogue) -> None:
    only, (walk,) = alone(made, "near_street")
    assert walk.stages is None and isinstance(walk.doer, ByParty) and walk.brings
    stock = {str(s): 200 for case in walk.inputs for s in case.value}
    who = (walk.doer.come[1],)
    loop = begun(send(holding(**stock), walk.id, who), only, out=12)
    trips = [loop.run(20 * DAY) for _ in range(3)]
    assert all(t and t.trip and t.trip.people == who and t.brought for t in trips)
    off = begun(send(loop.economy, walk.id, ()), only, out=12)
    assert off.run(40 * DAY) is None


def test_a_setting_that_isnt_offered_falls(made: Catalogue) -> None:
    only, (burn,) = alone(made, "burn_1")
    setting = burn.settings[0]
    loop = begun(holding(), only, {**OPEN, (Fact.STATE, setting.state): "marian"})
    assert loop.run(DAY) is None and [list(s) for s in loop.sets] == [[setting.state]]
    assert state_of(loop.economy, burn.id).fell == {setting.state}


def test_marks_tell_two_parties_apart(made: Catalogue) -> None:
    only, (walk,) = alone(made, "walk_2")
    assert isinstance(walk.doer, ByParty)
    told = set[tuple[int, ...]]()
    for who in walk.doer.come:
        loop = begun(send(holding(smoked_strips=20), walk.id, (PersonId(who),)), only, {**OPEN, (Fact.STATE, "walk_food"): "walked"}, out=12)
        done = loop.run(5 * DAY)
        assert done and done.last
        facts = as_it_went(loop.now().town, walk.id, done.trip, done.settings)
        told.add(tuple(n for n, mark in enumerate(walk.marks) if facts.holds(mark.when)))
    assert len(told) > 1


def test_every_card_a_season_brings_comes_back(made: Catalogue) -> None:
    cards = [c for c in made.cards.values() if isinstance(c.again, EachSeason)]
    assert {"retie_runs", "shoe_piles"} <= {c.id for c in cards}
    for card in cards:
        assert isinstance(card.again, EachSeason)
        done = replace(state_of(holding(), card.id), stage=card.stages or 0)
        economy, facts = replace(holding(), cards={card.id: done}), facts_of(made, {(Fact.STATE, "season"): card.again.season})
        assert state_of(dawn(economy, made, facts, frozenset({Dawn.TURN}), 1).economy, card.id).stage == 0
        assert state_of(dawn(economy, made, facts, frozenset(), 1).economy, card.id).stage == card.stages


def test_each_burn_is_one_tap_and_two_days(made: Catalogue) -> None:
    for name in ("burn_1", "burn_2", "burn_3"):
        only, (burn,) = alone(made, name)
        ready = replace(only, cards={burn.id: replace(burn, needs={}, settings=())})
        stock = {str(s): 40 for case in burn.inputs for s in case.value if s != "own_days"}
        assert begun(holding(**stock), ready).run(DAY) is None
        loop = begun(send(holding(**stock), burn.id, ()), ready)
        first, second = loop.run(9 * DAY), loop.run(9 * DAY)
        assert first and second and (first.at, second.at, second.last) == (DAY, 2 * DAY, True)
