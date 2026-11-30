"""Week seven's chapters as the routes play them (daythree/play/chapter.Later), played on from week six's end by the same
players (tests/weekfive/policy.py `later`): which content step is which story id, read off a save, and what each
chapter's Week names for the policies. Ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import AnswerId, CardId, OfferId
from tests.daythree.play import content as c3
from tests.daythree.play.chapter import Landings, Later, Offer
from tests.weekfive.policy import CastCard, RouteShare, Week, chip_cure, later
from tests.weektwo import weeksix as w6

FORTY_THREE = Landings(
    {"W1": ("t_w1",), "SL47": ("t_fish_again",), "W2": ("t_w2",), "W3": ("t_w3",), "B30": ("t_b30",)},
    {"A49": ("go_in_alone",)}, {}, {})
LAMP_WAY, GO_IN_ALONE = CardId("lamp_way"), CardId("go_in_alone")


def lamp_way_order() -> tuple[Offer, ...]:
    """The way's order card alone: the charwood order cards before it are the earlier chapters' Weeks'."""
    return tuple(o for o in c3.order_cards(c3.opening3(), ("charwood",)) if str(o.after.id) == str(LAMP_WAY))


def week_forty_three(route: str) -> Week:
    """Day forty-three's ids for `route`: X15's visit to B30's, from the Still's third turn. The film's chip needs no rule
    here: a route that takes rules wrote it in week four, and it fires again (D-261)."""
    return Week(
        start="X15", stop="B30", landed=FORTY_THREE.of, news=("W1", "SL47", "W2", "W3", "A49", "B30"),
        order_cards=lamp_way_order(),
        steps=(GO_IN_ALONE,), queued=(GO_IN_ALONE,))


def day_forty_three(route: str) -> Later:
    """X15's visit to B30's, week seven's first: day thirty-nine's moves carried on, the way run by its order card, and A49
    queued When ready once shown, or tapped when ready."""
    return later(w6.day_thirty_nine(route), week_forty_three(route), route)


FORTY_FOUR = Landings(
    {"W5": ("t_w5",), "W4": ("t_w4",), "W6": ("t_w6",), "SL48": ("t_stew_salt",), "W7": ("t_w7",), "B31": ("t_b31",)},
    {"A50": ("ask_old_man",)}, {}, {"O-hammer": OfferId("o_hammer")})
WALK_DEEP, FORGE_IRON, TRY_HOLD, IRON_TYRES = CardId("walk_deep"), CardId("forge_iron"), CardId("try_hold"), CardId("iron_tyres")
ASK_OLD_MAN, DEEP_ROPE, FORGE_HOOD = CardId("ask_old_man"), CardId("deep_rope"), CardId("forge_hood")
WALK_SHARE = {"typical": 1500, "sharp": 2000}
FORGE_SHARE = {"typical": 500, "sharp": 1000}
"""The hands' shares of the deep walks and the forge's iron from the visit each is shown (a route not named follows
typical)."""
SMITH = CastCard("smith", "{lane}_forge_iron", {"typical": 5000})
"""The smith's lane at half its time on the forge's iron once shown (D-270)."""
GO_DOWN_SHARE = {"typical": 2500, "evenings": 0}
SENT = (("n1", {"typical": "n1", "sharp": "n1", "whenever": "n1"}), ("n23", {"typical": "n23", "sharp": "n23"}),
        ("g_road", {"sharp": "g_road"}))
"""Who goes (week-seven plan item 12): typical sends two lanes, sharp three, whenever one and evenings none, each at a
quarter of its time. Lanes no route's rule taps, so a chip rule is never passed over for a lane's running share, and
whose own shares run at B30 on every route: the smith's and the tracker's aside, everyone else is in a crew by then,
whose own cards idle, so sharp's third is the road crew's card."""


def go_down(route: str) -> tuple[CastCard, ...]:
    """The go-down cards `route` holds, each on its own lane from the visit the cards show."""
    return tuple(CastCard("party", "{lane}_go_down", GO_DOWN_SHARE, {route: lane})
                 for _, lanes in SENT if (lane := lanes.get(route)) is not None)


FOUL = chip_cure("foul_air", "n2_fire_shaft")
"""The rule a route that takes rules writes on the seams' chip, which has no order card (D-262)."""
HAMMER = {"typical": AnswerId("o_hammer_food"), "sharp": AnswerId("o_hammer_build")}
"""Where the four from the next valley work first, as each route answers (a route not named follows typical): both
answers measured."""
JOBS = ("j_deep_rope", "j_forge_hood")
JOB_NO = {"sharp": "j_forge_hood"}
"""Lucy's jobs from B30, each answered yes when it shows but for the one the route here declines: both answers measured."""


def jobs(route: str) -> tuple[tuple[OfferId, AnswerId], ...]:
    no = JOB_NO.get(route)
    return tuple((OfferId(j), AnswerId(f"{j}_{'no' if j == no else 'yes'}")) for j in JOBS)


def week_forty_four(route: str) -> Week:
    """Day forty-four's ids for `route`: B30's visit to B31's."""
    return Week(
        start="B30", stop="B31", landed=FORTY_FOUR.of, news=("W5", "W4", "W6", "SL48", "O-hammer", "W7", "A50", "B31"),
        chips=(FOUL,),
        shares=(RouteShare(WALK_DEEP, WALK_SHARE), RouteShare(FORGE_IRON, FORGE_SHARE)),
        casts=(SMITH, *go_down(route)),
        arrivals=((OfferId("o_hammer"), HAMMER.get(route, HAMMER["typical"])),),
        asks=jobs(route),
        steps=(DEEP_ROPE, FORGE_HOOD, TRY_HOLD, IRON_TYRES, ASK_OLD_MAN), queued=(ASK_OLD_MAN,))


def day_forty_four(route: str) -> Later:
    """B30's visit to B31's, week seven's second: day forty-three's moves carried on, the seams' rule written once its
    chip is seen, the deep walks and the forge's iron in the hands' mix, the smith and the lanes sent along in the town's
    mix once shown, O-hammer by the route's answer, Lucy's jobs answered and tapped, the three tries and the tyres tapped
    once ready, and A50 queued When ready once shown, or tapped when ready."""
    return later(day_forty_three(route), week_forty_four(route), route)
