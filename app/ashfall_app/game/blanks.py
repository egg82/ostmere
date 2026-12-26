"""What a line's blanks may ask of a save (EN73): the town's numbers, then what only the game knows, by name."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ..design.catalogue import Catalogue
from ..design.conditions import Fact
from ..design.facts import KeptFacts
from ..design.ids import PersonId, StateId
from ..design.records import Line
from ..design.saying.sums import Answer, NoNumber, Numbers
from ..design.sum_language import Ref
from ..economy.stores import STRIPS
from ..engine.core.units import QUANTITY_SCALE
from ..story.lines import called, fill
from ..story.reading import Working
from ..story.state import Season
from .calendar import Calendar, since
from .joint import facts_of
from .known import Seam
from .save import Save

SEASON, CLEAR = StateId("season"), "clear"
GAME: Mapping[str, Callable[[Save], Answer]] = {
    "days_played": lambda save: Fraction(_dawn(save.calendar)),
    "season_days_left": lambda save: _number(season_left(save)),
    "days_to_clear_end": lambda save: _number(season_left(save) if save.story.states.get(SEASON) == CLEAR else None),
    "sign_days": lambda save: _number(sign_left(save)),
    "gate_strips": lambda save: Fraction(sum(n for _, store, n in save.economy.raids.untold if store == STRIPS) // QUANTITY_SCALE),
}
"""One row for each `game:` name that is built from the calendar, the story or the raids still to be heard.
economy/saying/named.py's NAMED has the town's."""

def _named(catalogue: Catalogue, facts: KeptFacts, person: str) -> str:
    return called(catalogue.named.get(person, ()), PersonId(person), facts)


def _deep_down(catalogue: Catalogue, facts: KeptFacts) -> Answer:
    person = facts.value((Fact.STATE, "deep_down"))
    if not isinstance(person, str):
        raise NoNumber("nobody is down below")
    return _named(catalogue, facts, person)


def _post_dwellers(catalogue: Catalogue, facts: KeptFacts) -> Answer:
    found = [_named(catalogue, facts, who) for who in WALKERS if facts.value((Fact.STATE, f"{who}_is")) == "post"]
    if not found:
        raise NoNumber("no walker lives at the post")
    return f"{', '.join(found[:-1])} and {found[-1]}" if len(found) > 1 else found[0]


WALKERS = "davy", "lettice", "baldwin", "nest"
"""In the order the sheet lists them."""
WHO: Mapping[str, Callable[[Catalogue, KeptFacts], Answer]] = {"deep_down_name": _deep_down, "post_dwellers": _post_dwellers}
"""The `game:` names that are people, called as the sheets call them by the facts the line is said by."""

OWED: Mapping[str, tuple[str, ...]] = {
    "E6": tuple("""
        odds: game:odds_door""".split()),
    "E8": tuple("""
        game:days_till_short_four game:days_courses_up
        game:nights_to_sixth""".split()),
    "E9": tuple("""
        game:days_count_today_nest game:days_count_today_came game:pot_portions
        game:candle_ends game:people_ridge game:people_from_post game:pins_box game:pins_today
        game:meat_sides_before game:stones_martin_today game:wake_hour game:answer_hour game:sit_hour game:shift_hours
        game:days_to_drift game:lesser_fed game:ill_recovered_away game:stones_laid_section
        game:section_left_before_last game:section_left game:run_price_after game:run_price game:short_on_list
        game:day_pole_note game:day_left_pct game:day_left_first_pct game:clay_worth_first game:clay_worth_second
        game:days_run_west game:days_baldwin_came game:furthest_paces game:times_counted_food
        game:far_table_give game:city_walkers_gone game:risky_jobs game:scribes_whole game:beds_empty game:clerks_at_desks
        game:daily_jobs game:people_free game:scribes_free game:hoard_drawn game:pot_meals_day game:trade_clay_sacks
        game:job_days_left game:days_clear_began game:days_order_changed game:fingers_lost game:nights_out_share
        game:card_days_kate game:sheets_finished game:answer_arrives game:share_days_left
        game:days_denis_gate game:days_last_still game:boots_by_fire game:beside_name game:bowls_tonight
        game:days_light_work_left game:days_lying_in_left game:taken_name
        game:clerk_names_left game:chandlery_walkers game:lens_walkers game:party_water_burning game:watson_time
        game:frost_down game:hours_till_wake
        game:stretch_loads game:party_loads_less_food game:lamp_stones_real game:days_grace_born
        game:watch_sacks_night game:woodshed_nights game:lenses_brought game:coat_nights game:beacon_share_total
        game:lodge_share_new game:lodge_stones_total game:deaths_risen game:william_away game:days_william_next
        game:store_food_nights game:last_lamp_filled game:herd_tahr game:others_on_job game:cauk_dig game:cauk_dig_last
        game:william_walk_days game:crack_walker game:days_william_eve_left game:camp_people game:short_bowls
        game:names_written game:stayer_name game:trade_least game:trade_most game:furthest_behind game:names_short
        game:cheapest_warm game:last_lamp_reach game:far_cold_name game:near_cold_name
        game:dark_lamps_names game:lamps_going_dark game:answers_no game:answers_yes game:clerks_home_count
        game:lucy_marks game:lucy_marks_named game:roll_names game:questions_passed
        game:questions_put game:last_lamp_lit game:shed_nights game:hand_share game:days_season_turned game:stores_list
        game:spoons_silver game:far_place_name game:places_outside game:player_name game:page_first_name game:page_second_name
        game:onion_days_sooner game:short_if_sick_first game:run_price_base game:clay_worth_next
        game:hearth_points_stone
        game:hearth_points_charwood game:hearth_points_ruddle game:hearth_points_records game:hearth_points_cauk
        game:lamps_back_beds game:lamps_back_stones game:lamps_back_working game:old_oil""".split()),
    "E10": tuple("""
        game:wards_paid game:season_card_count""".split()),
    "S1": tuple("""
        game:carts_robbed game:fuel_carts_road game:carts_watch_week game:carts_town game:half_loads game:loads_on_road
        game:loads_arrived_week game:bar_last_read game:short_bar_place""".split()),
    "S3": tuple("""
        game:working_moves game:working_takes game:forge_coal_more""".split()),
}
"""The names nothing works out yet, by the item that brings each, a kind of name whole as `kind:`. It may only shrink. A line that
says one shows story/lines.py's UNKNOWN."""


