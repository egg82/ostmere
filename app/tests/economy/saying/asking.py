"""A `game:` name asked of a save, and a line said in it, for the tests of the names."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.saying.sums import Answer
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.blanks import numbers, spoken
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save


def asked(save: Save, made: Catalogue, name: str) -> Answer:
    """As a line asks it, so a name that is still owed raises."""
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    return numbers(save, made, Seam())(facts)(Ref("game", (name,), f"game:{name}"))


def said(save: Save, made: Catalogue, line: str) -> str:
    return spoken(save, made, next(x for each in made.lines.values() for x in each if x.id == line), Seam())


def stocked(save: Save, **stores: int) -> Save:
    now = save.economy.time
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **{StoreId(s): put(units(n), now) for s, n in stores.items()}}))


def tallied(save: Save, **tallies: int) -> Save:
    return replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, **tallies}))
