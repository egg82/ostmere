"""EN73's names that only the game knows: each is the number its own rule has for this save."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue, Sum
from ashfall_app.design.conditions import ALWAYS, Case, Condition
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PlaceId, SumId
from ashfall_app.design.records import Blank, Screen
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.blanks import spoken
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.lines import UNKNOWN
from ashfall_app.story.state import Season
from tests.economy.small import rate
from tests.game.joined import book, start
from tests.story import small as story
from tests.story.small import flag
from tests.story.conftest import made

__all__ = ["made"]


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


def test_the_seasons_days_left_are_its_clocks_and_none_before_a_sign() -> None:
    made = book()
    new = start(made)
    save = replace(new, calendar=replace(new.calendar, days=5))

    def counting(phase: Season, ends: int | None) -> Save:
        return replace(save, story=replace(save.story, season=replace(save.story.season, phase=phase, ends_dawn=ends)))
    assert says("season_days_left", made, counting(Season.COUNTING, save.calendar.days + 3)) == "It is three."
    assert says("season_days_left", made, counting(save.story.season.phase, None)) == f"It is {UNKNOWN}."


def test_the_strips_the_wolves_took_are_those_of_every_raid_still_to_be_heard() -> None:
    made = book()
    save = start(made)
    untold = tuple((PlaceId("town"), StoreId(store), units(n)) for store, n in (("smoked_strips", 6), ("pelts", 1), ("smoked_strips", 2)))
    robbed = replace(save, economy=replace(save.economy, raids=replace(save.economy.raids, untold=untold)))
    assert says("gate_strips", made, robbed) == "It is eight."


def test_en156_the_pages_gone_are_counted_and_each_working_a_page_paid_for_is_joined_in_row_order() -> None:
    rows = tuple(Screen("ui-words", f"value:work_paid={offer}", ALWAYS, {"text": text})
                 for offer, text in (("o_page", "dig"), ("o_far", "carry"), ("o_cold_page", "light")))
    made = replace(book(), screens=rows)
    one = story.with_states(start(made), o_page="mark", o_far="left", lost_mark=True)
    three = story.with_states(one, o_far="bowl", o_cold_page="supper", lost_bowl=True, lost_supper=True)
    assert [says("pages_gone", made, save) for save in (one, three)] == ["It is one page.", "It is three pages."]
    assert [says("great_workings", made, save) for save in (one, three)] == ["It is dig.", "It is dig and to carry and to light."]


def test_en156_with_no_page_gone_and_none_paid_for_there_is_no_number_and_no_words() -> None:
    made = book()
    assert [says(name, made) for name in ("pages_gone", "great_workings")] == [f"It is {UNKNOWN}."] * 2


def test_en73_the_signs_days_are_the_counts_and_one_while_it_is_held() -> None:
    made = book()
    new = start(made)
    save = replace(new, calendar=replace(new.calendar, days=5))

    def signed(phase: Season, ends: int | None) -> str:
        clock = replace(save.story.season, phase=phase, ends_dawn=ends)
        return says("sign_days", made, replace(save, story=replace(save.story, season=clock)))
    assert signed(Season.COUNTING, save.calendar.days + 3) == "It is three."
    assert signed(Season.HELD, save.calendar.days - 2) == "It is one."
    assert signed(Season.HELD, None) == f"It is {UNKNOWN}."


def test_en73_every_line_of_the_sheets_says_the_signs_days(made: Catalogue) -> None:
    sums = {s.id for s in made.sums.values() if isinstance(s.body, Ref) and s.body.text == "game:sign_days"}
    lines = [x for each in made.lines.values() for x in each if any(c.value in sums for b in x.blanks.values() for c in b.sum)]
    save = start(made)
    clock = replace(save.story.season, phase=Season.COUNTING, ends_dawn=save.calendar.days + 3)
    signed_on = replace(save, story=replace(save.story, season=clock))
    said = {x.id: spoken(signed_on, made, x, Seam()) for x in lines}
    assert len(said) == 3 and {x.stretch for x in lines} == {"i-3"}, "one for each season"
    assert all(UNKNOWN not in text and ("three" in text.lower() or "3" in text) for text in said.values())
