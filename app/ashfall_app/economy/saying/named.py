"""The `game:` names of format.md's sums that the town works out, each by the rule that moves the thing itself."""
import math
from collections.abc import Callable, Mapping, Sized
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Atom, Fact, Name, Value
from ...design.effects import On, Per
from ...design.evaluate import first
from ...design.facts import KeptFacts
from ...design.ids import PLAYER, EffectId, StateId
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import words
from ...design.scenes.landing import stage_name
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..hands.bar import bar_of
from ..hands.people import Folk, in_town
from ..limits.inside import inside
from ..limits.pools import left_standing
from ..nights.lamps import NIGHT_FACE, OPEN, SHUT, days_of_oil, nights_of_oil, road_night
from ..plan import HOURS
from ..nights.jars import lamp_nights_left
from ..settling.counts import LAMPS_BEFORE
from ..state import CardState
from ..stores import DRY_WOOD, EATS, LAMP_OIL, MEALS, STRIPS, acts, amount_in, amounts, cap, cellar_room, mouths, tonight
from .asked import DAY, HOUR, TownAsked, amount, of
from .food_names import FOOD as FOOD_NAMES
from .lamp_names import LAMPS as LAMP_NAMES
from .road_names import ROAD as ROAD_NAMES
from .working_names import WORKING as WORKING_NAMES

def _fire_burn_night(town: TownAsked) -> Answer:
    """What the needs for dry wood that hold now come to over a day and its night."""
    at = town.at.town
    return sum((-n * (1 if e.per is Per.NIGHT else Fraction(DAY, HOURS[e.per]))
                for e in (*at.plan.even, *at.plan.nightly) if e.on is On.NEED and acts(at, e)
                for store, n in amounts(at, e) if store == DRY_WOOD), Fraction(0))


def _bank_stones(town: TownAsked) -> Answer:
    """Said before the answer that starts it, too, so it doesn't ask whether it holds."""
    nightly = town.catalogue.states[BANKED].nightly
    assert nightly is not None
    return nightly[1]


def _bed_beds(town: TownAsked) -> Answer:
    """One stage's share of the beds a begun card pays. Of two pays that both hold, the later is the one kept."""
    begun = [(card, [e for e, _ in card.pays if of(e, BEDS) and town.facts.holds(e.when)])
             for card in town.catalogue.cards.values() if card.stages and town.at.town.economy.cards.get(card.id, CardState()).stage]
    found = [amount(pays[-1]) / card.stages for card, pays in begun if pays and card.stages]
    if not found:
        raise NoNumber("no beds dug")
    return found[-1]


def _pages_gone(town: TownAsked) -> Answer:
    gone = sum(town.facts.holds(Atom(Fact.STATE, flag)) for flag in PAGES)
    if not gone:
        raise NoNumber("no page gone")
    return f"{words(Fraction(gone))} {'page' if gone == 1 else 'pages'}"


def _great_workings(town: TownAsked) -> Answer:
    rows = (s for s in town.catalogue.screens if s.kind == "ui-words" and s.id.startswith(WORK_PAID))
    found = [str(s.fields["text"]) for s in rows if town.facts.value((Fact.STATE, s.id.removeprefix(WORK_PAID))) in PRICES]
    if not found:
        raise NoNumber("no working paid for")
    return " and to ".join(found)


def _sections(town: TownAsked, supposed: Mapping[Name, Value]) -> Fraction:
    """How many more `section_due` lets be laid, one after another, on a night long enough after the Drift turned."""
    facts, more = town.facts, 0
    assert isinstance(facts, KeptFacts)   # the instant's own facts don't work a supposed rule out afresh
    laid = facts.value((Fact.STATE, "laid_here"))
    start = laid if isinstance(laid, int) else 0
    while facts.supposing({**supposed, (Fact.DAYS, "turn_drift"): EVERY_NIGHT, (Fact.STATE, "laid_here"): start + more}).holds(
            Atom(Fact.STATE, "section_due")):
        more += 1
    return Fraction(more)


