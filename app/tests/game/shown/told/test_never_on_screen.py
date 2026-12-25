"""A line is said once it has been on screen, and not before (ruling 572a). Each save here is one the game makes by its own visits:
the page says what it has shown with `look`, or says nothing."""
import json
from dataclasses import replace

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, PersonId, PlaceId, StateId
from ashfall_app.design.records import Screen, Slot
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, look, recorded, view, visit
from ashfall_app.game.page import Look, Page
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.engine.core.ids import CardId, LineKey
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.story.small import flag, line, state

MAY = StateId("may")
SMALL = book(job("stroll", 0, doer=ByCrew(PersonTarget(PLAYER)), stages=1))
MADE = replace(SMALL, states={**SMALL.states, MAY: state("may")},
               screens=(Screen("screen", "season_card", ALWAYS, {}), Screen("pages", "town", ALWAYS, {"name": "the town"})),
               people={PersonId("ann"): (Case(ALWAYS, True),)},
               lines={"stroll@1": (line("s1", "stroll@1"),), Slot.RAID: (line("raid", Slot.RAID),),
                      Slot.CHATTER: (line("chat", Slot.CHATTER, when=flag("may"), who="ann"),),
                      Slot.NAG: (line("nag", Slot.NAG, when=flag("may")),)})
LATER = 2 * HOUR + 60


def may(save: Save, holds: bool) -> Save:
    return replace(save, story=replace(save.story, states={**save.story.states, MAY: holds}))


def first() -> Save:
    """A visit that tells the chatter and the nag, to a player who has met nobody."""
    return visit(may(replace(start(MADE), page=Page()), True), MADE, HOUR, True).save


def talk(save: Save) -> list[str]:
    return [str(x.line) for x in view(save, MADE).talk]


def raid_news(save: Save, catalogue: Catalogue = MADE) -> list[str]:
    return [str(x.line) for e in view(save, catalogue).ended if e.card is None for x in e.lines]


def shown(save: Save) -> Save:
    return look(save, MADE, save.economy.time, Look(), frozenset(), frozenset(x.line for x in (*view(save, MADE).talk, *(x for e in view(save, MADE).ended if e.card is None for x in e.lines))))


def next_visit(save: Save, at: int = LATER) -> Save:
    return visit(save, MADE, at, True).save


def test_talk_that_was_on_screen_is_said_for_good() -> None:
    save = next_visit(shown(first()))
    assert talk(save) == [] and {"chat", "nag"} <= save.story.said


def test_talk_that_was_never_on_screen_can_be_picked_again() -> None:
    once = first()
    assert talk(once) == ["nag", "chat"]
    assert talk(next_visit(once)) == ["nag", "chat"]


def test_it_goes_with_its_visit_where_its_when_holds_no_longer() -> None:
    save = next_visit(may(first(), False))
    assert talk(save) == [] and not {"chat", "nag"} & save.story.said
    assert talk(next_visit(may(save, True), 2 * LATER)) == ["nag", "chat"]


def test_a_look_in_the_same_visit_puts_nothing_away() -> None:
    save = visit(first(), MADE, HOUR + 60, False).save
    assert talk(save) == ["nag", "chat"] and {"chat", "nag"} <= save.story.said


def test_a_line_that_was_never_on_screen_meets_nobody() -> None:
    assert "ann" not in next_visit(may(first(), False)).page.looked.people
    assert "ann" in next_visit(may(shown(first()), False)).page.looked.people


def finished() -> Save:
    """After the opening, a card done by a tap, with its one line."""
    save = visit(may(start(MADE), False), MADE, HOUR, True).save
    got = act(save, MADE, HOUR, Send(CardId("stroll"), ()), save.actions)
    assert isinstance(got, Done)
    return got.save


def raided(save: Save, at: int = LATER) -> Save:
    """A visit that has a raid to tell of."""
    raids = replace(save.economy.raids, untold=((PlaceId("yard"), None, 1),))
    return next_visit(replace(save, economy=replace(save.economy, raids=raids)), at)


def untold(save: Save) -> int:
    return len(save.economy.raids.untold)


def test_a_raid_waits_to_be_told_until_its_line_has_been_on_screen_however_many_visits_that_takes() -> None:
    save = next_visit(next_visit(raided(may(start(MADE), False)), 2 * LATER), 3 * LATER)
    assert (talk(save), raid_news(save)) == ([], ["raid"]) and untold(save) == 1 and save.story.raid_turns == {}
    heard = shown(save)
    assert untold(heard) == 0 and heard.story.raid_turns == {"raid": 1}
    assert shown(heard).story.raid_turns == {"raid": 1}
    assert raid_news(next_visit(heard, 4 * LATER)) == []


