"""Every rate that takes part of the player's day is charged, or is listed here with why not. Other people's hours go by kind in economy/owners.py."""
from collections.abc import Mapping

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Effect, Measured, On, PersonTarget, StateTarget
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.hours import is_less
from ashfall_app.economy.measures import OWED
from ashfall_app.economy.plan import plan_of

UNCHARGED: Mapping[str, tuple[str, ...]] = {
    "left without words on purpose (476)": ("ii-4/r_run_share", "iv-7/r_lodge_share", "iv-7/r_seat_stone", "iv-7/r_bind_cairn"),
    "a plain rate by the day in a later sha (484)": ("iv-7/r_carry_share",),
    "nothing counts what it names yet": ("iv-7/r_road_plain_share", "iv-7/r_beacon_share", "iv-7/r_lodge_plain_share", "iv-7/r_lodge_drift",
                                         "v-1/r_stones_share"),
    "nothing in the economy says when it happens yet": ("ii-7/r_room_share", "iv-6/r_fresh_turn", "v-3/r_stay_go"),
    "found by this check, with no ruling yet": ("after-the-ending/r_age_2", "after-the-ending/r_age_3", "ii-6/r_wake_again", "iii-7/r_toby_rope",
                                                "v-2/r_job_cans", "v-5/r_sorrel_hands", "v-5/r_light_day"),
}


def counted(effect: Effect) -> bool:
    owed = {state for states in OWED.values() for state in states}
    return not any(isinstance(t, Measured) or isinstance(t, StateTarget) and t.state in owed for t in effect.each)


def test_what_takes_part_of_the_players_day_is_charged_or_listed(made: Catalogue) -> None:
    plan = plan_of(made)
    costs = {e.id for q in made.questions.values() for a in (*q.answers, *q.changes) for case in a.cost for e in case.value}
    charged = {e.id for e in (*plan.daily, *plan.owed_once, *plan.first_shares, *plan.owed_season,
                              *(e for rates in plan.owed_leaving.values() for e in rates)) if counted(e)}
    takes = {e.id for e in made.effects.values() if e.on in (On.SHARE, On.HOURS) and PersonTarget(PLAYER) in e.reaches and is_less(e)}
    assert {"iv-4/r_keeper_stone", "iii-8/r_run_share", "i-6/r_working"} <= charged
    assert takes - charged - costs == {name for names in UNCHARGED.values() for name in names}
