"""A town of the opening with little in its stores, for the tests of what waits in Next."""
from dataclasses import replace
from random import Random

from ashfall_app.design.ids import OPENING, PLAYER, BeatId
from ashfall_app.economy.state import CardState, Day, QueuedRun
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.calendar import DAY
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.opening.player import catalogue

SCREEN, LINE, LATER = CardId("screen_fire"), CardId("woodcutting"), CardId("n1_cut")
"""LATER stands in for LINE once every beat is over."""


def town(seed: int, busy: bool, every: bool = False) -> Save:
    """Some of the opening's beats are over and of its glowing cards done, or `every` one, and the stores hold little."""
    made, roll = catalogue()[0], Random(seed)
    save = new_save(made, 7, DAY)
    beats = [b.id for b in made.beats.values() if b.stretch == OPENING]
    seen = {**save.story.seen, **{BeatId(b): Since(0, 1) for b in beats if every or roll.random() < 0.8}}
    stores = {**save.economy.stores, **{s: put(units(roll.choice((0, 0, 1, 6, 40))), 0) for s in made.stores if s in made.shown_stores}}
    done = {c.id: CardState(stage=1) for c in made.cards.values() if c.stretch == OPENING and c.id != SCREEN and (c.glows or c.id == "evening") and (every or roll.random() < 0.6)}
    economy = replace(save.economy, stores=stores, cards={**save.economy.cards, **done})
    if busy:
        line = LATER if every else LINE
        economy = replace(economy, orders=replace(economy.orders, queue=(QueuedRun(line),)), days={**economy.days, PLAYER: Day(None, tap=line)})
    return replace(save, economy=economy, story=replace(save.story, seen=seen))
