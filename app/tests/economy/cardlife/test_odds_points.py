"""Rulings 442 and 445, EN107: what moves the chances of a card after they are scaled to a hundred, all of it added once."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByParty, Card, Outcome, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Name, Op, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, Flow, Measured, On, Per, SkillTarget, Target, Top
from ashfall_app.design.ids import PLAYER, EffectId, OutcomeId, PersonId
from ashfall_app.economy.cardlife.odds import WORST
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.owners import owing
from ashfall_app.economy.skills.tops import steps as levels
from ashfall_app.economy.state import Economy, Learned
from ashfall_app.economy.steps import begin, odds
from ashfall_app.engine.core.ids import CardId, SkillId
from ashfall_app.engine.core.segments import Segment
from tests.economy.cardlife.test_odds import FIRST_HOURS, able
from tests.economy.cardlife.test_parties import WALK, walk
from tests.economy.small import HOUR, OPEN, Played, small, went
from tests.economy.towns import facts_of, holding
from tests.story.small import state

JOHN, DAVY, A = PersonId("john"), PersonId("davy"), PersonId("m0")
LIFT = Effect(EffectId("lift"), On.TOP, "combat", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(SkillId("combat"), Top.OLD),),
              sized_hh=Fraction(19))


def odds_rate(name: str, op: Do, amount: int, per: Per, reaches: tuple[Target, ...], **more: object) -> Effect:
    return replace(Effect(EffectId(name), On.ODDS, name, op, Fraction(amount), per, None, reaches, unit="percent_points"), **more)


def level(points: int) -> Effect:
    return odds_rate("level", Do.TAKE, points, Per.EACH, (WORST,))


MARKED = odds_rate("marked", Do.ADD, -10, Per.EACH, (Flow.TOWN,), each=(Measured("game:marked_people"),))
WARD = odds_rate("ward", Do.ADD, 10, Per.STANDING, (CardTarget(WALK),), within=(CardTarget(WALK),))


def comes(name: str, chance: str, worst: bool = False, when: Condition = ALWAYS, reading: Condition | None = None) -> Outcome:
    cases = (*((Case(reading, Fraction(chance)),) if reading else ()), Case(ALWAYS, Fraction(chance)))
    return Outcome(OutcomeId(name), when, cases, {}, worst=worst)


FOUR = (comes("won", "0.5"), comes("lost", "0.2"), comes("hurt", "0.2", True), comes("dead", "0.1", True))


def game(card: Card, *rates: Effect) -> Catalogue:
    flags = (replace(state(f), mark_of=who) for f, who in (("john_arm", JOHN), ("davy_limp", DAVY)))
    return replace(small(LIFT, *rates, cards=(card,)), states={s.id: s for s in flags})


def risky(*outcomes: Outcome) -> Card:
    return walk(outcomes=outcomes or FOUR, slots=4)


def chances(made: Catalogue, party: tuple[PersonId, ...] = (PLAYER,), risen: int = 0, *flags: str) -> dict[str, Fraction]:
    economy: Economy = begin(made, 20 * HOUR)
    if risen:
        economy = replace(economy, skills={SkillId("combat"): Learned(Segment(0, sum(levels(LIFT)[:risen]), 0), (LIFT.id,))})
    facts: dict[Name, Value] = {**OPEN, **{(Fact.STATE, f): True for f in flags}}
    got = dict(odds(economy, made, facts_of(made, facts), CardId("walk"), party).chances)
    assert sum(got.values()) == 1 and all(n >= 0 for n in got.values()), got
    return {str(name): n * 100 for name, n in got.items()}


def test_the_points_come_off_the_marked_outcomes_together_and_in_proportion_onto_the_first() -> None:
    made = game(risky(), level(3))
    assert chances(made, risen=1) == {"won": 53, "lost": 20, "hurt": 18, "dead": 9}
    assert chances(made, (A,), risen=1) == {"won": 50, "lost": 20, "hurt": 20, "dead": 10}
    assert chances(made) == {"won": 50, "lost": 20, "hurt": 20, "dead": 10}


def test_the_marked_outcomes_never_go_below_one_in_a_hundred_together() -> None:
    made = game(risky(), level(20))
    assert chances(made, risen=2) == {"won": 79, "lost": 20, "hurt": Fraction(2, 3), "dead": Fraction(1, 3)}


def test_with_nothing_marked_nothing_is_moved_even_where_an_outcome_hurts() -> None:
    told = replace(comes("hurt", "0.3"), sets={"player_is": SetTo("hurt")}, harms=True)
    made = game(risky(comes("won", "0.7"), told), level(3))
    assert chances(made, risen=1) == {"won": 70, "hurt": 30}


def test_the_first_that_can_happen_gets_them_and_only_marked_ones_that_can_happen_give_them() -> None:
    never = Atom(Fact.STATE, "off", Op.TRUE, None)
    made = game(risky(comes("first", "0.4", when=never), comes("won", "0.5"), comes("hurt", "0.3", True), comes("dead", "0.2", True, never)),
                level(3))
    assert chances(made, risen=1) == {"won": Fraction(125, 2) + 3, "hurt": Fraction(75, 2) - 3}


def test_an_outcome_with_no_chance_cannot_happen_so_it_gets_none_of_them() -> None:
    made = game(risky(comes("nil", "0"), comes("won", "0.5"), comes("hurt", "0.5", True)), level(3))
    assert chances(made, risen=1) == {"nil": 0, "won": 53, "hurt": 47}


def test_each_marked_person_in_the_party_takes_from_the_good_outcome_for_the_others_in_proportion() -> None:
    made = game(risky(), MARKED)
    assert chances(made, (JOHN, A), 0, "john_arm", "davy_limp") == {"won": 40, "lost": 24, "hurt": 24, "dead": 12}
    assert chances(made, (JOHN, DAVY), 0, "john_arm", "davy_limp") == {"won": 30, "lost": 28, "hurt": 28, "dead": 14}
    assert chances(made, (JOHN, DAVY), 0) == {"won": 50, "lost": 20, "hurt": 20, "dead": 10}


def test_the_good_outcome_never_falls_below_five_in_a_hundred_for_marks() -> None:
    made = game(risky(comes("won", "0.12"), comes("lost", "0.88")), MARKED)
    assert chances(made, (JOHN, DAVY), 0, "john_arm", "davy_limp") == {"won": 5, "lost": 95}


def test_a_job_whose_own_odds_read_the_mark_does_not_have_it_twice() -> None:
    reads = Atom(Fact.STATE, "john_arm", Op.TRUE, None)
    made = game(risky(comes("won", "0.5", reading=reads), comes("lost", "0.5")), MARKED)
    assert chances(made, (JOHN,), 0, "john_arm") == {"won": 50, "lost": 50}
    assert chances(made, (JOHN, DAVY), 0, "john_arm", "davy_limp") == {"won": 40, "lost": 60}


def test_better_odds_go_to_the_good_outcome_from_the_others_in_proportion() -> None:
    assert chances(game(risky(), WARD)) == {"won": 60, "lost": 16, "hurt": 16, "dead": 8}


def test_the_points_of_all_three_are_added_once() -> None:
    """Ten up and ten off leave the good outcome where it was, and the level's three come on top of that."""
    made = game(risky(), level(3), MARKED, WARD)
    assert chances(made, (PLAYER, JOHN), 1, "john_arm") == {"won": 53, "lost": 20, "hurt": 18, "dead": 9}
    assert chances(made, (PLAYER,), 1) == {"won": 63, "lost": 16, "hurt": 14, "dead": 7}


