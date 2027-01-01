"""The rates that give somebody more or fewer hours in their day, and those that take some of them."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.economy.hands.pace import fit
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.placing.on_crew import in_town
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.shares import NONE
from tests.economy.towns import facts_of, holding

FAMILY = ("thomasina", "richard", "john", "ivo")


def hours(made: Catalogue, who: str, states: Mapping[str, Value], seen: str = "",
          done: str = "") -> tuple[Fraction, Fraction]:
    """What an hour of theirs is good for, and the part of it that is taken before any share."""
    facts: dict[Name, Value] = {(Fact.OPENED, f"i-{n}"): True for n in range(8)}
    facts.update({(Fact.STATE, name): value for name, value in {"season": "clear", **states}.items()})
    if seen:
        facts[(Fact.SEEN, seen)] = True
    if done:
        facts[(Fact.OPENED, "ii-4")] = facts[(Fact.DONE, done)] = True
    town = Loop(holding(roots=50, meat=50, meals=50, pelts=5), made, facts_of(made, facts)).now().town
    person = PersonId(who)
    if person not in in_town(town):
        return NONE, NONE
    claims = next((w.claims for w in hands_now(town) if any(p == person for p, _ in w.people)), ())
    return fit(town, person), sum((part.of_day for part in claims), NONE)


def test_more_hours_a_day(made: Catalogue) -> None:
    town = {"edward_is": "town"}
    assert hours(made, "edward", {**town, "o_pelt": "cot"}) == (Fraction(25, 24), 0)
    assert hours(made, "edward", {**town, "o_pelt": "kept"}) == (1, 0)
    with_rota, without = (hours(made, "player", {"o_wood": "lucy"}, done=card)[0] for card in ("practice_wood", "spear"))
    assert with_rota == without * Fraction(25, 24)


def test_the_family_rest_their_first_day(made: Catalogue) -> None:
    states = {f"{who}_is": "town" for who in FAMILY}
    assert all(hours(made, who, states, "B10") == (0, 0) for who in FAMILY)
    assert all(hours(made, who, states)[0] == 1 for who in FAMILY)


def test_whoever_the_bear_hurt_gives_none_but_the_player(made: Catalogue) -> None:
    martin = {"martin_is": "hurt", "bear_hurt": "martin"}
    assert hours(made, "martin", {**martin, "bear_went": "one_hurt"}) == (0, 0)
    player = {"player_is": "hurt", "bear_hurt": "player"}
    laid, clean = (hours(made, "player", {**player, "bear_went": went}) for went in ("one_hurt", "clean"))
    assert laid == clean and laid[0] > 0


def test_the_cover_takes_an_hour_of_marys_day(made: Catalogue) -> None:
    states = {"mary_is": "town", "frost_way": "covers", "working_on": False, "deer_over": False}
    assert hours(made, "mary", states, "T4") == (1, Fraction(1, 24))
    assert hours(made, "mary", states) == (1, 0)


def test_a_rate_on_whoever_a_state_names_is_on_all_their_hours_and_what_came_back_stays(made: Catalogue) -> None:
    def pace(back: bool = False, **more: Value) -> Fraction:
        states = {"season": "clear", "lewis_is": "town", "taken_is": "lewis", "taken_way": "light", "retrain_way": "teach", **more}
        facts: dict[Name, Value] = {(Fact.OPENED, "iv-1"): True, (Fact.OPENED, "iv-2"): True, (Fact.DONE, "street_back"): True}
        facts.update({(Fact.STATE, name): value for name, value in states.items()})
        economy = replace(holding(meals=50), spent={EffectId("iv-2/r_retrain_slow"): 1} if back else {})
        return fit(Loop(economy, made, facts_of(made, facts)).now().town, PersonId("lewis"))
    usual = pace(taken_is="hugh")
    assert (pace(), pace(back=True), pace(back=True, retrained=True)) == (usual * Fraction(3, 4), usual * Fraction(7, 8), usual)
