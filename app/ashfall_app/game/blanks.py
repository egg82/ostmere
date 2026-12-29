"""What a line's blanks may ask of a save (EN73): the town's numbers, then what only the game knows, by name."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction

from ..design.catalogue import Catalogue
from ..design.conditions import Fact
from ..design.facts import KeptFacts
from ..design.ids import PersonId, StateId
from ..design.records import Line
from ..design.saying.sums import Answer, NoNumber, Numbers
from ..design.saying.words import listed
from ..design.sum_language import Ref
from ..economy.stores import STRIPS
from ..engine.core.units import QUANTITY_SCALE
from ..story.lines import called, fill
from ..story.reading import Working
from ..story.seasons import counts
from ..story.state import Season
from .calendar import Calendar, since
from .joint import facts_of
from .known import Seam
from .save import Save

SEASON, CLEAR = StateId("season"), "clear"
GAME: Mapping[str, Callable[[Save], Answer]] = {
    "days_played": lambda save: Fraction(_dawn(save.calendar)),
    "gate_strips": lambda save: Fraction(sum(n for _, store, n in save.economy.raids.untold if store == STRIPS) // QUANTITY_SCALE),
}
"""One row for each `game:` name that is built from the calendar, the story or the raids still to be heard.
economy/saying/named.py's NAMED has the town's."""
SEASONS: Mapping[str, Callable[[Save], int | None]] = {
    "season_days_left": lambda save: season_left(save),
    "days_to_clear_end": lambda save: season_left(save) if save.story.states.get(SEASON) == CLEAR else None,
    "sign_days": lambda save: sign_left(save),
}
"""The names that are the season's count. A scene that is a sign says the days it begins, before the clock has them."""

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
    return listed(found)


def _crack_walker(catalogue: Catalogue, facts: KeptFacts) -> Answer:
    for card in reversed(CRACKS):
        went = facts.value((Fact.SENT, card))
        if facts.value((Fact.DONE, card)) and isinstance(went, frozenset) and went:
            return _named(catalogue, facts, next(iter(went)))
    raise NoNumber("nobody has been down the crack")


WALKERS = "davy", "lettice", "baldwin", "nest"
"""In the order the sheet lists them."""
CRACKS = "crack_1", "crack_2", "crack_3"
"""The trips down, in the order they are made."""
WHO: Mapping[str, Callable[[Catalogue, KeptFacts], Answer]] = {
    "deep_down_name": _deep_down, "post_dwellers": _post_dwellers, "crack_walker": _crack_walker}
"""The `game:` names that are people, called as the sheets call them by the facts the line is said by."""

OWED: Mapping[str, tuple[str, ...]] = {
    "E6": ("game:odds_door",),
    "E8": tuple("""
        game:days_courses_up""".split()),
    "E9": tuple("""
        game:city_walkers_gone game:risky_jobs game:scribes_whole game:beds_empty game:clerks_at_desks
        game:daily_jobs game:people_free game:scribes_free
        game:job_days_left game:days_clear_began game:days_order_changed game:fingers_lost game:nights_out_share
        game:card_days_kate game:sheets_finished game:answer_arrives game:share_days_left
        game:days_denis_gate game:days_last_still game:boots_by_fire game:beside_name game:bowls_tonight
        game:days_light_work_left game:days_lying_in_left game:taken_name
        game:clerk_names_left game:party_water_burning game:watson_time
        game:frost_down game:hours_till_wake
        game:stretch_loads game:party_loads_less_food game:days_grace_born
        game:watch_sacks_night game:woodshed_nights game:coat_nights
        game:deaths_risen game:william_away game:days_william_next
        game:store_food_nights game:herd_tahr game:others_on_job game:cauk_dig game:cauk_dig_last
        game:william_walk_days game:days_william_eve_left game:camp_people game:short_bowls
        game:names_written game:stayer_name game:trade_least game:trade_most game:furthest_behind game:names_short
        game:cheapest_warm game:far_cold_name game:near_cold_name
        game:answers_no game:answers_yes game:clerks_home_count
        game:lucy_marks game:lucy_marks_named game:roll_names game:questions_passed
        game:questions_put game:shed_nights game:days_season_turned game:stores_list
        game:spoons_silver game:far_place_name game:places_outside game:player_name game:page_first_name game:page_second_name
        game:hearth_points_stone
        game:hearth_points_charwood game:hearth_points_ruddle game:hearth_points_records game:hearth_points_cauk""".split()),
    "E10": tuple("""
        game:season_card_count""".split()),
    "S1": tuple("""
        game:carts_watch_week game:carts_town game:half_loads game:loads_on_road
        game:loads_arrived_week game:bar_last_read game:short_bar_place""".split()),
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


def _signed(save: Save, catalogue: Catalogue, facts: KeptFacts) -> Save:
    """With the clock running where the only sign is one that has been seen this very moment."""
    if save.story.season.ends_dawn is not None:
        return save
    new = [c.days for beat, found in counts(catalogue) if beat.stretch in save.story.opened and beat.id not in save.story.seen
           for c in found if c.sign not in save.story.seen and facts.value((Fact.DAYS, c.sign)) == 0]
    return replace(save, story=replace(save.story, season=replace(
        save.story.season, ends_dawn=save.calendar.days + min(new), phase=Season.COUNTING))) if new else save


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
            if ref.kind == "game" and (left := SEASONS.get(ref.parts[0])) is not None:
                return _number(left(_signed(save, catalogue, facts)))
            return GAME[ref.parts[0]](save) if ref.kind == "game" and ref.parts[0] in GAME else asked(ref)
        return ask
    return read


def spoken(save: Save, catalogue: Catalogue, line: Line, seam: Seam) -> str:
    """A line that no step of the story says, such as a card's or the page's own, as it reads in this save."""
    now = since(save.calendar)
    return fill(Working(save.story, catalogue, facts_of(save, catalogue, seam), now, numbers(save, catalogue, seam)), line)
