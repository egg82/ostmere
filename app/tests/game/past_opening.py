"""A save of the real catalogue as the opening leaves it, for a test of what comes after."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import HANDED

ENDS = StateId("cart_news")
"""What the opening's end reads."""


def past_opening(save: Save, made: Catalogue) -> Save:
    """The game's own hand-over makes it, of a new save whose player is rested: the town's pool starts as full as their energy stands."""
    story = replace(save.story, states={**save.story.states, ENDS: True})
    rested = put(10 * QUANTITY_SCALE, save.economy.time)
    economy = replace(save.economy, stores={**save.economy.stores, StoreId("energy"): rested})
    over = settled(replace(save, economy=economy, story=story), made, Seam())
    assert HANDED in over.story.since and [s.id for s in made.stretches[:2]] == sorted(over.story.opened)
    return over