def season_left(save: Save) -> int | None:
    """Days left in the season's count, None before its sign."""
    clock = save.story.season
    counting = clock.phase is Season.COUNTING and clock.ends_dawn is not None
    return max(0, clock.ends_dawn - save.calendar.days) if counting and clock.ends_dawn is not None else None


def sign_left(save: Save) -> int | None:
    """Days left on a season's sign, held at 1 while the turn waits for a scene. None before a sign."""
    ends = save.story.season.ends_dawn
    return None if ends is None else max(1, ends - save.calendar.days)


def _number(n: int | None) -> Fraction:
    if n is None:
        raise NoNumber("nothing counts it")
    return Fraction(n)


def _dawn(calendar: Calendar) -> int:
    return since(calendar).dawn


def owed(ref: Ref) -> str | None:
    """The item that brings it, None for a name that is worked out."""
    return next((item for item, names in OWED.items() if f"{ref.kind}:" in names or ref.text in names), None)


def numbers(save: Save, catalogue: Catalogue, seam: Seam) -> Numbers:
    known = seam.known(save.economy, catalogue)

    def read(facts: KeptFacts) -> Callable[[Ref], Answer]:
        asked = known.numbers(facts)

        def ask(ref: Ref) -> Answer:
            if (item := owed(ref)) is not None:
                raise NoNumber(f"{ref.text} is owed by {item}")
            if ref.kind == "game" and (who := WHO.get(ref.parts[0])) is not None:
                return who(catalogue, facts)
            return GAME[ref.parts[0]](save) if ref.kind == "game" and ref.parts[0] in GAME else asked(ref)
        return ask
    return read


def spoken(save: Save, catalogue: Catalogue, line: Line, seam: Seam) -> str:
    """A line that no step of the story says, such as a card's or the page's own, as it reads in this save."""
    now = since(save.calendar)
    return fill(Working(save.story, catalogue, facts_of(save, catalogue, seam), now, numbers(save, catalogue, seam)), line)
