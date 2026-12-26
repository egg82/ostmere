"""The same rules on the real catalogue, by id only."""
from dataclasses import replace
from time import perf_counter

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.evaluate import reads
from ashfall_app.design.ids import OPENING, BeatId, StateId
from ashfall_app.design.records import OnVisit, Slot, Stretch
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.calendar import Asks, since
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.visits import visit
from ashfall_app.story.state import HANDED, Finish, Since
from ashfall_app.story.steps import card_done
from tests.economy.nights.test_raids import HUNG, nights
from tests.economy.towns import facts_of, holding
from tests.game.past_opening import past_opening
from tests.story.small import World, look, names, new


PARTS = 3


def part_of(made: Catalogue, part: int) -> tuple[Stretch, ...]:
    """Every stretch is in one of the PARTS, so that a test which plays them all stays under the time gate."""
    return made.stretches[part::PARTS]


def at(made: Catalogue, order: int) -> Save:
    """A save with every scene of the stretches before that one seen, and those stretches opened."""
    save = past_opening(new(made), made) if order else new(made)
    before = {s.id for s in made.stretches if s.order < order}
    then = save.story.since[HANDED if order else "start"]
    return replace(save, story=replace(save.story, opened=frozenset({made.stretches[order].id, *before}),
                                       seen={b.id: then for b in made.beats.values() if b.stretch in before}))


def test_the_first_visit_plays_something_of_the_first_stretch(made: Catalogue) -> None:
    """The opening's own scenes play as its cards and needs go. The next stretch has the first that a visit brings."""
    for save, stretch in ((new(made), OPENING), (past_opening(new(made), made), made.stretches[1].id)):
        got = look(save, made, world=World({"walk_edge": 1}))
        assert {made.beats[s.beat].stretch for s in got.scenes} <= {stretch}
        assert bool(names(got)) == any(isinstance(b.lands, OnVisit) for b in made.beats.values() if b.stretch == stretch)


@pytest.mark.parametrize(("days", "most", "part", "plays"), [(1, 3, 0, 12), (1, 3, 1, 11), (1, 3, 2, 8), (14, 1, 0, 9), (14, 1, 1, 7), (14, 1, 2, 5)])
def test_every_stretch_picks_within_the_limit_and_a_return_plays_one(made: Catalogue, days: int, most: int, part: int, plays: int) -> None:
    """`plays` is the least of each part: 31 in all a day on, and 21 after two weeks."""
    played, spoken = 0, {x.stretch for x in made.lines[Slot.RETURN] if x.text}
    wordless = {x.stretch for x in made.lines[Slot.RETURN]} - spoken
    assert len(wordless) == 1, "the close alone hushes even what is waiting"
    assert {s.id for s in made.stretches} - spoken - wordless == {OPENING}, "the one stretch with no `return` line"
    for stretch in part_of(made, part):
        save = at(made, stretch.order)
        began = perf_counter()
        got = look(save, made, days=days)
        took = perf_counter() - began
        limited = [s.beat for s in got.scenes if not made.beats[s.beat].at_once]
        print(stretch.id, days, len(got.scenes), [x.line for x in got.home], f"{took:.3f} s")
        assert len(limited) <= most
        assert bool(got.home) == (days == 14 and stretch.id in spoken)
        played += len(got.scenes)
    assert played >= plays


def test_en12_a_hush_of_any_stretch_silences_all_daily_talk_and_the_older_scenes(made: Catalogue) -> None:
    hushes = {s.id: s.hushes for s in made.states.values() if s.hushes is not None}
    order = {s.id: s.order for s in made.stretches}
    assert len(hushes) > 5
    talk = [x for slot in Slot if slot not in (Slot.GOAL, Slot.RAID) for x in made.lines.get(slot, ())
            if slot is not Slot.RETURN or x.seq != 3]
    assert len(talk) > 500
    for state, at in hushes.items():
        name = (Fact.STATE, str(state))
        assert not [x.id for x in talk if name not in set(reads(x.hush))]
        assert {b.id for b in made.beats.values() if name in set(reads(b.hush))} == {
            b.id for b in made.beats.values() if order[b.stretch] < order[at]}


def test_a_raid_that_took_a_pelt_is_spoken_of_once(made: Catalogue) -> None:
    line = LineKey("chatter.316")
    robbed = nights(made, holding(meat=20, pelts=2), 4, HUNG)[-1]
    save = at(made, next(s.order for s in made.stretches if s.id == "i-4"))
    others = frozenset(x.id for mine in made.line_versions[Slot.CHATTER] for x in mine) - {line}
    story = replace(save.story, said=others, states={**save.story.states, **{StateId(k): v for k, v in (("cellar_for", "cold"), ("family_sleeps", "hut"))}},
                    seen={**save.story.seen, BeatId("B12"): since(save.calendar)})
    economy = replace(save.economy, tallies={**save.economy.tallies, **robbed.tallies},
                      cards={**save.economy.cards, CardId("hut_pelts"): CardState(stage=1)})
    assert robbed.raids.untold == ()
    first = visit(replace(save, story=story, economy=economy), made, save.calendar.last_seen + 7200, Asks.OPENS, Seam())
    second = visit(first.save, made, first.save.calendar.last_seen + 7200, Asks.OPENS, Seam())
    third = visit(second.save, made, second.save.calendar.last_seen + 7200, Asks.OPENS, Seam())
    assert first.scenes and not second.scenes
    assert third.began and [line in {x.line for x in got.lines} for got in (first, second, third)] == [False, True, False]


@pytest.mark.parametrize(("spacing", "lamps"), [("every", (4, 4, 4)), ("second", (2, 2, 2)), ("third", (2, 1, 1))])
def test_each_stretch_of_road_leaves_its_lamps_standing(made: Catalogue, spacing: str, lamps: tuple[int, ...]) -> None:
    """724: what the road's count adds up is set as each stretch is finished."""
    story, facts, left = new(made).story, facts_of(made, {}), {(Fact.STATE, "spacing"): spacing}
    for n, standing in enumerate(lamps, 1):
        card = made.cards[CardId(f"road_{n}")]
        assert card.stages is not None
        story = card_done(story, made, facts, Finish(card.id, card.stages, None, 0), Since(1, 1), left).story
        assert story.states[StateId(f"lamps_{n}")] == standing
