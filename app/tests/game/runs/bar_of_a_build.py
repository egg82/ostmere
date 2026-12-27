"""The bar of a worked build (SC23): the view says what is done and how fast it goes, whoever works it and at whatever pace."""
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.hands.days import Day
from ashfall_app.economy.state import CardShare, CardState, Mix
from ashfall_app.engine.core.ids import MixId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.shown.hands.test_nobody_on import made, under_way
from tests.game.shown.test_view_small import SHED

HALF = 9_000 * 1000
"""Half of the shed's five hours, in thousandths of a hand-second."""
ZED = PersonId("zed")


def books(doer: str) -> Catalogue:
    catalogue = made(doer)
    return replace(catalogue, people={**catalogue.people, ZED: (Case[bool](ALWAYS, True),)})


def worked(catalogue: Catalogue, shares: dict[str, int]) -> Save:
    """The shed half done, with a mix of their own for each of `shares`, in basis points."""
    save = under_way(catalogue, CardState(work=Segment(0, HALF, 0)))
    mixes = tuple(Mix(MixId(who), "", (CardShare(SHED, n),)) for who, n in shares.items())
    days = {PLAYER if who == "player" else PersonId(who): Day(MixId(who)) for who in shares}
    return replace(save, economy=replace(save.economy, mixes=mixes, days=days))


def bar(catalogue: Catalogue, save: Save) -> tuple[int, int, int, int | None]:
    [card] = [c for c in view(save, catalogue).cards if c.card == SHED]
    assert card.progress is not None and card.progress.since == save.economy.time
    return card.progress.done_ms, card.progress.whole_ms, card.progress.gain_ms, card.ready_at
