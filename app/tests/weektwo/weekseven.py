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
SMITH = CastCard("smith", "{lane}_forge_iron", {"typical": 5000}, line="l_b29_7")
"""The smith's lane at half its time on the forge's iron once shown (D-270)."""
GO_DOWN_SHARE = {"typical": 2500, "evenings": 0}
SENT = (("n1", {"typical": "n1", "sharp": "n1", "whenever": "n1"}), ("g_road", {"typical": "g_road", "sharp": "g_road"}),
        ("g_field", {"sharp": "g_field"}))
"""Who goes (week-seven plan item 12): typical sends two lanes, sharp three, whenever one and evenings none, each at a
quarter of its time. Lanes no route's rule taps, so a chip rule is never passed over for a lane's running share, and
whose own shares run at B30 on every route: the smith's and the tracker's aside, everyone else is in a crew by then,
whose own cards idle, so the second and third are the road crew's card and the field crew's."""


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


FORTY_FIVE = Landings(
    {"W8": ("t_w8",), "W9": ("t_w9",), "SL49": ("t_bedesman_floor",), "W10": ("t_w10",), "B32": ("t_b32",)},
    {"A51": ("hold_shut",)}, {}, {})
BIND_HEAT, SCRIPTORIUM, HOLD_SHUT, PAGE_SHELF = CardId("bind_heat"), CardId("scriptorium"), CardId("hold_shut"), CardId("page_shelf")
BIND_SHARE = {"typical": 500, "sharp": 500, "evenings": 0}
"""The hands' share of binding heat from the visit it is shown (a route not named follows typical)."""
HELD = CastCard("n26", "{lane}_bind_heat", {"typical": 2500, "evenings": 0}, {"typical": "n26"})
"""The old man's lane at a quarter of its time on binding heat once shown: his lane is fixed, so every route holds it there."""
SORTER = CastCard("scribe", "{lane}_sort_pages", {"typical": 2500}, {"typical": "n31", "sharp": "n32", "whenever": "n33"})
"""One of the three on the deep pages at a quarter of its time once they join, a different one by route, so B33's cast
(day forty-six) reads a different count on each."""
SHELF_NO = {"sharp": "j_page_shelf"}
"""Lucy's third job, answered yes when it shows but on the route here that declines it: both answers measured."""


def scriptorium_order() -> tuple[Offer, ...]:
    """The dry room's order card alone: the iron order cards before it, if any, are the earlier chapters' Weeks'."""
    return tuple(o for o in c3.order_cards(c3.opening3(), ("iron",)) if str(o.after.id) == str(SCRIPTORIUM))


def week_forty_five(route: str) -> Week:
    """Day forty-five's ids for `route`: B31's visit to B32's."""
    no = SHELF_NO.get(route)
    return Week(
        start="B31", stop="B32", landed=FORTY_FIVE.of, news=("W8", "W9", "SL49", "W10", "A51", "B32"),
        shares=(RouteShare(BIND_HEAT, BIND_SHARE),),
        casts=(HELD, SORTER),
        order_cards=scriptorium_order(),
        asks=((OfferId("j_page_shelf"), AnswerId(f"j_page_shelf_{'no' if no else 'yes'}")),),
        steps=(PAGE_SHELF, HOLD_SHUT), queued=(HOLD_SHUT,))


def day_forty_five(route: str) -> Later:
    """B31's visit to B32's, week seven's third: day forty-four's moves carried on, binding heat in the hands' mix and on
    the old man's lane, one of the three on the deep pages, the dry room run by its order card, Lucy's third job answered
    and tapped, and A51 queued When ready once shown, or tapped when ready."""
    return later(day_forty_four(route), week_forty_five(route), route)


FORTY_SIX = Landings(
    {"W11": ("t_w11",), "SL50": ("t_cloths",), "W12": ("t_w12",), "W13": ("t_w13",), "W14": ("t_w14",), "B33": ("t_b33",),
     "W15": ("t_w15",), "W16": ("t_w16",)},
    {"A52": ("read_the_mark",)}, {}, {"O-fog": OfferId("o_fog")})
READ_THE_MARK, POST_WALL, CARRY_IRONS = CardId("read_the_mark"), CardId("post_wall"), CardId("carry_irons")
POST = {"typical": chip_cure("post_frozen", "n2_warm_post"), "sharp": chip_cure("post_frozen", "carry_irons")}
"""The rule a route that takes rules writes on the post's chip, which has no order card (week-seven plan item 12): a
lane warms the post on typical, and sharp carries the held heat out by hand (a route not named follows typical)."""
FOG = {"typical": AnswerId("o_fog_food"), "sharp": AnswerId("o_fog_build")}
"""Where the two from the fog road work first, as each route answers (a route not named follows typical): both answers
measured."""
WALL_NO = {"sharp": "j_post_wall"}
"""Lucy's last job, answered yes when it shows but on the route here that declines it: both answers measured."""


def week_forty_six(route: str) -> Week:
    """Day forty-six's ids for `route`: B32's visit to W16's, dusk 49 on the calendar."""
    no = WALL_NO.get(route)
    return Week(
        start="B32", stop="W16", landed=FORTY_SIX.of,
        news=("W11", "SL50", "W12", "W13", "W14", "A52", "B33", "O-fog", "W15", "W16"),
        chips=(POST.get(route, POST["typical"]),),
        arrivals=((OfferId("o_fog"), FOG.get(route, FOG["typical"])),),
        asks=((OfferId("j_post_wall"), AnswerId(f"j_post_wall_{'no' if no else 'yes'}")),),
        steps=(POST_WALL, READ_THE_MARK), queued=(READ_THE_MARK,))


def day_forty_six(route: str) -> Later:
    """B32's visit to W16's, week seven's last: day forty-five's moves carried on, the post's rule written once its chip is
    seen, O-fog by the route's answer, Lucy's last job answered and tapped, and A52 queued When ready once shown, or tapped
    when ready."""
    return later(day_forty_five(route), week_forty_six(route), route)
