"""Week eight's chapters as the routes play them (daythree/play/chapter.Later), played on from week seven's end by the same
players (tests/weekfive/policy.py `later`): which content step is which story id, read off a save, and what each
chapter's Week names for the policies. Ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import AnswerId, CardId, OfferId
from tests.daythree.play import content as c3
from tests.daythree.play.chapter import Landings, Later, Offer
from tests.weekfive.policy import CastCard, RouteShare, Week, later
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
