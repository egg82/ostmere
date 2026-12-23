"""The camp's level on the page: the level, how far to the next, and what the next brings."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import tomllib

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import Do, Effect, On, Per
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import view
from ashfall_app.game.screen import View
from tests.design.opening.opening_sheets import rows
from tests.economy.small import card, rate
from tests.game.shown.test_view_small import begun, word
from tests.story import small

CAMP, WOOD = StoreId("camp"), StoreId("wood")
MARKS = (10, 20, 30)
PAYS = ("something new", "wood holds {to} instead of {from}, {pct}", "the rack does {to} instead of {from}")


def says(ident: str, text: str) -> Screen:
    return Screen("ui-words", ident, ALWAYS, {"kind": ident.partition(":")[0], "text": text})


def level(n: int) -> StateId:
    return StateId(f"camp_level_{n}")


def at(n: int) -> Atom:
    return Atom(Fact.STATE, level(n))


def camp_book() -> Catalogue:
    rack = replace(card("rack"), pays=(
        (rate("rack2", On.STORE, "wood", 2, per=Per.ONCE, when=at(3)), None),))
    states = tuple(replace(small.state(level(n)), level=Level(Measures.STORE, "camp", False, Fraction(mark), None), measured=True) for n, mark in enumerate(MARKS, 1))
    states = (*states, small.state("met"))
    effects = [rate("cap_wood", On.CAP, "wood", 6, per=Per.ONCE, op=Do.SET), rate("up1", On.CAP, "wood", "3/2", per=Per.ONCE, op=Do.TIMES, when=at(2)),
               rate("cap_camp", On.CAP, "camp", 29, per=Per.ONCE, op=Do.SET),
               rate("lift", On.CAP, "camp", 100, per=Per.ONCE, op=Do.ADD, when=Atom(Fact.DONE, "shed"))]
    made = small.catalogue(cards=(card("shed"), rack), states=states, lines=(small.line("name_shed", "card:shed"),))
    words = (says("camp:camp_reached", "level {n}"), says("camp:camp_next", "level {level}: {pays}"), says("camp:camp_unnamed", "level {level}: not yet"),
             says("camp:camp_held", "level {level}: waits"), says("camp:camp_lifted", "level {level}: finish {card}"),
             *(says(f"camp_pays:{level(n)}", text) for n, text in enumerate(PAYS, 1)), word("item", "camp"), word("item", "wood"), Screen("pages", "town", ALWAYS, {"name": "the town"}))
    return replace(made, screens=words, stores=frozenset({CAMP, WOOD}), effects={e.id: e for e in effects})


def shown(camp: int, wood: bool = True, done: bool = False) -> View:
    made = camp_book()
    save = begun(made)
    stores = {CAMP: Segment(0, units(camp), 0), **({WOOD: Segment(0, 0, 0)} if wood else {})}
    cards = {CardId("shed"): CardState(stage=1)} if done else {}
    return view(replace(save, economy=replace(save.economy, stores=stores, cards=cards)), made)


def test_nothing_is_said_of_the_camp_before_its_first_level() -> None:
    got = shown(9)
    assert got.camp is None and CAMP not in {s.store for s in got.stores}


def test_the_level_the_bar_and_what_the_next_brings() -> None:
    got = shown(12).camp
    assert got is not None
    assert (got.title, got.since, got.to, got.held_at, got.waits) == ("the camp level 1", units(10), units(20), None, None)
    assert got.now.start_value == units(12)
    assert got.next == "level 2: wood holds 9 instead of 6, +50%"


def test_a_level_names_nothing_that_is_not_on_screen() -> None:
    hidden = shown(10, wood=False).camp
    assert hidden is not None and hidden.next == "level 2: not yet"


def test_past_the_last_level_there_is_no_next() -> None:
    got = shown(30, done=True).camp
    assert got is not None and (got.title, got.to, got.next) == ("the camp level 3", None, None)


def test_a_held_level_says_it_waits_and_then_names_the_card_that_lifts_it() -> None:
    got = shown(29).camp
    assert got is not None and (got.held_at, got.to) == (units(29), units(30))
    assert got.waits == "level 3: finish name_shed" and got.next == "level 3: the rack does 2 instead of 0"
    lifted = shown(29, done=True).camp
    assert lifted is not None and (lifted.held_at, lifted.waits) == (None, None)


def test_each_level_of_the_opening_brings_mains_words() -> None:
    rules = Path(__file__).resolve().parents[3] / "ashfall_app" / "rules"
    files = [tomllib.loads((rules / name).read_text(encoding="utf-8")) for name in
             ("opening.toml", "days/week_one/day_one.toml", "days/week_one/day_two.toml")]
    text = {key: said for part in files for key, said in part["text"].items()}
    levels = {n["at_items"]: n for d in files for n in (*d.get("camp", {}).get("levels", ()), *d.get("camp_levels", ()))}
    ours = {r["id"]: r["text"] for r in rows("ui-words") if r["kind"] == "camp_pays"}
    assert ours == {f"camp_level_{n}": text[levels[mark]["pays_key"]] for n, mark in enumerate(sorted(levels), 1)}
