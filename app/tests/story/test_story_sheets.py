"""The visit rules over every record of the real sheets that they are about, each scene free of its `when` and of any hush. By id only."""
from collections.abc import Iterable, Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, Name, Value
from ashfall_app.design.evaluate import reads
from ashfall_app.design.ids import OPENING, PLAYER, BeatId, OutcomeId, PersonId, StateId
from ashfall_app.design.records import Beat, Line, OnStage, OnVisit, Slot
from ashfall_app.design.scenes.landing import landing, stops
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.save import Save
from ashfall_app.game.visits import LookedIn
from ashfall_app.story.lines import versions
from ashfall_app.story.reading import Working
from ashfall_app.story.scenes import kept_away
from ashfall_app.story.state import Since
from tests.story.small import World, beat, look, names, new, owe
from tests.story.test_story_real import at, part_of

JOB = CardId("a_job_of_no_scenes")
TALK = (Slot.CHATTER, Slot.NAG, Slot.JOURNAL, Slot.SCREEN)


def untalked(made: Catalogue) -> Mapping[Slot | str, tuple[Line, ...]]:
    """Without the daily talk, which waits on scenes a book here leaves out and is no part of what these read."""
    return {where: found for where, found in made.lines.items() if where not in TALK}


def only(made: Catalogue, beats: Iterable[Beat]) -> Catalogue:
    """The real catalogue with these scenes and no others, and a job to be out on that no scene is about."""
    free = {b.id: replace(b, when=ALWAYS, hush=ALWAYS) for b in beats}
    some = next(c for c in made.cards.values() if c.stages is None and not c.needs)
    return replace(made, beats=free, lines=untalked(made), cards={**made.cards, JOB: replace(some, id=JOB)})


def opened(book: Catalogue) -> Save:
    save = new(book)
    return replace(save, story=replace(save.story, opened=frozenset(s.id for s in book.stretches)))


def chosen(save: Save, **values: Value) -> Save:
    """These states, whatever their rules say."""
    fixed = {**save.story.fixed, **{StateId(k): v for k, v in values.items()}}
    return replace(save, story=replace(save.story, fixed=fixed))


def spoken(got: LookedIn) -> set[LineKey]:
    return {said.line for scene in got.scenes for said in scene.lines}


def test_en16_every_light_scene_waits_for_a_night(made: Catalogue) -> None:
    light = [b for b in made.beats.values() if isinstance(b.lands, OnVisit) and b.lands.light and not b.at_once]
    assert len(light) > 100
    book = only(made, light)
    first = look(opened(book), book, 1)
    again = look(first.save, book)
    order = [b.id for b in light]
    assert (names(first), names(again), names(look(again.save, book, 1))) == (order[:3], [], order[3:6])
    by_day = replace(opened(book), calendar=again.save.calendar)
    assert not [b.id for b in light if names(look(by_day, only(made, [b])))]


def test_en17_every_at_once_scene_comes_after_the_three_in_story_order(made: Catalogue) -> None:
    chained = [b for b in made.beats.values() if b.at_once]
    assert len(chained) > 40
    book = only(made, (*chained, *(beat(f"w{n}") for n in range(5))))
    stages = {str(b.lands.card): b.lands.stage for b in chained if isinstance(b.lands, OnStage)}
    save = opened(book)
    for b in chained:
        if isinstance(b.lands, OnStage) and b.repeats:
            save = owe(save, b.lands.card, b.lands.stage)
    assert names(look(save, book, 1, World(stages))) == ["w0", "w1", "w2", *(b.id for b in chained)]


def test_en18_a_scene_that_says_a_state_has_the_lines_of_its_value_alone(made: Catalogue) -> None:
    says = [(b, b.says) for b in made.beats.values() if b.says is not None]
    assert len(says) > 10
    for b, state in says:
        values = made.states[state].values
        assert values, b.id
        free = {v: tuple(replace(x, when=ALWAYS, hush=ALWAYS) for x in made.lines[v]) for v in values}
        book = replace(only(made, [replace(b, lands=OnVisit(False))]), lines={**untalked(made), **free})
        for value in values:
            got = look(chosen(opened(book), **{state: value}), book, 1)
            first = {x.seq: x for x in reversed(free[value])}
            assert names(got) == [b.id] and spoken(got) == {x.id for x in first.values() if x.text} != set(), (b.id, value)
        silent = look(chosen(opened(book), **{state: None}), book, 1)
        assert names(silent) == [b.id] and not spoken(silent), b.id