def test_the_figures_are_scaled_to_a_hundred_before_anything_is_taken_off() -> None:
    made = game(risky(comes("won", "1"), comes("hurt", "1", True)), level(3))
    assert chances(made, risen=1) == {"won": 53, "hurt": 47}


COMBAT_LIFT = EffectId("i-4/r_combat_top_i4")


def real(made: Catalogue, card: str, party: tuple[PersonId, ...], given: dict[Name, Value], economy: Economy | None = None) -> dict[str, Fraction]:
    got = dict(odds(economy or begin(made, 20 * HOUR), made, facts_of(made, given), CardId(card), party).chances)
    assert not got or sum(got.values()) == 1 and all(n >= 0 for n in got.values()), (card, party, got)
    return {str(name): n * 100 for name, n in got.items()}


def test_a_level_on_the_real_cards_moves_only_what_the_sheets_mark(made: Catalogue) -> None:
    lift = made.effects[COMBAT_LIFT]
    better = replace(begin(made, 20 * HOUR), skills={SkillId("combat"): Learned(Segment(0, levels(lift)[0], 0), (COMBAT_LIFT,))})
    lower = set[str]()
    for name in FIRST_HOURS:
        card = made.cards[CardId(name)]
        worst = {str(o.id) for o in card.outcomes if o.worst}
        for who in able(card):
            was, now = (real(made, name, who, {(Fact.OPENED, "i-2"): True}, e) for e in (None, better))
            there = sum((n for o, n in was.items() if o in worst), Fraction(0))
            off = min(Fraction(1), max(there - 1, Fraction(0))) if PLAYER in who else 0
            assert there - sum((n for o, n in now.items() if o in worst), Fraction(0)) == off, (name, who)
            lower |= {name} if off else set()
    assert lower


