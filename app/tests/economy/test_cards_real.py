"""EN37, EN38, EN39, EN40, EN65 and EN105 on the real sheets."""
import math
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Again, ByParty, Card, EachSeason
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.effects import Do, On, PersonTarget, SkillTarget
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.economy.cardlife.odds import can_hurt
from ashfall_app.economy.cards import Wait, send, state_of, waits
from ashfall_app.economy.hands.pace import skill_pace
from ashfall_app.economy.limits.kinds import of_the_skill, paces
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.economy.steps import Dawn, LightCame, Watched, apply, dawn
from ashfall_app.economy.went import as_it_went
from ashfall_app.engine.core.ids import CardId, SkillId
from tests.economy.small import DAY, HOUR, OPEN, begun, there
from tests.economy.towns import facts_of, holding


def alone(made: Catalogue, *names: str) -> tuple[Catalogue, list[Card]]:
    """The real cards by themselves, always on screen, so that only what each one says of itself is read."""
    cards = [replace(made.cards[CardId(n)], when=ALWAYS) for n in names]
    return replace(made, cards={c.id: c for c in cards}, effects={}, people={}), cards


def test_a_stage_that_needs_something_waits(made: Catalogue) -> None:
    only, (lift, plan) = alone(made, "lift", "forge_plan")
    told = {(card.id, stage): waits(begun(replace(holding(ore=500), cards={card.id: CardState(stage=stage - 1, tapped=True)}), only).now().town, card)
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


def test_a_card_that_is_there_to_be_read_sends_nobody(made: Catalogue) -> None:
    read = [c for c in made.cards.values() if isinstance(c.doer, ByParty) and c.standing is None and c.stages is None and c.hours_out is None and not c.at_dawn
            and not any(case.value for case in (*c.work_hh, *c.inputs))]
    assert len(read) == 3
    for card in read:
        assert isinstance(card.doer, ByParty)
        only, _ = alone(made, card.id)
        loop = begun(send(holding(), card.id, card.doer.if_empty), only)
        assert loop.run(DAY) is None and loop.economy.time == DAY, card.id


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


def test_every_hunt_of_the_night_can_be_tried_again(made: Catalogue) -> None:
    hunts = [c for c in made.cards.values() if c.again is Again.NIGHT]
    assert {c.id for c in hunts} == {"cat_hunt_3", "cat_alone", "hunt_rut", "dog_off_2", "dog_kill_2", "drive_elk", "deep_again"}
    for hunt in hunts:
        only, (card,) = alone(made, hunt.id)
        done = replace(holding(), cards={card.id: CardState(stage=card.stages or 0)})
        assert state_of(dawn(done, only, facts_of(only, OPEN), frozenset(), 1).economy, card.id) == CardState(turns=1)


def test_the_older_card_closes_where_the_sheets_say_so(made: Catalogue) -> None:
    only, (new, old) = alone(made, "cairn_case", "cairn_unpick")
    facts = {**OPEN, (Fact.STATE, "cairn_way"): "break", (Fact.STAGE, "cairn_unpick"): 1}
    people = (PersonId("a"),)
    out = replace(holding(), cards={old.id: CardState(stage=1, trip=Trip(people, (), 0, 0, {}))})
    loop = begun(out, only, facts, out=12)
    assert loop.run(HOUR) is None and loop.afresh and state_of(loop.economy, old.id).trip is None
    trip = state_of(loop.economy, new.id).trip
    assert trip and trip.people == people


def test_the_cards_of_first_light_and_of_the_forge(made: Catalogue) -> None:
    dawns = [c.id for c in made.cards.values() if c.at_dawn]
    assert len(dawns) == 3 and sum(c.full_heat for c in made.cards.values()) == 8
    for name in dawns:
        only, (card,) = alone(made, name)
        loop = begun(holding(), only)
        assert loop.run(DAY) is None and waits(loop.now().town, card) == (Wait.LIGHT,)
        lit = begun(apply(loop.economy, only, loop.live, (LightCame(),)).economy, only)
        done = lit.run(DAY)
        if can_hurt(card, state_of(lit.economy, card.id).chances):
            assert done is None and state_of(lit.economy, card.id).held
            lit = begun(apply(lit.economy, only, lit.live, (Watched(),)).economy, only)
            done = lit.run(DAY)
        assert done and done.card == name and lit.run(9 * DAY) is None


def test_a_real_walk_takes_its_strips_as_it_leaves(made: Catalogue) -> None:
    walk = replace(made.cards[CardId("walk_2")], when=ALWAYS)
    eats = replace(made.effects[EffectId("ii-1/r_walk_eats")], when=ALWAYS)
    assert isinstance(walk.doer, ByParty) and eats.walkers
    only = replace(made, cards={walk.id: walk}, effects={eats.id: eats}, people={})
    stock = {str(s): 200 for case in walk.inputs for s in case.value} | {"smoked_strips": 200}
    for count, takes in ((1, 12), (2, 12), (3, 18), (4, 24)):
        loop = begun(send(holding(**stock), walk.id, walk.doer.come[:count]), only, out=12)
        assert loop.run(1) is None and there(loop.economy, "smoked_strips") == 200 - takes


def test_what_a_real_party_takes_along_stops_nobody(made: Catalogue) -> None:
    for name, walk, store in (("ii-7/r_strip_meat", "walk_2", "smoked_strips"), ("iv-1/r_clerk_bread", "city_walk", "meals")):
        rate = replace(made.effects[EffectId(name)], when=ALWAYS)
        only, (card,) = alone(made, walk)
        only = replace(only, effects={rate.id: rate}, cards={card.id: replace(card, inputs=(), needs={})})
        assert isinstance(card.doer, ByParty)
        for stock, left in ((3, 2), (0, 0)):
            loop = begun(send(holding(**{store: stock}), card.id, (rate.person,) if rate.person else card.doer.come[:1]), only, out=12)
            assert loop.run(1) is None and state_of(loop.economy, card.id).trip and there(loop.economy, store) == left


def test_the_one_real_rate_with_a_person_takes_nothing_when_others_walk(made: Catalogue) -> None:
    ((rate, who),) = [(replace(e, when=ALWAYS), e.person) for e in made.effects.values() if e.person]
    only, (card,) = alone(made, "walk_2")
    only = replace(only, effects={rate.id: rate}, cards={card.id: replace(card, inputs=(), needs={})})
    assert isinstance(card.doer, ByParty) and who in card.doer.come
    others = tuple(p for p in card.doer.come if p != who)
    for people, left in ((others[:1], 3), (others[:2], 3), ((*others[:1], who), 2)):
        loop = begun(send(holding(smoked_strips=3), card.id, people), only, out=12)
        assert loop.run(1) is None and state_of(loop.economy, card.id).trip and there(loop.economy, "smoked_strips") == left


def test_only_a_walk_in_the_open_has_its_food_set(made: Catalogue) -> None:
    """Ruling 342: a rate that sets a need stands in for a card's price in that store."""
    sets = {card for card, effects in plan_of(made).with_card.items() for e in effects if e.on is On.NEED and e.op is Do.SET}
    walks = {"walk_1", "walk_2", "walk_3", "walk_4", "walk_5", "walk_6", "walk_far", "walk_steam"}
    assert sets & walks and sets <= walks


def test_each_burn_is_one_tap_and_two_days(made: Catalogue) -> None:
    for name in ("burn_1", "burn_2", "burn_3"):
        only, (burn,) = alone(made, name)
        ready = replace(only, cards={burn.id: replace(burn, needs={}, settings=())})
        stock = {str(s): 40 for case in burn.inputs for s in case.value if s != "own_days"}
        assert begun(holding(**stock), ready).run(DAY) is None
        loop = begun(send(holding(**stock), burn.id, ()), ready)
        first, second = loop.run(9 * DAY), loop.run(9 * DAY)
        assert first and second and (first.at, second.at, second.last) == (DAY, 2 * DAY, True)


def test_the_paces_that_name_a_skill_alone_reach_its_jobs_and_multiply(made: Catalogue) -> None:
    only, (sort,) = alone(made, "sort_paper")
    paces = (EffectId(f"iii-6/{name}") for name in ("r_lens", "r_floor_whole", "r_reading_whole"))
    loop = begun(holding(), replace(only, effects={i: replace(made.effects[i], when=ALWAYS) for i in paces}), hands={sort.id: 1})
    work = sort.work(bool)
    assert work and loop.run(DAY) and loop.economy.time == math.ceil(work * HOUR * Fraction(4, 5) ** 3)


def test_a_pace_on_a_skill_scoped_to_a_person_is_of_their_hours_alone(made: Catalogue) -> None:
    only, (press,) = alone(made, "press_ward")
    rate = replace(made.effects[EffectId("iv-2/r_press_two")], when=ALWAYS,
                   reaches=(SkillTarget(SkillId("scribing")),), within=(PersonTarget(PersonId("kate")),))
    at = begun(holding(), replace(only, effects={rate.id: rate}, people=made.people)).now().town
    assert [skill_pace(at, PersonId(who), press) for who in ("kate", "piers", "player")] == [2, 1, 1]


def test_a_pace_that_names_a_skill_alone_is_its_jobs_unless_a_field_says_otherwise(made: Catalogue) -> None:
    cards = made.cards.values()
    turned = {e.id for e in made.effects.values() if paces(of_the_skill(e, cards)) and not paces(e)}
    assert turned == {"iii-3/r_smith_lewis", "iii-6/r_lens", "iii-6/r_floor_whole", "iii-6/r_reading_whole", "iii-7/r_letters_sort", "iv-1/r_lost_smith",
                      "iv-2/r_again_lewis", "iv-4/r_keeper_heat"}
