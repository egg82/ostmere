"""An amount on `hours` with no unit is hand-hours (format.md, "Rates"): each real one that is `once`, by whom it names."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.fires import fired
from ashfall_app.economy.hands.claims import parts_of
from ashfall_app.economy.placing.on_crew import in_town
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Claim, Economy
from ashfall_app.economy.stores import Town
from tests.economy.small import none_left
from tests.economy.towns import facts_of, holding

HOUR = 3_600
type Facts = Mapping[Name, Value]


def at(*opened: str, **states: Value) -> Facts:
    return {**{(Fact.OPENED, stretch): True for stretch in ("i-1", *opened)}, **{(Fact.STATE, name): value for name, value in states.items()}}


CASES: tuple[tuple[str, Facts, str | None, int], ...] = (
    ("i-6/r_martin_up", at("i-6", o_rack="no", martin_is="town"), "martin", 8),
    ("i-6/r_richard_away", at("i-3", "i-6", o_cart="left", richard_is="town"), "richard", 8),
    ("iv-1/r_pile_left", at("iv-1", o_pile="left"), None, 48),
    ("iv-3/r_clerk_denis", at("iii-6", "iv-3", o_clerk_out="home", denis_in=True), "denis", 24),
    ("iv-3/r_reader_prudence", at("iii-6", "iv-3", o_reader="prudence", prudence_is="town"), "prudence", 24),
    ("iv-4/r_lens_vincent", at("iii-2", "iv-4", lens_cool=True, vincent_is="town"), "vincent", 24),
)


def once(made: Catalogue, facts: Facts, economy: Economy) -> Town:
    """The town after what is due now has fired."""
    town = Loop(economy, made, facts_of(made, facts)).now().town
    return replace(town, economy=fired(town))


def owed(town: Town, name: str) -> list[Claim]:
    return [claim for claim in town.economy.claims if claim.source == EffectId(name)]


@pytest.mark.parametrize(("name", "facts", "who", "hours"), CASES, ids=[c[0] for c in CASES])
def test_it_is_owed_once_by_whom_it_names(made: Catalogue, name: str, facts: Facts, who: str | None, hours: int) -> None:
    opened = {fact: value for fact, value in facts.items() if fact[0] is Fact.OPENED}
    assert not owed(once(made, opened, holding(roots=50)), name)
    town = once(made, facts, holding(roots=50))
    assert [(claim.who, claim.whole) for claim in owed(town, name)] == [(who, hours * HOUR)]
    assert len(owed(once(made, facts, town.economy), name)) == 1


@pytest.mark.parametrize(("name", "facts", "who", "hours"), CASES, ids=[c[0] for c in CASES])
def test_it_takes_the_day_of_those_who_owe_it(made: Catalogue, name: str, facts: Facts, who: str | None, hours: int) -> None:
    town = once(made, facts, holding(roots=50))
    here = in_town(town)
    parts = parts_of(town, here, {}, frozenset(), none_left, {}, ())
    paying = {p for p, own in parts.items() for part in own if part.source == EffectId(name) and part.of_day}
    assert paying == (set(here) - {PLAYER} if who is None else {PersonId(who)}) and paying