def test_a_marked_party_of_every_real_card_still_adds_up_to_a_hundred(made: Catalogue) -> None:
    flags: dict[Name, Value] = {(Fact.STATE, flag): True for flag, who in made.marks.items() if who != "value"}
    flags |= {(Fact.OPENED, "iii-1"): True, (Fact.SEEN, "carried_up"): True}
    own = {flag: who for flag, who in made.marks.items() if who != "value"}
    assert own == {"john_arm": "john", "davy_limp": "davy", "oliver_knee": "oliver", "baldwin_thumb": "baldwin"}
    moved = set[str]()
    for card in made.cards.values():
        if card.outcomes and isinstance(card.doer, ByParty):
            party = tuple(own.values())
            whole, less = (real(made, str(card.id), party, given) for given in (dict[Name, Value]({(Fact.OPENED, "iii-1"): True}), flags))
            if whole != less:
                moved.add(str(card.id))
    assert "deep_walk" in moved


def test_a_mark_that_is_a_choice_of_who_counts_the_one_it_names(made: Catalogue) -> None:
    """format.md, `"mark_of": "value"`: nobody is counted twice, and the player carries none."""
    party, opened = (PersonId("john"), PLAYER), dict[Name, Value]({(Fact.OPENED, "iii-1"): True, (Fact.SEEN, "carried_up"): True})
    hurt: Name = (Fact.STATE, "walk_hurt")
    bare, named, own, both, mine = (real(made, "hunt_wolf", party, opened | more) for more in (
        dict[Name, Value](), {hurt: "john"}, {(Fact.STATE, "john_arm"): True}, {hurt: "john", (Fact.STATE, "john_arm"): True}, {hurt: PLAYER}))
    assert named == own == both != bare and mine == bare


def test_the_ward_makes_one_real_hunt_ten_better_and_no_other_card(made: Catalogue) -> None:
    opened: dict[Name, Value] = {(Fact.OPENED, "ii-6"): True}
    moved = {}
    for card in made.cards.values():
        if card.outcomes and isinstance(card.doer, ByParty):
            was, now = (real(made, str(card.id), (PLAYER,), given) for given in (opened, {**opened, (Fact.STATE, "ward_walk"): True}))
            if was != now:
                moved[str(card.id)] = next(iter(now.values())) - next(iter(was.values()))
    assert moved == {"hunt_rut": 10}


