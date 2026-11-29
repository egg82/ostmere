"""Week six's chapters as the routes play them (daythree/play/chapter.Later), played on from week five's end by the same
players (tests/weekfive/policy.py `later`): which content step is which story id, read off a save, and what each
chapter's Week names for the policies. Ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import CardId
from tests.daythree.play import content as c3
from tests.daythree.play.chapter import Landings, Later
from tests.weekfive.policy import Week, chip_cure, later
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
