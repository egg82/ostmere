"""Week six's chapters as the routes play them (daythree/play/chapter.Later), played on from week five's end by the same
players (tests/weekfive/policy.py `later`): which content step is which story id, read off a save, and what each
chapter's Week names for the policies. Ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import AnswerId, CardId, OfferId
from tests.daythree.play import content as c3
from tests.daythree.play.chapter import Landings, Later
from tests.weekfive.policy import CastCard, RouteShare, TwoAnswer, Week, chip_cure, later
from tests.weektwo import weekfive as w5

THIRTY_SIX = Landings(
    {"X1": ("t_x1",), "SL42": ("t_fiddle_wrapped",), "X2": ("t_x2",), "X3": ("t_x3",), "B26": ("t_b26",)},
    {"A45": ("wake_lift",)}, {}, {})
LIFT, WAKE_LIFT = CardId("lift"), CardId("wake_lift")
FROST = chip_cure("frosted", "n3_cover_beds")
"""The rule a route that takes rules writes on the frost's chip once seen, where it has none from week three (its order
card is not offered again, D-237)."""


def week_thirty_six(route: str) -> Week:
    """Day thirty-six's ids for `route`: Y15's visit to B26's, from the Clear's second turn."""
    return Week(
        start="Y15", stop="B26", landed=THIRTY_SIX.of, news=("X1", "SL42", "X2", "X3", "A45", "B26"),
        chips=(FROST,),
        order_cards=c3.order_cards(c3.opening3(), ("charwood",)),
        steps=(WAKE_LIFT,), queued=(WAKE_LIFT,))


def day_thirty_six(route: str) -> Later:
    """Y15's visit to B26's, week six's first: day thirty-three's moves carried on, the frost's rule written once its chip
    is seen, the cage rigged by its order card, and A45 queued When ready once shown, or tapped when ready."""
    return later(w5.day_thirty_three(route), week_thirty_six(route), route)


THIRTY_SEVEN = Landings(
    {"X4": ("t_x4",), "X6": ("t_x6",), "SL43": ("t_deer_back",), "X5": ("t_x5",), "X7": ("t_x7",), "B27": ("t_b27",)},
    {}, {}, {})
WALK_SEAMS, DIG_ORE, HANG_TORCH, JUMP_COLONY = CardId("walk_seams"), CardId("dig_ore"), CardId("hang_torch"), CardId("jump_colony")
LIFT_BELL, PIT_COVER = CardId("lift_bell"), CardId("pit_cover")
WALK_SHARE = {"typical": 3000, "sharp": 4000}
DIG_SHARE = {"typical": 1000, "sharp": 1000}
TORCH_SHARE = {"typical": 1000, "sharp": 1500}
JUMP_SHARE = {"typical": 500, "sharp": 500}
"""The hands' shares of the walks below, the digging, the torch and the working on the colony from the visit each is
shown (a route not named follows typical). The walks carry B27's count on the hands alone, since no route puts a lane on
their twin: week-six-numbers.md's arithmetic counted one lane at a quarter on it."""
POST = chip_cure("rimed_post", "n2_bank_post")
"""The rule a route that takes rules writes on the post's chip, which has no order card (D-238)."""
JOBS = ("j_lift_bell", "j_pit_cover")
JOB_NO = {"sharp": "j_pit_cover"}
"""Lucy's jobs from B26, each answered yes when it shows, but for the one the route here declines: both answers measured.
A yes shows the job without queuing it (D-176), so a route taps it once it is ready."""


def jobs(route: str) -> tuple[tuple[OfferId, AnswerId], ...]:
    no = JOB_NO.get(route)
    return tuple((OfferId(j), AnswerId(f"{j}_{'no' if j == no else 'yes'}")) for j in JOBS)


def week_thirty_seven(route: str) -> Week:
    """Day thirty-seven's ids for `route`: B26's visit to B27's."""
    return Week(
        start="B26", stop="B27", landed=THIRTY_SEVEN.of, news=("X4", "X6", "SL43", "X5", "X7", "B27"),
        chips=(POST,),
        shares=(RouteShare(WALK_SEAMS, WALK_SHARE), RouteShare(DIG_ORE, DIG_SHARE), RouteShare(HANG_TORCH, TORCH_SHARE),
                RouteShare(JUMP_COLONY, JUMP_SHARE)),
        asks=jobs(route),
        steps=(LIFT_BELL, PIT_COVER))


def day_thirty_seven(route: str) -> Later:
    """B26's visit to B27's, week six's second: day thirty-six's moves carried on, the post's rule written once its chip
    is seen, the walks below, the digging, the torch and the working on the colony in the hands' mix once shown, and
    Lucy's jobs answered when they show and tapped once ready."""
    return later(day_thirty_six(route), week_thirty_seven(route), route)


THIRTY_EIGHT = Landings(
    {"X8": ("t_x8",), "X9": ("t_x9",), "SL44": ("t_bedesman_down",), "X10": ("t_x10",), "B28": ("t_b28",)},
    {"A47": ("into_gallery",)}, {}, {"O-steam": OfferId("o_steam")})