def _people_ridge(town: TownAsked) -> Fraction:
    """Those in town at this moment (737). `in_town` always has the player, so where they are is asked of the roster too."""
    now = town.at.town
    away, mine = Folk(now).away, town.catalogue.people.get(PLAYER, ())
    return Fraction(sum(who not in away and (who != PLAYER or bool(first(mine, town.facts.holds))) for who in in_town(now)))


def _day_left(town: TownAsked, second: bool) -> Fraction:
    """In percent, never under nought: the whole less each claim the day bar shows now (SC42), asked and short alike, and `second`
    less what the second working would claim and doesn't yet. A job in the mix is no claim (738)."""
    bar = bar_of(town.at.town, town.at.workers, town.at.table, PLAYER)
    claimed = 100 * sum((c.gets + c.short for c in bar.claims), Fraction(0)) if bar else Fraction(0)
    claim = EffectId("iii-8/r_claim_2")
    more = amount(town.catalogue.effects[claim]) if second and not (bar and any(c.source == claim for c in bar.claims)) else 0
    return max(Fraction(0), 100 - claimed - more)


def _stones_laid(town: TownAsked) -> Fraction:
    """On the near bank's section under way, in whole stones. Its part of the days that `needs` counts since the answer comes to the
    days times the day's rate, less a section for each one done."""
    by, days = town.facts.value((Fact.STATE, "bank_by")), town.facts.value((Fact.DAYS, "o_carriers"))
    if not isinstance(by, str) or not isinstance(days, int):
        return Fraction(0)
    card, section = town.catalogue.cards[CardId(BANK)], amount(town.catalogue.effects[EffectId("iii-7/r_bank_section")])
    done = min(_state_of(town, BANK).stage, (card.stages or 1) - 1)
    carried = days * amount(town.catalogue.effects[EffectId(f"iii-7/r_bank_{by}")]) - done * section
    return Fraction(math.floor(min(section, max(Fraction(0), carried))))


def _off_work(person: str) -> Callable[[TownAsked], Answer]:
    """Dawns until a hurt no longer keeps them off any work. Its days end at a dawn."""
    def days(town: TownAsked) -> Answer:
        economy = town.at.town.economy
        ends = next((h.work_until for h in economy.hurts if h.person == person), None)
        if ends is None:
            raise NoNumber(f"{person} has no hurt")
        return Fraction(max(0, math.ceil(Fraction(ends - economy.time, DAY * HOUR))))
    return days


def _post_stage(town: TownAsked) -> Answer:
    """Days since the first stage was done at the site in use."""
    since = town.catalogue.counted_from["game:days_since_post_stage"]
    card = since.cards.get(str(town.facts.value((Fact.STATE, since.state))))
    days = town.facts.value((Fact.DAYS, stage_name(card, since.stage))) if card else None
    if not isinstance(days, int):
        raise NoNumber("no stage of a post stands")
    return Fraction(days)


def _pack(town: TownAsked) -> Answer:
    size = town.facts.value((Fact.STATE, "pack_size"))
    if not isinstance(size, str):
        raise NoNumber("no pack has come")
    return Fraction(size)


def _map_sheets(town: TownAsked) -> Answer:
    """Those of the first night, and one for each line the map's page has."""
    first_night = amount(town.catalogue.effects[EffectId("ii-6/r_one_sheet")])
    lines = next((s.fields["lines"] for s in town.catalogue.screens if s.id == "map_sheets"), None)
    if not isinstance(lines, Sized):
        raise NoNumber("no page of the map")
    return first_night + len(lines)


def _state_of(town: TownAsked, card: str) -> CardState:
    return town.at.town.economy.cards.get(CardId(card), CardState())


def _deer_left(town: TownAsked) -> Fraction:
    """One for each stage of the hunt not done."""
    return Fraction((town.catalogue.cards[CardId(HUNT)].stages or 0) - _state_of(town, HUNT).stage)


def _deer_back(town: TownAsked) -> Fraction:
    """As the next Clear's first scene puts them on the grass."""
    return _deer_left(town) * amount(town.catalogue.effects[EffectId("i-5/r_herd")])


