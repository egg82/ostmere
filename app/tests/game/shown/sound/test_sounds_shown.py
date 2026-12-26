"""The sounds a view lists: which hold, what a stop ends, whose recording plays, and in what order (SC62, SC63)."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import view
from ashfall_app.game.drawn import Plays, SoundView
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


def of(got: tuple[SoundView, ...], plays: Plays) -> list[str]:
    return [s.sound for s in got if s.plays is plays]


def test_beds_and_music_come_the_latest_stretch_first_and_once_sounds_in_story_order() -> None:
    got = heard(sound("bed_a", "a", "bed"), sound("song_a", "a", "music"), sound("once_a", "a", "once"),
                sound("bed_b", "b", "bed"), sound("once_b", "b", "once"), sound("bed_c", "c", "bed"), sound("song_c", "c", "music"),
                sound("not_yet", "c", "bed", NEVER))
    assert of(got, Plays.BED) == ["bed_c", "bed_b", "bed_a"]
    assert of(got, Plays.MUSIC) == ["song_c", "song_a"]
    assert of(got, Plays.ONCE) == ["once_a", "once_b"]   # the page plays the last of those it missed


def test_a_stop_ends_its_beds_while_it_holds_and_is_no_sound_itself() -> None:
    beds = (sound("saw", "a", "bed"), sound("drip", "a", "bed"))
    assert [s.sound for s in heard(*beds, sound("quiet", "b", "stop", ends=("saw",)))] == ["saw", "drip"][1:]
    assert [s.sound for s in heard(*beds, sound("quiet", "b", "stop", NEVER, ends=("saw",)))] == ["saw", "drip"]


def test_a_silence_says_what_it_keeps_and_one_without_keeps_nothing() -> None:
    bare, kept = heard(sound("hush", "a", "silence", asset=None), sound("mourn", "a", "silence", asset=None, keeps=("drip",)))
    assert (bare.pieces, bare.keeps, kept.keeps) == ((), (), ("drip",))


def test_the_recordings_are_its_own_or_those_of_the_sound_it_is_the_same_as() -> None:
    got = heard(sound("song", "a", "music", asset=("one", "two")), sound("again", "b", "bed", same_as="song"),
                sound("unpicked", "b", "once", asset=None), sound("knock", "b", "once"))
    assert {s.sound: s.pieces for s in got} == {"again": ("one", "two"), "song": ("one", "two"), "unpicked": (), "knock": ("r_knock",)}


def test_a_page_sound_names_its_page_and_a_caption_is_the_first_that_holds() -> None:
    cases = (Case(NEVER, "not this"), Case(ALWAYS, "this"))
    here, everywhere = heard(sound("here", "b", "bed", at="town", caption=cases), sound("all", "a", "bed", asset=None, caption="said"))
    assert (here.place, here.caption) == ("town", "this")
    assert (everywhere.place, everywhere.caption, everywhere.pieces) == (None, "said", ())


def struck(save: Save) -> Save:
    """The fire lit, with wood for it."""
    cards = {**save.economy.cards, CardId("strike_fire"): CardState(1)}
    wood = put(units(5), save.economy.time)
    return replace(save, economy=replace(save.economy, cards=cards, stores={**save.economy.stores, StoreId("dry_wood"): wood}))


def test_the_first_two_days_have_a_fire_from_when_it_is_lit_music_that_goes_on_past_the_hand_over_and_one_howl() -> None:
    made = compiled_found()[0]
    new = begun(made)
    lit = struck(new)
    since = Since(0, 1)
    seen = {**lit.story.seen, **{BeatId(b): since for b in ("t_evening", "t_h1")}}
    evening = replace(lit, story=replace(lit.story, seen=seen))

    def said(save: Save) -> list[tuple[Plays, tuple[str, ...], str | None]]:
        return [(s.plays, s.pieces, s.place) for s in view(save, made).sounds]

    fire = (Plays.BED, ("small_fire",), "town")
    music = (Plays.MUSIC, ("quiet_roe", "quiet_fruits"), None)
    assert said(new) == []
    assert said(lit) == [fire]
    assert said(evening) == [fire, music, (Plays.ONCE, ("wolf_howl",), None)]
    assert said(past_opening(evening, made)) == [music]   # the same recordings, which the page carries on (sound.test.ts)


def test_every_sound_of_the_first_two_stretches_with_a_recording_is_sent_with_it() -> None:
    made = compiled_found()[0]
    mine = {s.id: s for s in made.screens if s.kind == "screen" and "asset" in s.fields and s.stretch in ("i-0", "i-1")}
    placed = {i for i, s in mine.items() if "on_line" in s.fields}
    assert len(mine) > len(placed) > 0
    new = begun(made)
    first = replace(struck(new), story=replace(new.story, seen={**new.story.seen, **{BeatId(b): Since(0, 1) for b in ("t_evening", "t_h1")}}))
    save = past_opening(begun(made), made)
    since = next(iter(save.story.since.values()))
    seen = {**save.story.seen, **{BeatId(b): since for b in ("SL1", "B5")}}
    got = {s.sound: s.pieces for each in (first, replace(save, story=replace(save.story, seen=seen))) for s in view(each, made).sounds}
    assert [i for i in mine if i not in placed and not got.get(i)] == []
    assert placed.isdisjoint(got)   # each plays with its line alone (SC62)