FORGE_PIPE, INTO_GALLERY, TRENCH = CardId("forge_pipe"), CardId("into_gallery"), CardId("trench")
STEAM = {"typical": AnswerId("o_steam_food"), "sharp": AnswerId("o_steam_build")}
"""Where the pair from the north work first, as each route answers (a route not named follows typical): both answers
measured. The whenever player's kind rule, set in week three, answers it."""
TRENCH_NO = frozenset({"typical"})
"""Lucy's third job, answered no by the routes here and yes by the rest: both answers measured on the push routes."""


def trench(route: str) -> tuple[OfferId, AnswerId]:
    return OfferId("j_trench"), AnswerId(f"j_trench_{'no' if route in TRENCH_NO else 'yes'}")


def week_thirty_eight(route: str) -> Week:
    """Day thirty-eight's ids for `route`: B27's visit to B28's."""
    return Week(
        start="B27", stop="B28", landed=THIRTY_EIGHT.of, news=("X8", "X9", "SL44", "O-steam", "X10", "A47", "B28"),
        order_cards=c3.order_cards(c3.opening3(), ("ore",)),
        arrivals=((OfferId("o_steam"), STEAM.get(route, STEAM["typical"])),),
        asks=(trench(route),),
        steps=(TRENCH, INTO_GALLERY), queued=(INTO_GALLERY,))


def day_thirty_eight(route: str) -> Later:
    """B27's visit to B28's, week six's third: day thirty-seven's moves carried on, the pipe by its order card, O-steam by
    the route's answer (or the kind's rule), Lucy's third job answered when it shows and tapped once ready, and A47 queued
    When ready once shown, or tapped when ready."""
    return later(day_thirty_seven(route), week_thirty_eight(route), route)


THIRTY_NINE = Landings(
    {"SL45": ("t_burners_trade",), "X11": ("t_x11",), "X12": ("t_x12",), "SL46": ("t_starlight",), "X13": ("t_x13",),
     "B29": ("t_b29",), "X14": ("t_x14",), "X15": ("t_x15",)},
    {"A48": ("bind_forge",)}, {}, {"O-first-iron": OfferId("o_first_iron")})
BIND_FORGE, CARRY_WATER = CardId("bind_forge"), CardId("carry_water")
IRON_PINS, IRON_GATE, WALK_STEAM = CardId("iron_pins"), CardId("iron_gate"), CardId("walk_steam")
STEAM_SHARE = {"typical": 1000, "sharp": 1500}
"""The hands' share of the far steam's walk from the visit it is shown (B28's, or its find's), the rest of the mix scaled
to leave it, so the walks from the post are split between places (a route not named follows typical)."""
MENDING = chip_cure("laid_up", "n3_dress_wound")
"""The rule a route that takes rules writes on the laid-up chip, which has no order card: typical runs the cure, and a
lazy route leaves it (week-six plan item 11)."""
FIRST_IRON = TwoAnswer(OfferId("o_first_iron"), {"typical": AnswerId("o_first_iron_pins"),
                                                 "sharp": AnswerId("o_first_iron_gate")})
"""The forge's first iron, typical's the pins and sharp's the gate: both answers measured."""
DIGGER = CastCard("smith", "{lane}_dig_ore", {"typical": 2500}, {"typical": "n3"})
"""A lane on the digging at a quarter of its time from B28's visit, so B29's cast reads a count (D-248): with no lane
digging every count is 0 and the role falls to the earliest declared lane. A cast reads only a named person who keeps
their own split and holds no role; by B29 that is n1, n3 and the joining n26, so the routes put n3 on it."""
WATER_NO = frozenset({"sharp"})
"""Lucy's last job, answered no by the routes here and yes by the rest: both answers measured on the push routes."""


def water(route: str) -> tuple[OfferId, AnswerId]:
    return OfferId("j_tracker_water"), AnswerId(f"j_tracker_water_{'no' if route in WATER_NO else 'yes'}")


def week_thirty_nine(route: str) -> Week:
    """Day thirty-nine's ids for `route`: B28's visit to X15's, night 42 on the calendar."""
    return Week(
        start="B28", stop="X15", landed=THIRTY_NINE.of,
        news=("SL45", "X11", "X12", "SL46", "X13", "A48", "B29", "O-first-iron", "X14", "X15"),
        chips=(MENDING,), casts=(DIGGER,), two_answers=(FIRST_IRON,), asks=(water(route),),
        shares=(RouteShare(WALK_STEAM, STEAM_SHARE),),
        steps=(CARRY_WATER, BIND_FORGE, IRON_PINS, IRON_GATE), queued=(BIND_FORGE,))


def day_thirty_nine(route: str) -> Later:
    """B28's visit to X15's, week six's last: day thirty-eight's moves carried on, the mending's rule written once its
    chip is seen, Lucy's last job and the forge's first iron answered when they show and tapped once ready, the far
    steam's walk in the hands' mix once shown, and A48 queued When ready once shown, or tapped when ready."""
    return later(day_thirty_eight(route), week_thirty_nine(route), route)