def _hearing(made: Catalogue) -> list[Beat]:
    """The scenes of no one card's saying whose lines read what they set."""
    return [b for b in made.beats.values() if b.says is None and _sets(made, b) & {
        name for x in made.lines.get(b.id, ()) for name in reads(x.when)}]


def _as_it_starts(made: Catalogue, b: Beat) -> tuple[Catalogue, Save, Working, set[LineKey]]:
    """A book of the one scene, a save it is opened in, and the versions as that save has them."""
    book = only(made, [replace(b, lands=OnVisit(False))])
    save = opened(book)
    work = Working(save.story, book, World(), Since(1, 1))
    return book, save, work, {x.id for x in versions(book, b.id, work.facts) if x.text}


@pytest.mark.parametrize("half", [0, 1])
def test_en18_no_scene_of_its_own_lines_hears_what_they_set(made: Catalogue, half: int) -> None:
    """The versions are those of the save as the scene starts."""
    for b in _hearing(made)[half::2]:
        book, save, _, before = _as_it_starts(made, b)
        assert spoken(look(save, book, 1)) == before, b.id


def test_en18_some_would_be_others_if_each_were_picked_as_it_is_said(made: Catalogue) -> None:
    hears = _hearing(made)
    assert len(hears) > 20
    differ = 0
    for b in hears:
        book, _, work, before = _as_it_starts(made, b)
        for x in versions(book, b.id, work.facts):
            work.put(x.sets)
        differ += before != {x.id for x in versions(book, b.id, work.facts) if x.text}
    assert differ > 0
    print(len(hears), "scenes,", differ, "of them would differ")


def _sets(made: Catalogue, b: Beat) -> set[Name]:
    return {(Fact.STATE, str(name)) for x in made.lines.get(b.id, ()) for name in x.sets}


def _out(book: Catalogue, card: CardId, *people: PersonId) -> Working:
    return Working(opened(book).story, book, World(out={p: card for p in people}), Since(1, 1))


def test_en19_every_scene_waits_for_whom_it_names_and_for_the_player(made: Catalogue) -> None:
    named = [(b, p) for b in made.beats.values() for p in (*b.waits_for, *({PLAYER} & set(b.who)))
             if p not in dict(b.leaves_out)]
    assert len(named) > 1_000 and sum(p != PLAYER for _, p in named) > 4
    book = only(made, made.beats.values())
    home, away = _out(book, JOB), {p: _out(book, JOB, p) for _, p in named}
    wrong = [(b.id, p) for b, p in named if not kept_away(book.beats[b.id], away[p]) or kept_away(book.beats[b.id], home)]
    assert not wrong
    landed = [(b, b.lands.card, p) for b, p in named if isinstance(b.lands, OnStage)]
    on = {(card, p): _out(book, card, p) for _, card, p in landed}
    assert len(landed) > 100 and not [b.id for b, card, p in landed if kept_away(book.beats[b.id], on[card, p])]


def test_en19_a_scene_that_a_later_stage_needs_does_not_wait_for_the_people_on_that_card(made: Catalogue) -> None:
    book = only(made, made.beats.values())
    needed = [(book.beats[BeatId(name)], card.id) for card in made.cards.values() for when in card.needs.values()
              for fact, name in reads(when) if fact is Fact.SEEN]
    assert len(needed) > 5
    for b, card in needed:
        everyone = tuple({*b.who, *b.waits_for, PLAYER})
        assert not kept_away(b, _out(book, card, *everyone)), (b.id, card)


