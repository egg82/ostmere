"""Week eight's chapters as the routes play them (daythree/play/chapter.Later), played on from week seven's end by the same
players (tests/weekfive/policy.py `later`): which content step is which story id, read off a save, and what each
chapter's Week names for the policies. Ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import AnswerId, CardId, OfferId
from tests.daythree.play import content as c3
from tests.daythree.play.chapter import Landings, Later, Offer
from tests.weekfive.policy import CastCard, RouteShare, TwoAnswer, Week, chip_cure, later
from tests.weektwo import weekseven as w7

FIFTY = Landings(
    {"V1": ("t_v1",), "SL51": ("t_bloom_again",), "V2": ("t_v2",), "V3": ("t_v3",), "B34": ("t_b34",)},
    {"A53": ("walk_the_line",)}, {}, {})
SNARE_LINE, WALK_THE_LINE, DOOR_SACKING = CardId("snare_line"), CardId("walk_the_line"), CardId("door_sacking")
SACKING_NO = {"sharp": "j_door_sacking"}
"""Lucy's first job of week eight, answered yes when it shows but on the route here that declines it: both answers
measured."""


def snare_line_order() -> tuple[Offer, ...]:
    """The snare line's order card alone: the cord order cards before it are the earlier chapters' Weeks'."""
    return tuple(o for o in c3.order_cards(c3.opening3(), ("cord",)) if str(o.after.id) == str(SNARE_LINE))


def week_fifty(route: str) -> Week:
    """Day fifty's ids for `route`: W16's visit to B34's, from the Drift's third turn. The roofs' and the track's chips need
    no rule here: a route that takes rules wrote them in weeks two and five, and they fire again."""
    no = SACKING_NO.get(route)
    return Week(
        start="W16", stop="B34", landed=FIFTY.of, news=("V1", "SL51", "V2", "V3", "A53", "B34"),
        order_cards=snare_line_order(),
        asks=((OfferId("j_door_sacking"), AnswerId(f"j_door_sacking_{'no' if no else 'yes'}")),),
        steps=(DOOR_SACKING, WALK_THE_LINE), queued=(WALK_THE_LINE,))


def day_fifty(route: str) -> Later:
    """W16's visit to B34's, week eight's first: day forty-six's moves carried on, the snare line run by its order card,
    Lucy's job answered and tapped, and A53 queued When ready once shown, or tapped when ready."""
    return later(w7.day_forty_six(route), week_fifty(route), route)


FIFTY_ONE = Landings(
    {"V4": ("t_v4",), "V5": ("t_v5",), "SL52": ("t_bread",), "V6": ("t_v6",), "V7": ("t_v7",), "B35": ("t_b35",)},
    {"A54": ("go_to_elder",)}, {}, {})
MINING_CAMP, QUARRY, GO_TO_ELDER, CAMP_OVEN = CardId("mining_camp"), CardId("quarry"), CardId("go_to_elder"), CardId("camp_oven")
KEEP_SHARE = {"typical": 2500, "evenings": 0}
"""Who keeps watch at the camp (week-eight plan item 14): the lanes week seven sends down (weekseven.SENT), typical two,
sharp three, whenever one and evenings none, each at a quarter of its time, so no route's chip rule is passed over."""
QUARRY_SHARE = {"typical": 1000}
"""The hands' share of the quarry from the visit it is shown (a route not named follows typical)."""
OVEN_NO = {"whenever": "j_camp_oven"}
"""Lucy's second job of week eight, answered yes when it shows but on the route here that declines it: both answers
measured."""


def mining_camp_order() -> tuple[Offer, ...]:
    """The camp's order card alone: the iron order cards before it are the earlier chapters' Weeks'."""
    return tuple(o for o in c3.order_cards(c3.opening3(), ("iron",)) if str(o.after.id) == str(MINING_CAMP))


def keep_camp(route: str) -> tuple[CastCard, ...]:
    """The watch cards `route` holds, each on its own lane from the visit the cards show."""
    return tuple(CastCard("camp", "{lane}_keep_camp", KEEP_SHARE, {route: lane})
                 for _, lanes in w7.SENT if (lane := lanes.get(route)) is not None)


def week_fifty_one(route: str) -> Week:
    """Day fifty-one's ids for `route`: B34's visit to B35's."""
    no = OVEN_NO.get(route)
    return Week(
        start="B34", stop="B35", landed=FIFTY_ONE.of, news=("V4", "V5", "SL52", "V6", "V7", "A54", "B35"),
        shares=(RouteShare(QUARRY, QUARRY_SHARE),),
        casts=keep_camp(route),
        order_cards=mining_camp_order(),
        asks=((OfferId("j_camp_oven"), AnswerId(f"j_camp_oven_{'no' if no else 'yes'}")),),
        steps=(CAMP_OVEN, GO_TO_ELDER), queued=(GO_TO_ELDER,))


def day_fifty_one(route: str) -> Later:
    """B34's visit to B35's, week eight's second: day fifty's moves carried on, the camp run by its order card, the watch
    kept on the route's lanes once shown, the quarry in the hands' mix, Lucy's job answered and tapped, and A54 queued When
    ready once shown, or tapped when ready."""
    return later(day_fifty(route), week_fifty_one(route), route)


FIFTY_TWO = Landings(
    {"V8": ("t_v8",), "V9": ("t_v9",), "V10": ("t_v10",), "V11": ("t_v11",), "SL53": ("t_knot_children",), "V12": ("t_v12",),
     "B36": ("t_b36",)},
    {"A55": ("into_the_dig",)}, {}, {"O-split": OfferId("o_split")})