def test_a_thinned_sounder_takes_nothing_off_where_a_thick_one_takes_fifteen(made: Catalogue) -> None:
    """`ii-2/r_boar_thin`: the hunt's own odds read the flag that the first morning's fight keeps down, so the rate is not owed."""
    given: dict[Name, Value] = {(Fact.OPENED, "ii-1"): True, (Fact.OPENED, "ii-2"): True, (Fact.STATE, "site"): "road", (Fact.DONE, "post_road"): True}
    party = (PersonId("john"), PersonId("elizabeth"))
    thick, thin = (real(made, "hunt_boar", party, {**given, (Fact.STATE, "boar_went"): went}) for went in ("john_hurt", "scattered"))
    assert (thick["brought_down"], thin["brought_down"]) == (50, 65)
    without = replace(made, effects={k: v for k, v in made.effects.items() if k != "ii-2/r_boar_thin"})
    assert owing(without) == owing(made)


def test_whoever_was_caught_takes_five_off_any_party_they_are_in(made: Catalogue) -> None:
    """`ii-2/r_mark`."""
    opened: dict[Name, Value] = {(Fact.OPENED, "ii-1"): True, (Fact.OPENED, "ii-2"): True, (Fact.STATE, "site"): "road",
                                 (Fact.DONE, "post_road"): True, (Fact.STATE, "boar_went"): "scattered"}
    party, caught = (PersonId("john"), PersonId("elizabeth")), {**opened, (Fact.STATE, "caught"): "john"}
    assert real(made, "hunt_boar", party, opened)["brought_down"] - real(made, "hunt_boar", party, caught)["brought_down"] == 5
    assert real(made, "hunt_boar", (PersonId("elizabeth"),), caught) == real(made, "hunt_boar", (PersonId("elizabeth"),), opened)


PRACTISED: dict[Name, Value] = {(Fact.OPENED, "ii-3"): True, (Fact.DONE, "practice_davy"): True}


def test_the_lesson_betters_a_fight_that_he_is_in_and_no_other(made: Catalogue) -> None:
    before: dict[Name, Value] = {(Fact.OPENED, "ii-3"): True}
    good = [str(o.id) for o in made.cards[CardId("spear_pack")].outcomes][0]
    with_him, without_him = (PLAYER, DAVY), (PLAYER, PersonId("richard"))
    was, now = (real(made, "spear_pack", with_him, given)[good] for given in (before, PRACTISED))
    assert now - was == 10
    assert real(made, "spear_pack", without_him, before) == real(made, "spear_pack", without_him, PRACTISED)


@pytest.mark.parametrize(("holder", "was", "now"), [("davy", 95, 100), ("oliver", 98, 98)])
def test_a_fight_that_is_whoever_holds_the_house_is_his_when_he_holds_it(made: Catalogue, holder: str, was: int, now: int) -> None:
    home = (Fact.STATE, "lives_up")
    safe = [str(o.id) for o in made.cards[CardId("door_fight")].outcomes][0]
    got = (real(made, "door_fight", (), {**given, home: holder})[safe] for given in ({(Fact.OPENED, "ii-3"): True}, PRACTISED))
    assert tuple(got) == (was, now)


def test_a_party_already_out_keeps_the_chances_it_left_with(made: Catalogue) -> None:
    card = replace(made.cards[CardId("spear_pack")], when=ALWAYS, needs={})
    rate = EffectId("ii-3/r_davy_odds")
    only = replace(made, cards={card.id: card}, effects={rate: made.effects[rate]}, people={p: (Case(ALWAYS, True),) for p in made.people}, questions={})
    given: dict[Name, Value] = {(Fact.OPENED, "ii-3"): True, (Fact.STATE, "player_is"): "town"}
    loop = Played(send(holding(meals=900), card.id, (PLAYER, DAVY)), only, given)
    out = state_of(went(loop, 1).economy, card.id)
    assert out.trip and DAVY in out.trip.people
    loop.given = PRACTISED | given
    loop.put()
    assert state_of(went(loop, 1).economy, card.id).chances == out.chances
    assert real(made, "spear_pack", out.trip.people, PRACTISED) != real(made, "spear_pack", out.trip.people, given)
