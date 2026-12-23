"""Every rate that takes part of the player's day is charged, or is listed here with why not. So is every rate `on` `hours` that takes
`once`, whomever it names. The rest of other people's hours go by kind in economy/owners.py."""
from collections.abc import Mapping

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Effect, Measured, On, Per, PersonTarget, StateTarget
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.fresh import owed_by_hurt
from ashfall_app.economy.hands.gives import handed
from ashfall_app.economy.hands.hours import is_less
from ashfall_app.economy.measures import OWED
from ashfall_app.economy.plan import plan_of

UNCHARGED: Mapping[str, tuple[str, ...]] = {
    "left without words on purpose (476)": ("ii-4/r_run_share", "iv-7/r_lodge_share", "iv-7/r_seat_stone", "iv-7/r_bind_cairn"),
    "nothing counts what it names yet": ("iv-7/r_road_plain_share", "iv-7/r_beacon_share", "iv-7/r_lodge_plain_share", "iv-7/r_lodge_drift",
                                         "v-1/r_stones_share"),
    "nothing in the economy says when it happens yet": ("ii-7/r_room_share",),
}

NOT_OWED: Mapping[str, tuple[str, ...]] = {
    "it has a unit, and nothing brings those yet (E3's claims in economy/owners.py)": (
        "ii-2/r_book_evening", "ii-7/r_evening_late", "iii-4/r_cradle_oliver", "iii-5/r_shift_home",
        "iii-9/r_drop_stone", "iii-9/r_race_once", "iii-9/r_race_stop", "iii-9/r_rope_watch", "iv-5/r_marian_cart",
        "iv-5/r_marian_driven", "iv-7/r_dark_relight", "v-3/r_crew_lit", "v-3/r_crew_lit_all", "v-4/r_william_away",
        "v-5/r_hen_round", "v-5/r_stand_causeway", "v-5/r_stand_far", "v-5/r_stand_near", "v-5/r_stand_second",
        "v-6/r_lost_binding", "v-6/r_lost_stones"),
}


def counted(effect: Effect) -> bool:
    owed = {state for states in OWED.values() for state in states}
    return not any(isinstance(t, Measured) or isinstance(t, StateTarget) and t.state in owed for t in effect.each)


def test_what_takes_part_of_the_players_day_is_charged_or_listed(made: Catalogue) -> None:
    plan = plan_of(made)
    costs = {e.id for q in made.questions.values() for a in (*q.answers, *q.changes) for case in a.cost for e in case.value}
    charged = {e.id for e in (*plan.daily, *plan.owed_once, *plan.first_shares, *plan.owed_season,
                              *(e for by in (plan.owed_leaving, owed_by_hurt(made)) for rates in by.values() for e in rates)) if counted(e)}
    takes = {e.id for e in made.effects.values() if e.on in (On.SHARE, On.HOURS) and PersonTarget(PLAYER) in e.reaches and is_less(e)}
    assert {"iv-4/r_keeper_stone", "iii-8/r_run_share", "i-6/r_working"} <= charged
    assert takes - charged - costs == {name for names in UNCHARGED.values() for name in names}


def test_hours_that_anybody_is_to_give_once_are_owed_or_listed(made: Catalogue) -> None:
    owed = {e.id for e in plan_of(made).owed_once}
    takes = {e.id for e in made.effects.values() if e.on is On.HOURS and e.per is Per.ONCE and is_less(e)}
    assert "iv-1/r_pile_left" in owed
    assert takes - owed - handed(made) == {name for names in NOT_OWED.values() for name in names}