def test_a_raid_that_came_after_its_line_was_picked_waits_for_the_next() -> None:
    save = raided(may(start(MADE), False))
    again = replace(save.economy.raids, untold=save.economy.raids.untold * 2)
    assert untold(shown(replace(save, economy=replace(save.economy, raids=again)))) == 1


def test_only_one_raid_line_waits_to_be_heard() -> None:
    lines = (line("raid", Slot.RAID, when=flag("may")), line("other", Slot.RAID, 2))
    two = replace(MADE, lines={**MADE.lines, Slot.RAID: lines, Slot.CHATTER: (), Slot.NAG: ()})
    raids = replace(start(MADE).economy.raids, untold=((PlaceId("yard"), None, 1),))
    save = may(start(two), True)
    save = visit(replace(save, economy=replace(save.economy, raids=raids)), two, LATER, True).save
    assert raid_news(save, two) == ["raid"]
    none_holds = replace(two, lines={**two.lines, Slot.RAID: lines[:1]})
    assert raid_news(visit(may(save, False), none_holds, 2 * LATER, True).save, two) == ["raid"]
    save = visit(may(save, False), two, 2 * LATER, True).save
    assert raid_news(save, two) == ["other"]
    assert save.page.unheard == {"other"} and [str(x) for x in save.page.unkept] == ["other"]


def words(save: Save) -> list[tuple[str, bool]]:
    """Of the finished cards, and whether the page still owes them."""
    return [(str(x.line), e.unheard) for e in view(save, MADE).ended if e.card is not None for x in e.lines]


def seen(save: Save, *lines: str) -> tuple[Save, list[tuple[str, int]]]:
    """The page has shown `lines`: what then goes into "What happened", and of which day."""
    after, kept = recorded(look(save, MADE, save.economy.time, Look(), frozenset(), frozenset(LineKey(x) for x in lines)), MADE)
    return after, [(str(x.line.line), x.day) for x in kept]


def test_a_finished_cards_words_are_kept_until_they_have_been_on_screen() -> None:
    save = next_visit(next_visit(finished()), 2 * LATER)
    assert words(save) == [("s1", True)]
    assert words(next_visit(seen(save, "s1")[0], 3 * LATER)) == []


def test_a_raid_line_not_yet_heard_is_said_again_by_each_visit_and_never_twice() -> None:
    save = next_visit(may(raided(may(start(MADE), False)), True), 2 * LATER)
    again = raided(save, 3 * LATER)
    assert (talk(save), raid_news(save)) == (talk(again), raid_news(again)) == (["nag", "chat"], ["raid"])
    after = next_visit(shown(save), 3 * LATER)
    assert talk(after) == raid_news(after) == []


def test_a_town_nobody_reads_for_60_visits_holds_each_line_once() -> None:
    save = finished()
    for n in range(1, 61):
        save = raided(may(save, True), n * LATER)
    assert words(save) == [("s1", True)] and (talk(save), raid_news(save)) == (["nag", "chat"], ["raid"])
    assert len(save.page.unkept) == 4 and len(save.page.unheard) == 2 and len(save.page.unseen) == 2


def test_only_what_has_been_on_screen_happened() -> None:
    save = first()
    assert save.page.days == () and recorded(save, MADE)[1] == ()
    after, kept = seen(save, "chat")
    assert [x for x, _ in kept] == ["chat"] and after.page.days != ()
    assert seen(after, "chat")[1] == []
    assert seen(next_visit(may(after, False)), "nag")[1] == []


def test_a_line_seen_days_later_is_of_the_day_it_was_told() -> None:
    save = finished()
    told_on = view(save, MADE).ended[0].lines[0].line
    day = save.page.last.ended[0].result.lines[0].dawn
    later = next_visit(save, 100 * HOUR)
    assert later.calendar.days > day
    assert seen(later, told_on)[1] == [("s1", day)]


def test_a_save_from_before_this_loads_with_nothing_lost() -> None:
    save = first()
    old = json.loads(encode(save))
    del old["page"]["unseen"], old["story"]["raid_turns"], old["story"]["raid_waits"]
    loaded = decode(json.dumps(old))
    assert loaded == replace(save, page=replace(save.page, unseen=frozenset()))
    assert talk(loaded) == ["nag", "chat"]
