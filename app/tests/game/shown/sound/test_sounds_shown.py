"""The sounds a view lists: which hold, what a stop ends, whose recording plays, and in what order (SC62, SC63)."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import view
from ashfall_app.game.drawn import SoundView
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.design.design_sheets import compiled_found
from tests.game.past_opening import past_opening
from tests.game.shown.test_view_small import begun
from tests.story import small

NEVER = Atom(Fact.SEEN, "never")


def sound(ident: str, stretch: str, plays: str, when: Condition = ALWAYS, **more: object) -> Screen:
    fields: dict[str, object] = {"plays": plays, **({"asset": f"r_{ident}"} if plays != "stop" and "same_as" not in more else {}), **more}
    return Screen("screen", ident, when, {k: v for k, v in fields.items() if v is not None}, StretchId(stretch))


def heard(*records: Screen) -> tuple[SoundView, ...]:
    made = small.catalogue()
    first = made.stretches[0]
    made = replace(made, stretches=tuple(replace(first, id=StretchId(s), order=n) for n, s in enumerate(("a", "b", "c"))),
                   screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}), *records))
    return view(begun(made), made).sounds


def test_a_stop_ends_its_beds_while_it_holds_and_is_no_sound_itself() -> None:
    beds = (sound("saw", "a", "bed"), sound("drip", "a", "bed"))
    assert [s.sound for s in heard(*beds, sound("quiet", "b", "stop", ends=("saw",)))] == ["saw", "drip"][1:]
    assert [s.sound for s in heard(*beds, sound("quiet", "b", "stop", NEVER, ends=("saw",)))] == ["saw", "drip"]


def struck(save: Save) -> Save:
    """The fire lit, with wood for it."""
    cards = {**save.economy.cards, CardId("strike_fire"): CardState(1)}
    wood = put(units(5), save.economy.time)
    return replace(save, economy=replace(save.economy, cards=cards, stores={**save.economy.stores, StoreId("dry_wood"): wood}))


def test_every_sound_of_the_first_two_stretches_with_a_recording_is_sent_with_it() -> None:
    made = compiled_found()[0]
    mine = {s.id: s for s in made.screens if s.kind == "screen" and "asset" in s.fields and s.stretch in ("i-0", "i-1")}
    placed = {i for i, s in mine.items() if "on_line" in s.fields}
    assert len(mine) > len(placed) > 0
    new = begun(made)
    first = replace(struck(new), story=replace(new.story, seen={**new.story.seen, **{BeatId(b): Since(0, 1) for b in ("t_evening", "t_h1")}}))
    save = past_opening(begun(made), made)
    lit = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("dry_wood"): put(units(9), save.economy.time)}))   # with wood its fire burns, until B5 (1108)
    since = next(iter(save.story.since.values()))
    seen = {**save.story.seen, **{BeatId(b): since for b in ("SL1", "B5")}}
    got = {s.sound: s.pieces for each in (first, lit, replace(save, story=replace(save.story, seen=seen))) for s in view(each, made).sounds}
    assert [i for i in mine if i not in placed and not got.get(i)] == []
    assert placed.isdisjoint(got)   # each plays with its line alone (SC62)