DIG_HALL, CAUSEWAY, INTO_THE_DIG = CardId("dig_hall"), CardId("causeway"), CardId("into_the_dig")
TRADE_WARM, LIGHT_CAMP, MARK_FLATS = CardId("trade_warm"), CardId("light_camp"), CardId("mark_flats")
DIG_LADDER, FLATS_POLES = CardId("dig_ladder"), CardId("flats_poles")
TRADE_SHARE = {"typical": 500, "evenings": 0}
"""The hands' share of the trade from B35's visit on (week-eight plan item 14: the trade on at least one route, off on one)."""
LIGHT_SHARE = {"typical": 500, "whenever": 0, "evenings": 0}
"""The hands' share of the camp's lamps, burning the trade's eel oil (a route not named follows typical)."""
READER = CastCard("scribe", "{lane}_read_pages", {"typical": 2500, "evenings": 0}, line="l_b33_3")
"""The scribe's card on the lane the role was cast on, from V11's visit."""
CAMP = {"typical": chip_cure("camp_choked", "n2_hang_cloths"), "sharp": chip_cure("camp_choked", "hang_cloths")}
"""The rule a route that takes rules writes on the camp's chip, which has no order card (week-eight plan item 9): a lane
hangs the cloths on typical, the hands on sharp (a route not named follows typical)."""
SPLIT = {"typical": AnswerId("o_split_food"), "sharp": AnswerId("o_split_build")}
"""Where the two at the gate work first, as each route answers (a route not named follows typical): both answers measured."""
LADDER_NO = {"whenever": "j_dig_ladder"}
POLES_NO = {"sharp": "j_flats_poles"}
"""Lucy's third and fourth jobs of week eight, answered yes when they show but on the route here that declines each: both
answers measured."""
MARKS = frozenset({"typical"})
"""The routes that mark the flats once three charts are in (the one-off on one route)."""


def build_order(store: str, card: CardId) -> tuple[Offer, ...]:
    """`card`'s order card alone: the order cards on `store` before it are the earlier chapters' Weeks'."""
    return tuple(o for o in c3.order_cards(c3.opening3(), (store,)) if str(o.after.id) == str(card))


def week_fifty_two(route: str) -> Week:
    """Day fifty-two's ids for `route`: B35's visit to B36's."""
    ladder, poles = LADDER_NO.get(route), POLES_NO.get(route)
    return Week(
        start="B35", stop="B36", landed=FIFTY_TWO.of,
        news=("V8", "V9", "O-split", "V10", "V11", "SL53", "V12", "A55", "B36"),
        chips=(CAMP.get(route, CAMP["typical"]),),
        shares=(RouteShare(TRADE_WARM, TRADE_SHARE), RouteShare(LIGHT_CAMP, LIGHT_SHARE)),
        casts=(READER,),
        order_cards=(*build_order("stakes", DIG_HALL), *build_order("seam_stone", CAUSEWAY)),
        arrivals=((OfferId("o_split"), SPLIT.get(route, SPLIT["typical"])),),
        asks=((OfferId("j_dig_ladder"), AnswerId(f"j_dig_ladder_{'no' if ladder else 'yes'}")),
              (OfferId("j_flats_poles"), AnswerId(f"j_flats_poles_{'no' if poles else 'yes'}"))),
        steps=(DIG_LADDER, FLATS_POLES, *((MARK_FLATS,) if route in MARKS else ()), INTO_THE_DIG), queued=(INTO_THE_DIG,))


def day_fifty_two(route: str) -> Later:
    """B35's visit to B36's, week eight's third: day fifty-one's moves carried on, the camp's rule written once its chip is
    seen, the trade and the lamps in the hands' mix, the scribe on the pages, the dig and the causeway run by their order
    cards, O-split by the route's answer, Lucy's jobs answered and tapped, and A55 queued When ready once shown, or tapped
    when ready."""
    return later(day_fifty_one(route), week_fifty_two(route), route)


FIFTY_THREE = Landings(
    {"V13": ("t_v13",), "SL54": ("t_bedesman_stone",), "V14": ("t_v14",), "SB-face": ("t_face",), "B37": ("t_b37",),
     "V15": ("t_v15",), "V16": ("t_v16",)},
    {"A56": ("far_end",)}, {}, {"O-price": OfferId("o_price")})
FAR_END = CardId("far_end")
PRICE = TwoAnswer(OfferId("o_price"), {"typical": AnswerId("o_price_stand"), "sharp": AnswerId("o_price_ask")})
"""The ending offer, answered by hand in the visit it shows (no kind's rule answers it): typical lets the custom stand,
sharp asks (a route not named follows typical), so both answers are measured (week-eight plan item 14)."""


def week_fifty_three(route: str) -> Week:
    """Day fifty-three's ids for `route`: B36's visit to V16's, dusk 56 on the calendar. The causeway's order card is day
    fifty-two's Week's, carried on."""
    return Week(
        start="B36", stop="V16", landed=FIFTY_THREE.of,
        news=("V13", "SL54", "V14", "SB-face", "O-price", "A56", "B37", "V15", "V16"),
        two_answers=(PRICE,), steps=(FAR_END,), queued=(FAR_END,))


def day_fifty_three(route: str) -> Later:
    """B36's visit to V16's, week eight's last: day fifty-two's moves carried on, the causeway still on its order card,
    O-price answered by the route's hand, and A56 queued When ready once shown, or tapped when ready."""
    return later(day_fifty_two(route), week_fifty_three(route), route)
