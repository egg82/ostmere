"""SC83: the chips of a town's needs say the percent that the engine slows everybody by."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.needs.town import slower
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from tests.game.shown.test_out_and_left import fires
from tests.story.conftest import made

__all__ = ["made"]


def test_the_chips_add_up_to_what_the_town_is_slowed_by(made: Catalogue) -> None:
    save = fires(made)
    economy = save.economy
    none = Segment(economy.time, 0, 0)
    stores = {**economy.stores, **{StoreId(s): none for s in ("dry_wood", "roots", "meals")}}
    for pot in (0, 1):
        cards = {**economy.cards, CardId("cook_pot"): CardState(pot)}
        now = settled(replace(save, economy=replace(economy, stores=stores, cards=cards)), made, Seam())
        chips = view(now, made).felt
        assert [c.state for c in chips] == ["cold", "hungry"]
        assert sum(Fraction(c.cost.split("%")[0]) for c in chips) == -slower(Seam().town(now.economy, made, facts_of(now, made, Seam())))
