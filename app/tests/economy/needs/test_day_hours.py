"""The rates that give somebody more or fewer hours in their day, and those that take some of them."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PLAYER, EffectId, PersonId, StateId
from ashfall_app.economy.hands.pace import fit
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.placing.on_crew import in_town
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.needs.town import LEFT
from ashfall_app.economy.shares import NONE
from ashfall_app.economy.state import CardShare, Day, Economy, Mix, MixRule, NeedIs, QueuedRun
from ashfall_app.engine.core.ids import CardId, MixId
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


def test_on_the_road_the_players_work_at_home_stops_and_rest_and_all_they_saved_stay(made: Catalogue) -> None:
    roots, rest, both = CardId("dig_roots"), CardId("rest_town"), MixId("m_both")
    mixes = (Mix(both, "", (CardShare(roots, 6000), CardShare(rest, 4000))), Mix(MixId("m_roots"), "", (CardShare(roots, 10000),)))
    was = Day(both, (MixRule(NeedIs(StateId("tired")), MixId("m_roots")),))
    held = holding(roots=5, meals=50)
    held = replace(held, mixes=mixes, tallies={LEFT + "tired": 0}, days={PLAYER: was}, orders=replace(held.orders, queue=(QueuedRun(roots, times=3),)))

    def gone_on(held: Economy, where: str) -> tuple[Economy, set[CardId]]:
        facts: dict[Name, Value] = {(Fact.OPENED, f"{act}-{n}"): True for act in ("i", "iv") for n in range(1, 3)}
        facts.update({(Fact.STATE, "season"): "clear", (Fact.STATE, "player_is"): where, (Fact.STATE, "tired"): True, (Fact.STATE, "cart_news"): True})
        now = Loop(held, made, facts_of(made, facts)).now()
        return now.town.economy, {card for card, part in now.table.each.get(PLAYER, {}).items() if part}
    there, on = gone_on(held, "road")
    assert on == {rest} and (there.mixes, there.days[PLAYER].rules, there.days[PLAYER].active, there.orders) == (mixes, was.rules, both, held.orders)
    assert gone_on(there, "town")[1] == {roots}
