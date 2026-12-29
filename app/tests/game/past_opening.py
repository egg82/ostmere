"""A save of the real catalogue as the opening leaves it, for a test of what comes after."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import HANDED

ENDS = StateId("cart_news")
"""What the opening's end reads."""


def no_needs(made: Catalogue) -> Catalogue:
    """The town is never cold, hungry or tired: for a test of rounds and hours, which each of them changes."""
    return replace(made, town_needs=())


def past_opening(save: Save, made: Catalogue) -> Save:
    """The game's own hand-over makes it, of a new save."""
    story = replace(save.story, states={**save.story.states, ENDS: True})
    over = settled(replace(save, story=story), made, Seam())
    assert HANDED in over.story.since and [s.id for s in made.stretches[:2]] == sorted(over.story.opened)
    return over
