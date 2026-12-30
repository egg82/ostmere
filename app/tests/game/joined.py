"""One small made-up game with both halves in it: the story's small catalogue and the economy's, over one save."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import Card, Mark
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Condition, Value
from ashfall_app.design.effects import On, Per
from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.economy.placing import town_mixes
from ashfall_app.economy.state import CardShare, CardState, Day, Mix
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.save import Save
from tests.economy.small import HOUR, card, rate
from tests.game.shown.acquainted import knows
from tests.story import small as story
from tests.story.small import flag, sets

FIRST = 20 * HOUR
"""The first dawn."""


def job(name: str, hours: int, when: Condition = ALWAYS, needs: Mapping[str, int] | None = None, **more: Any) -> Card:
    return replace(card(name, needs), when=when, work_hh=(Case(ALWAYS, Fraction(hours)),), **more)


WALL = job("wall", 3, needs={"ore": 2}, stages=2, marks=(Mark(ALWAYS, sets(built=True)),), brings={StoreId("dry_wood"): Fraction(5)})
"""Two stages of three hours, each begun with two ore. Its first can begin at 2 hours, so they end at 5 and at 8."""
PATH = job("path", 4, when=flag("built"))
"""Open once the wall's mark is set, so from the instant that the wall is done."""


def book(*cards: Card, **more: Any) -> Catalogue:
    """An ore an hour comes in, three hours' wood burns away, and one person works. The second stretch opens if the wood was ever out after it was lit."""
    wood_out, out = replace(story.state("wood_out"), measured=True), story.both(flag("lit"), flag("wood_out"))
    was = story.state("was_out", rule=out, fixed=out)
    states = (wood_out, was, story.state("lit"), story.state("built"), *more.pop("states", ()))
    made = story.catalogue(states=states, cards=(WALL, PATH, *cards), second_opens=flag("was_out"), **more)
    effects = (rate("dig", On.STORE, "ore", 1), rate("burn", On.NEED, "dry_wood", 1), rate("tallow", On.STORE, "fat", 6, Per.NIGHT))
    people = {PersonId("worker"): (Case[bool](ALWAYS, True),)}
    return replace(made, digest="joined", effects={e.id: e for e in effects}, people=people,
                   stores=frozenset(StoreId(s) for s in ("ore", "dry_wood", "fat")))


def start(made: Catalogue, **stores: int) -> Save:
    """The player has met everybody, and has started the wall and the path where they are (SC81)."""
    save = new_save(made, 7, FIRST)
    held = {StoreId(s): put(units(n), 0) for s, n in sorted({"dry_wood": 3, **stores}.items())}
    return knows(story.with_states(replace(save, economy=replace(save.economy, stores=held, cards={c.id: CardState(tapped=True) for c in (WALL, PATH) if c.id in made.cards})), lit=True), made.people)


def with_mix(save: Save, name: str, **shares: int) -> Save:
    """The player's running mix, in basis points."""
    mix = Mix(MixId(name), name, tuple(CardShare(CardId(c), n) for c, n in shares.items()))
    economy = save.economy
    return replace(save, economy=replace(economy, mixes=(*economy.mixes, mix), days={**economy.days, PLAYER: Day(mix.id)}))


def town_on(save: Save, made: Catalogue, card: str) -> Save:
    """Everybody but the player is all day on one job, by the town's mix or by their own, so that nothing else moves by their hands."""
    mix = Mix(MixId("town_on"), "town_on", (CardShare(CardId(card), 10_000),))
    economy = save.economy
    return replace(save, economy=replace(economy, mixes=(*economy.mixes, mix), days={**economy.days, **{who: Day(mix.id) for who in (town_mixes.FIRST, *made.people) if who != PLAYER}}))


def done_work(card: CardView) -> int | None:
    """The seconds of the card's `work` that its bar has done."""
    return None if card.progress is None else card.progress.done_ms * card.work // card.progress.whole_ms


def stands(save: Save, name: str) -> Value | None:
    return save.story.states.get(StateId(name))
