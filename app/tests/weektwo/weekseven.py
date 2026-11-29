"""Week seven's chapters as the routes play them (daythree/play/chapter.Later), played on from week six's end by the same
players (tests/weekfive/policy.py `later`): which content step is which story id, read off a save, and what each
chapter's Week names for the policies. Ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import CardId
from tests.daythree.play import content as c3
from tests.daythree.play.chapter import Landings, Later, Offer
from tests.weekfive.policy import Week, later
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