def _pool(town: TownAsked) -> Answer:
    """What the pool holds, less what each stage of fishing took. It is full again as the smaller fishing starts afresh, and stages
    of the other from before that can't be told from later ones."""
    if _state_of(town, FISHING[1]).turns and _state_of(town, FISHING[0]).stage:
        raise NoNumber("nothing says when the fish were taken")
    taken = sum((_state_of(town, name).stage * amount(pay) for name in FISHING
                 for pay, _ in town.catalogue.cards[CardId(name)].pays if of(pay, "fish")), Fraction(0))
    return max(Fraction(0), amount(town.catalogue.effects[EffectId("ii-1/r_pool_holds")]) - taken)


def _trees(town: TownAsked) -> Answer:
    left = left_standing(town.at.town.plan, town.at.town.economy.tallies, NEAR_TREES)
    if left is None:
        raise NoNumber("nothing says how many there were")
    return Fraction(left)


def _saved(town: TownAsked) -> Answer:
    """What the scene that takes from inside a part of the food leaves of what is there."""
    if (found := inside(town.at.town, MEALS)) is None:
        raise NoNumber("nothing says what is inside")
    return Fraction(found.there - found.goes, QUANTITY_SCALE)


def _iron_would_make(town: TownAsked) -> Answer:
    """Whole iron, by what the forge's line takes for each. It needs no forge at work, as a line can ask before there is one."""
    forge = town.catalogue.cards[CardId(FORGE)].standing
    assert forge is not None
    return Fraction(min(amount_in(town.at.town.economy, store) // (n * QUANTITY_SCALE) for store, n in forge.takes))


def _roots_fit(town: TownAsked) -> Answer:
    """In meals, and no part of one."""
    return Fraction(_fits(town, ROOTS) // ROOTS_A_MEAL)


def _store_nights(state: str, value: str) -> Callable[[TownAsked], Answer]:
    """As `oil_nights` counts them, were this state so."""
    def nights(town: TownAsked) -> Answer:
        now = town.at.town
        supposed: dict[Name, Value] = {(Fact.STATE, state): value}
        if (found := nights_of_oil(replace(now, facts=now.facts.supposing(supposed)))) is None:
            raise NoNumber("no lamp burns")
        return Fraction(found)
    return nights


def _mine_lamp_oil(town: TownAsked) -> Fraction:
    """What the mine's lamps and Ralph's own take of tonight's oil. A face that doesn't burn adds nothing."""
    wants = tonight(town.at.town, LAMP_OIL)
    return sum((wants.get(EffectId(name), Fraction(0)) for name in MINE_LAMPS), Fraction(0))


def _jars_burned_nights(town: TownAsked) -> Fraction:
    """How long the causeway and the walks would have burned what went up with the row, in whole nights. The row's marks have
    counted the jars that came home by then."""
    if town.facts.value((Fact.STATE, "row_is")) != "broken":
        raise NoNumber("the row hasn't burned")
    rate = town.catalogue.effects
    lost = amount(rate[EffectId("iv-5/r_row_jars")]) - Fraction(str(town.facts.value((Fact.STATE, "jars"))))
    burns = "r_old_oil_burn" if town.facts.value((Fact.STATE, "season")) == "still" else "r_old_oil_burn_clear"
    return Fraction(math.floor(lost * amount(rate[EffectId("iv-5/r_jar")]) / amount(rate[EffectId(f"iv-5/{burns}")])))


def _lamps_before_fill_in(town: TownAsked) -> Fraction:
    lamps = town.at.town.economy.tallies.get(LAMPS_BEFORE)
    if lamps is None:
        raise NoNumber("nothing kept how many lamps stood")
    return Fraction(lamps)


def _days_lamps_out(town: TownAsked) -> Fraction:
    days = days_of_oil(town.at.town, town.at.day(LAMP_OIL).comes)
    if days is None:
        raise NoNumber("the oil store doesn't fall")
    return Fraction(days)


def _gate_watch_lit(town: TownAsked) -> Fraction:
    dark = town.facts.value((Fact.STATE, "causeway_dark"))
    return Fraction(GATE_WATCH_LAMPS - (dark if isinstance(dark, int) else 0))


def _fits(town: TownAsked, store: StoreId) -> Fraction:
    """What a gift to the cellar brings: what the store and its cellar have room for now, and no more than the cellar alone holds."""
    now = town.at.town
    return min(cellar_room(now, store), Fraction(max(0, cap(now, store) - amount_in(now.economy, store)), QUANTITY_SCALE))


ROOTS = StoreId("roots")
OLD_OIL, BURN, KEEP = "old_oil", "burn", "keep"
RESERVE_OIL = StoreId("reserve_oil")
MINE_LAMPS = "iv-5/r_oil_mine", "iv-5/r_oil_mine_shut", "iv-7/r_ralph_lamp"
GATE_WATCH_LAMPS = 41
"""On the causeway from the gate to the watch: ruled (718), a fixed number that no oil works out."""
ROOTS_A_MEAL = 2
"""As cook_pot takes them (format.md, "Rates": the cellar's roots are two to a meal)."""
NEAR_TREES = StateId("near_trees")
BANKED = StateId("short_night")
EVERY_NIGHT = 1_000
"""More days than the causeway has sections."""
HUNT, FISHING, FORGE = "hunt_deer", ("fish_all", "fish_some"), "make_iron"
BEDS, WORK_PAID = "beds", "value:work_paid="
BANK = "bank_stones"
PAGES, PRICES = ("lost_supper", "lost_mark", "lost_bowl"), ("supper", "mark", "bowl")
NAMED: Mapping[str, Callable[[TownAsked], Answer]] = {
    "bank_stones": _bank_stones, "fire_burn_night": _fire_burn_night, "bed_beds": _bed_beds, "pages_gone": _pages_gone, "great_workings": _great_workings,
    "beds_planted": lambda town: Fraction(amount_in(town.at.town.economy, StoreId(BEDS)), QUANTITY_SCALE),
    "meals_eaten_day": lambda town: mouths(town.at.town) * EATS * DAY,
    "meals_made_day": lambda town: town.at.day(MEALS).comes,
    "rest_days_edith": _off_work("edith"), "rest_days_martin": _off_work("martin"), "days_since_post_stage": _post_stage,
    "pack_size": _pack, "map_sheets": _map_sheets,
    "herd_deer": lambda town: (_deer_back if town.facts.holds(Atom(Fact.SEEN, "X1")) else _deer_left)(town), "deer_now": _deer_back, "beds_dead_pool": _pool,
    "cellar_room_roots": _roots_fit, "cellar_room_strips": lambda town: _fits(town, STRIPS),
    "store_nights": _store_nights(NIGHT_FACE, OPEN), "store_nights_one_face": _store_nights(NIGHT_FACE, SHUT),
    "store_nights_old_oil": _store_nights(OLD_OIL, BURN), "store_nights_no_old_oil": _store_nights(OLD_OIL, KEEP),
    "reserve_lamp_nights": lambda town: Fraction(amount_in(town.at.town.economy, RESERVE_OIL), QUANTITY_SCALE),
    "mine_lamp_oil": _mine_lamp_oil, "jars_burned_nights": _jars_burned_nights,
    "old_oil": lambda town: lamp_nights_left(town.at.town.economy, town.catalogue.effects),
    "road_burn_night": lambda town: road_night(town.at.town, pair_lit=True), "road_burn_as_stands": lambda town: road_night(town.at.town),
    "lamps_before_fill_in": _lamps_before_fill_in, "lamps_gate_watch": _gate_watch_lit, "days_lamps_out": _days_lamps_out,
    "section_left": lambda town: _sections(town, {}),
    "section_left_before_last": lambda town: _sections(town, {(Fact.STATE, "last_three"): False}),
    "day_left_first_pct": lambda town: _day_left(town, second=False), "day_left_pct": lambda town: _day_left(town, second=True),
    "stones_laid_section": _stones_laid, "people_ridge": _people_ridge, "near_trees_left": _trees, "fire_meals_saved": _saved, "iron_could_make": _iron_would_make,
    **FOOD_NAMES, **LAMP_NAMES, **ROAD_NAMES, **WORKING_NAMES,
}
"""One row for each `game:` name that the town works out."""