def test_en20_every_build_stops_where_a_scene_lands_until_all_of_them_are_seen(made: Catalogue) -> None:
    on = {(b.lands.card, b.lands.stage) for b in made.beats.values() if isinstance(b.lands, OnStage)}
    stages = [(made.cards[c], n) for c, n in on if n < (made.cards[c].stages or 0)]
    assert len(stages) > 30
    story = opened(made).story
    for card, stage in stages:
        here = [b.id for b in landing(made, card.id, stage)]
        for count in range(len(here) + 1):
            seen = replace(story, seen={b: Since(0, 0) for b in here[:count]})
            facts = Working(seen, made, World({card.id: stage}), Since(1, 1)).facts
            assert stops(made, card, stage, facts) == (count < len(here)), (card.id, stage, count)


def _results(made: Catalogue) -> list[tuple[CardId, int, OutcomeId | None]]:
    """A finish of each card with a scene on its last stage and words of its own for it."""
    out = list[tuple[CardId, int, OutcomeId | None]]()
    for card in made.cards.values():
        if card.stages is None or not landing(made, card.id, card.stages):
            continue
        ended = next((o.id for o in card.outcomes if _always(made, f"{card.id}={o.id}")), None)
        if ended is not None or _always(made, f"{card.id}@{card.stages}"):
            out.append((card.id, card.stages, ended))
    return out


def _always(made: Catalogue, where: str) -> bool:
    return any(x.when == ALWAYS and x.hush == ALWAYS and x.text for x in made.lines.get(where, ()))


@pytest.mark.parametrize("part", range(3))
def test_en22_every_line_of_a_cards_last_stage_is_on_its_side_of_the_scenes(made: Catalogue, part: int) -> None:
    ends = _results(made)
    assert len(ends) > 30 and "push_1" in {card for card, _, _ in ends}
    late = _late(made)
    for card, stage, ended in ends[part::3]:
        scenes = landing(made, card, stage)
        book = only(made, scenes)
        got = look(owe(opened(book), card, stage, ended), book, 1, World({card: stage}))
        assert names(got) == [b.id for b in scenes], card
        assert _sides(late, got), card


def _late(made: Catalogue) -> frozenset[LineKey]:
    return frozenset(line.id for lines in made.lines.values() for line in lines if line.after_scene)


def _sides(late: frozenset[LineKey], got: LookedIn) -> bool:
    """Each line that was told is before the scenes or after the last of them, as the sheets have it. There is one at least."""
    found = [(r.after, said.line in late) for r in got.results for said in r.lines]
    return bool(found) and all(after == (names(got)[-1] if is_late else None) for after, is_late in found)


@pytest.mark.parametrize(("card", "stage", "kinds"), [("stand_wolves", 1, {None}), ("push_1", 4, {"scene"}), ("forge", 4, {None, "scene"})])
def test_en22_a_real_stage_has_its_lines_on_the_sides_the_sheets_say(made: Catalogue, card: str, stage: int, kinds: set[str | None]) -> None:
    scenes = landing(made, CardId(card), stage)
    book = only(made, scenes)
    ended = next((o for c, n, o in _results(made) if (c, n) == (card, stage)), None)
    got = look(owe(opened(book), card, stage, ended), book, 1, World({card: stage}))
    assert scenes and names(got) == [b.id for b in scenes] and _sides(_late(made), got)
    assert {None if r.after is None else "scene" for r in got.results if r.lines} == kinds


@pytest.mark.parametrize(("part", "least"), [(0, 7), (1, 7), (2, 6)])
def test_en26_no_opener_comes_twice_running_in_any_stretch(made: Catalogue, part: int, least: int) -> None:
    """With only last time's holding there is none (ruling 310). Most stretches have another: `least` of each part, over half in all. No question is asked: it has no
    part in this."""
    free = tuple(replace(x, hush=ALWAYS) for x in made.lines[Slot.RETURN])
    book, turns = replace(made, lines={**untalked(made), Slot.RETURN: free}, questions={}), 0
    for stretch in part_of(made, part):
        save, openers = at(made, stretch.order), list[LineKey | None]()
        for _ in range(3):
            back = look(save, book, days=14)
            openers.append(back.save.story.last_return)
            save = look(back.save, book, days=1).save
        if stretch.id == OPENING:
            assert openers == [None] * 3, "it has no `return` line"
            continue
        assert openers[0] is not None and openers[0] != openers[1] != openers[2], (stretch.id, openers)
        turns += openers[1] is not None
    assert turns >= least
