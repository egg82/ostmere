"""What everybody does while an empty pot holds (EN56, ruling 575; format.md, "Standing cards"). The loop sets the state itself."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import ByParty
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.state import CardState, Learned, Trip
from ashfall_app.engine.core.ids import CardId, MixId, SkillId
from ashfall_app.engine.core.segments import Segment
from tests.economy.hands.test_hands import WOOD, crewed, job, mix, of_crew, on, town
from tests.economy.small import OPEN, line, small, went
from tests.economy.test_empty_stores import COOKED, HOUR

DIG, SNARE = line("dig", {"roots": 6}), line("snare", {"meat": 1})
POT = line("cook_pot", {"meals": 6}, {"roots": 2, "meat": Fraction(1, 2)})
SMOKE, CUT = line("smoke", {"smoked_strips": 4}, {"meat": 4}), line("cut", {"wood": 1})
CARDS = (DIG, SNARE, POT, SMOKE, CUT)
THIRD = Fraction(1, 3)
FOOD = {"dig": THIRD, "snare": THIRD, "cook_pot": THIRD}


def test_everybody_but_the_player_leaves_their_mix_and_gets_food_in_equal_parts() -> None:
    """Whoever set it, in a crew or not. The mix itself is as it was."""
    saws = of_crew(line("saw", {"planks": 1}), WOOD)
    made = crewed(small(cards=(*CARDS, saws), mouths=3), (WOOD, (PersonId("m1"),)))
    wood = mix("wood", cut=10_000)
    loop = town(made, wood, days={"m0": "wood", "wood": "wood", PLAYER: "wood"}, facts=COOKED, roots=20, meat=20)
    assert on(loop) == {"m0": FOOD, "m1": FOOD, "m2": FOOD, PLAYER: {"cut": 1}}
    assert loop.economy.mixes == (wood,) and loop.economy.days[PersonId("m0")].active == MixId("wood")


def test_they_go_back_by_themselves_when_it_ends() -> None:
    made = small(cards=CARDS, mouths=3)
    loop = town(made, mix("wood", cut=10_000), days={"m0": "wood"}, facts=COOKED)
    assert on(loop)[PersonId("m0")][CardId("snare")] > 0
    went(loop, 24)
    assert "no_meal" not in loop.economy.tallies and on(loop)[PersonId("m0")] == {"cut": 1}


def test_nobody_is_called_back_from_a_job_and_nobody_at_an_outpost_comes() -> None:
    """Neither from a job worked by the hand, nor from one that takes time."""
    made = small(cards=(*CARDS, job("walk"), job("away")), mouths=4)
    made = replace(made, people={**made.people, PersonId("m2"): (Case(Atom(Fact.STATE, "m2_is", Op.IS, "town"), True),)})
    loop = town(made, facts={**COOKED, (Fact.STATE, "m2_is"): "post"}, roots=20, meat=20)
    trip = Trip((PersonId("m1"),), (), 0, 0, {})
    gone = CardState(trip=Trip((PersonId("m3"),), (), 0, 0, {}), ends=100 * HOUR)
    loop.economy = replace(loop.economy, cards={CardId("walk"): CardState(work=Segment(0, 0, 0), trip=trip), CardId("away"): gone})
    assert on(loop) == {"m0": FOOD, "m1": {"walk": 1}}


def test_a_build_waits_and_loses_nothing() -> None:
    made = small(cards=(*CARDS, job("shed")), mouths=1)
    loop = town(made, mix("build", shed=10_000), days={"m0": "build"}, facts=COOKED, under_way=("shed",))
    went(loop, Fraction(1, 100))
    assert "shed" not in on(loop)[PersonId("m0")] and loop.economy.cards[CardId("shed")].work == Segment(0, 0, 0)


def test_hands_that_a_card_cant_use_go_to_the_others() -> None:
    """Nothing brings roots, and there are none for the pot."""
    loop = town(small(cards=(SNARE, POT), mouths=2), facts=COOKED)
    assert on(loop) == {"m0": {"snare": 1}, "m1": {"snare": 1}}


def test_a_card_whose_store_is_full_has_no_part() -> None:
    loop = town(small(cards=(DIG, SNARE), mouths=1), facts=COOKED, meat=36)
    assert on(loop) == {"m0": {"dig": 1}}


def test_a_full_store_that_the_pot_draws_on_takes_only_what_is_used() -> None:
    """The digger does what the pot used of the roots, and the rest of that part goes to the other two, once."""
    loop = town(small(cards=(line("dig", {"roots": 60}), SNARE, POT), mouths=3), facts=COOKED, roots=36, meat=20)
    at = loop.now().table
    assert at.hands[CardId("dig")] == Fraction(1, 5) and at.hands[CardId("cook_pot")] == at.hands[CardId("snare")] == Fraction(7, 5)
    assert not at.wasted


def test_everybody_called_gets_a_part_on_a_card_that_one_other_runs_in_ordinary_times() -> None:
    """Ruling 576 (a). The card has one place, and its `from` names one of the three."""
    one = ByParty((Case(ALWAYS, 1),), 1, (PersonId("m0"),), (PersonId("m0"),), ALWAYS, ())
    loop = town(small(cards=(replace(POT, doer=one), SNARE), mouths=3), facts=COOKED, roots=20, meat=20)
    at = loop.now().table
    assert at.each[PersonId("m1")] == at.each[PersonId("m2")] == {"cook_pot": Fraction(1, 2), "snare": Fraction(1, 2)}
    assert at.hands[CardId("cook_pot")] == Fraction(3, 2)


def test_before_anybody_eats_from_the_pot_the_mixes_stand() -> None:
    loop = town(small(cards=CARDS, mouths=1), mix("wood", cut=10_000), days={"m0": "wood"}, facts=OPEN)
    assert on(loop) == {"m0": {"cut": 1}}


FAST = replace(line("dig", {"roots": 60}), skill=(Case(ALWAYS, SkillId("foraging")),))


def test_the_players_own_work_on_a_full_store_keeps_its_pace_and_practice_while_the_pot_is_dry() -> None:
    """Ruling 576 (c). The store is full, so nobody is called to it, and what the player digs is lost."""
    loop = town(small(cards=(FAST, SNARE), mouths=1), mix("dig", dig=10_000), days={PLAYER: "dig"}, facts=COOKED, roots=36)
    at = loop.now().table
    assert at.each[PLAYER] == {"dig": 1} and at.wasted == {"dig": 1}
    loop.economy = replace(loop.economy, skills={SkillId("foraging"): Learned()})
    went(loop, 1)
    assert "no_meal" in loop.economy.tallies and loop.economy.skills[SkillId("foraging")].work != Segment(0, 0, 0)


def test_what_the_player_takes_off_a_stopped_card_goes_to_a_full_store_as_ever() -> None:
    """Ruling 576 (c). There is no meat for the pot, so both halves of the player's day are on roots, pot dry or not."""
    made = small(cards=(FAST, POT), mouths=1)
    for meals in (20, 0):
        loop = town(made, mix("both", dig=5_000, cook_pot=5_000), days={PLAYER: "both"}, facts=COOKED, roots=36, meals=meals)
        assert on(loop)[PLAYER] == {"dig": 1}


def test_a_player_who_makes_enough_alone_leaves_the_called_hands_to_the_other_cards() -> None:
    loop = town(small(cards=(FAST, SNARE, POT), mouths=3), mix("dig", dig=10_000), days={PLAYER: "dig"}, facts=COOKED, roots=36, meat=20)
    at = loop.now().table
    assert at.each[PLAYER] == {"dig": 1}
    assert at.each[PersonId("m0")] == at.each[PersonId("m1")] == {"snare": Fraction(1, 2), "cook_pot": Fraction(1, 2)}


def test_the_called_hands_make_what_the_pot_still_needs_after_the_players_part() -> None:
    """The pot draws 12 as the hands are first shared out. The player digs 9 of it, and the three called dig the other 3."""
    made = small(cards=(line("dig", {"roots": 9}), SNARE, POT), mouths=3)
    loop = town(made, mix("dig", dig=10_000), days={PLAYER: "dig"}, facts=COOKED, roots=36, meat=20)
    at = loop.now().table
    assert at.each[PLAYER] == {"dig": 1} and at.hands[CardId("dig")] == Fraction(4, 3)
    assert at.each[PersonId("m0")][CardId("dig")] == Fraction(1, 9) and not at.wasted
