"""What a line's blanks may ask of a save (EN73): the town's numbers, then what only the game knows, by name."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ..design.catalogue import Catalogue
from ..design.facts import KeptFacts
from ..design.ids import StateId
from ..design.records import Line
from ..design.saying.sums import Answer, NoNumber, Numbers
from ..design.sum_language import Ref
from ..story.lines import fill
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
}
"""One row for each `game:` name that is built from the calendar or the story. economy/saying/numbers.py's NAMED has the town's."""

OWED: Mapping[str, tuple[str, ...]] = {
    "E6": tuple("""
        odds: game:odds_door""".split()),
    "E8": tuple("""
        game:card_ready game:full_store game:full_store_hands game:meals_run_out game:days_till_short_four game:days_courses_up
        game:nights_to_sixth""".split()),
    "E9": tuple("""
        game:near_trees_left game:short_of game:wood_out_list 
        game:laid_up_days game:herd_deer game:cellar_room
        game:beds_dead_pool game:days_since_post_stage
        game:rest_days_edith game:rest_days_martin game:pack_size game:fire_meals_saved game:map_sheets
        game:rope_people people:sleeping_loft game:days_digging_ore game:iron_could_make game:shift_digging game:axe_users
        game:panes_whole game:fathoms_pin_to_bottom game:fathoms_coil game:fathoms_top_to_pin game:made_today_player
        game:made_thing game:stair_steps game:days_count_today_nest game:days_count_today_came game:pot_portions
        game:deep_down_name game:candle_ends game:people_ridge game:people_from_post game:pins_box game:pins_today
        game:meat_sides_before game:stones_martin_today game:wake_hour game:answer_hour game:sit_hour game:shift_hours
        game:deer_now game:post_dwellers game:days_to_drift game:lesser_fed game:ill_recovered_away game:stones_laid_section
        game:section_left_before_last game:section_left game:run_price_after game:run_price game:short_on_list
        game:day_pole_note game:day_left_pct game:day_left_first_pct game:clay_worth_first game:clay_worth_second
        game:days_run_west game:days_baldwin_came game:furthest_paces game:near_runs game:times_counted_food
        game:far_table_give game:city_walkers_gone game:risky_jobs game:scribes_whole game:beds_empty game:clerks_at_desks
        game:daily_jobs game:people_free game:scribes_free game:hoard_drawn game:pot_meals_day game:trade_clay_sacks
        game:job_days_left game:days_clear_began game:days_order_changed game:fingers_lost game:nights_out_share
        game:card_days_share game:card_days_kate game:sheets_finished game:answer_arrives game:share_days_left
        game:days_denis_gate game:days_last_still game:lamps_town game:boots_by_fire game:beside_name game:bowls_tonight
        game:days_light_work_left game:days_lying_in_left game:jars_burned_nights game:store_nights game:taken_name
        game:clerk_names_left game:chandlery_walkers game:lens_walkers game:party_water_burning game:watson_time
        game:frost_down game:reserve_lamp_nights game:road_burn_night game:days_lamps_out game:hours_till_wake
        game:stretch_loads game:party_loads_less_food game:lamp_stones_real game:road_burn_as_stands game:days_grace_born
        game:watch_sacks_night game:woodshed_nights game:lenses_brought game:coat_nights game:beacon_share_total
        game:lodge_share_new game:lodge_stones_total game:deaths_risen game:william_away game:days_william_next
        game:store_food_nights game:last_lamp_filled game:herd_tahr game:others_on_job game:cauk_dig game:cauk_dig_last
        game:william_walk_days game:crack_walker game:days_william_eve_left game:camp_people game:short_bowls
        game:names_written game:stayer_name game:trade_least game:trade_most game:furthest_behind game:names_short
        game:cheapest_warm game:lamps_gate_watch game:last_lamp_reach game:far_cold_name game:near_cold_name
        game:dark_lamps_names game:lamps_going_dark game:answers_no game:answers_yes game:clerks_home_count
        game:lucy_marks game:lucy_marks_named game:roll_names game:questions_passed
        game:questions_put game:last_lamp_lit game:shed_nights game:hand_share game:days_season_turned game:stores_list
        game:spoons_silver game:far_place_name game:places_outside game:player_name game:page_first_name game:page_second_name
        game:onion_days_sooner game:short_if_sick_first game:run_price_base game:clay_worth_next game:lamps_before_fill_in
        game:store_nights_one_face game:store_nights_old_oil game:store_nights_no_old_oil game:hearth_points_stone
        game:hearth_points_charwood game:hearth_points_ruddle game:hearth_points_records game:hearth_points_cauk
        game:lamps_back_beds game:lamps_back_stones game:lamps_back_working game:retie_hours game:mine_lamp_oil game:old_oil""".split()),
    "E10": tuple("""
        game:wards_paid game:sign_days game:season_card_count""".split()),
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
            return GAME[ref.parts[0]](save) if ref.kind == "game" and ref.parts[0] in GAME else asked(ref)
        return ask
    return read


def spoken(save: Save, catalogue: Catalogue, line: Line, seam: Seam) -> str:
    """A line that no step of the story says, such as a card's or the page's own, as it reads in this save."""
    now = since(save.calendar)
    return fill(Working(save.story, catalogue, facts_of(save, catalogue, seam), now, numbers(save, catalogue, seam)), line)
