"""EN73's names that only the game knows: each is the number its own rule has for this save."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue, Sum
from ashfall_app.design.conditions import ALWAYS, Case, Condition
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PersonId, SumId
from ashfall_app.design.records import Blank
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.blanks import spoken
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.lines import UNKNOWN
from ashfall_app.story.state import Season
from tests.economy.small import rate
from tests.game.joined import book, start
from tests.story import small as story
from tests.story.small import flag


def says(name: str, made: Catalogue, save: Save | None = None) -> str:
    made = replace(made, sums={SumId("it"): Sum(SumId("it"), Ref("game", (name,), f"game:{name}"))})
    line = replace(story.line("l", "talk"), text="It is {n}.", blanks={"n": Blank((Case(ALWAYS, SumId("it")),), "")})
    return spoken(save or start(made), made, line, Seam())


def staged(save: Save, card: str, stage: int) -> Save:
    cards = {**save.economy.cards, CardId(card): CardState(stage=stage)}
    return replace(save, economy=replace(save.economy, cards=cards))


def test_the_fires_burn_in_a_night_what_the_ones_alight_now_need() -> None:
    made = book()
    more = (rate("hearth", On.NEED, "dry_wood", 2), rate("cold", On.NEED, "dry_wood", 9, when=flag("never")),
            rate("lamp", On.NEED, "dry_wood", 5, Per.NIGHT), rate("pot", On.NEED, "fat", 7))
    fired = replace(made, effects={**made.effects, **{e.id: e for e in more}})
    assert [says("fire_burn_night", made), says("fire_burn_night", fired)] == ["It is twenty-four.", "It is seventy-seven."]


def test_the_beds_dug_in_a_stage_are_its_share_of_the_pay_that_holds() -> None:
    def digging(first: Condition, second: Condition) -> str:
        pays = tuple((rate(name, On.YIELD, "beds", n, Per.ONCE, Do.SET, when), None) for name, n, when in
                     (("stone", 4, first), ("stream", 6, second)))
        made = book(replace(story.card("dig", stages=2), pays=pays))
        return says("bed_beds", made, staged(start(made), "dig", 1))
    assert [digging(ALWAYS, flag("never")), digging(flag("never"), ALWAYS), digging(ALWAYS, ALWAYS)] == [
        "It is two.", "It is three.", "It is three."]
    assert says("bed_beds", book()) == f"It is {UNKNOWN}."


def test_the_beds_planted_are_the_ones_the_store_counts() -> None:
    made = book()
    assert says("beds_planted", made, start(made, beds=8)) == "It is eight."


def test_a_roof_is_not_steep_until_its_stage_is_built() -> None:
    made = book(story.card("steep_roofs", stages=4))
    assert [says("steep_roofs_missing", made, staged(start(made), "steep_roofs", n)) for n in (0, 3)] == ["It is four.", "It is one."]


def test_the_people_at_the_gate_are_the_family_not_yet_in_town() -> None:
    family = ("thomasina", "richard", "john", "ivo", "behind")

    def waiting(inside: int) -> str:
        made = book()
        people = {PersonId(who): (Case[bool](ALWAYS, n < inside),) for n, who in enumerate(family)}
        return says("gate_people", replace(made, people={**made.people, **people}))
    assert [waiting(0), waiting(2)] == ["It is five.", "It is three."]


def test_the_seasons_days_left_are_its_clocks_and_none_before_a_sign() -> None:
    made = book()
    new = start(made)
    save = replace(new, calendar=replace(new.calendar, days=5))

    def counting(phase: Season, ends: int | None) -> Save:
        return replace(save, story=replace(save.story, season=replace(save.story.season, phase=phase, ends_dawn=ends)))
    assert says("season_days_left", made, counting(Season.COUNTING, save.calendar.days + 3)) == "It is three."
    assert says("season_days_left", made, counting(save.story.season.phase, None)) == f"It is {UNKNOWN}."
