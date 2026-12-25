"""What a line of talk with words sets, is set once it has been on screen, and the lines a left question brings are kept until they
have been (ruling 577). Each save here is one the game makes by its own visits."""
from dataclasses import replace

from ashfall_app.design.cards import AddTo
from ashfall_app.design.conditions import ALWAYS, Not
from ashfall_app.design.effects import On
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import Screen, Slot, StateKind
from ashfall_app.engine.core.ids import LineKey, OfferId, StoreId
from ashfall_app.game.api import look, view, visit
from ashfall_app.game.page import Look, Page
from ashfall_app.game.save import Save
from tests.economy.small import HOUR, rate
from tests.game.joined import book, start
from tests.story.questions.asking import left, question
from tests.story.small import flag, line, sets, state

LATER = 2 * HOUR + 60
COAT_ON = line("on", Slot.CHATTER, sets=sets(hung=True), when=Not(flag("late")))
COAT_OFF = line("off", Slot.CHATTER, seq=2, when=flag("hung"))
HUSH = replace(line("quiet", Slot.CHATTER, seq=3, sets=sets(quiet=True)), text="")
TALLY = line("tally", Slot.NAG, sets={StateId("count"): AddTo(1)})
STATES = (state("hung"), state("quiet"), state("noted", rule=flag("hung"), fixed=flag("hung")), state("count", StateKind.COUNT),
          state("q", StateKind.CHOICE), state("late"))
SMALL = book(states=STATES, lines=(COAT_ON, COAT_OFF, HUSH, TALLY))
MADE = replace(SMALL, screens=(Screen("screen", "season_card", ALWAYS, {}), Screen("pages", "town", ALWAYS, {"name": "the town"})),
               effects={**SMALL.effects, "coat": rate("coat", On.STORE, "fat", 100, when=flag("hung"))})


def first() -> Save:
    return visit(replace(start(MADE), page=Page()), MADE, HOUR, True).save


def talk(save: Save) -> list[str]:
    return [str(x.line) for x in view(save, MADE).talk]


def shown(save: Save, *lines: str, at: int = HOUR) -> Save:
    return look(save, MADE, at, Look(), frozenset(), frozenset(LineKey(x) for x in lines or talk(save)))


def next_visit(save: Save, at: int = LATER) -> Save:
    return visit(save, MADE, at, True).save


def has(save: Save, name: str) -> object:
    return save.story.states.get(StateId(name))


def fat(save: Save, at: int) -> int:
    held = save.economy.stores.get(StoreId("fat"))
    return 0 if held is None else held.start_value + held.rate * (at - held.start)


def test_what_a_line_with_words_sets_waits_for_the_screen() -> None:
    save = first()
    assert talk(save) == ["tally", "on"] and has(save, "hung") is None and has(save, "count") is None
    after = shown(save)
    assert has(after, "hung") is True and has(after, "count") == 1


def test_a_line_without_words_sets_at_the_pick() -> None:
    assert has(first(), "quiet") is True


def test_the_second_line_cannot_come_before_the_first_has_been_on_screen() -> None:
    again = next_visit(first())
    assert talk(again) == ["tally", "on"] and has(again, "hung") is None
    assert talk(next_visit(shown(again, at=LATER), 2 * LATER))[0] == "off"


def test_a_new_state_settles_and_the_economy_reads_it_from_then_on() -> None:
    save = first()
    after = shown(save, at=HOUR + 1800)
    assert StateId("noted") in after.story.fixed
    assert after.economy.time == HOUR + 1800 and fat(after, HOUR + 1800) == fat(save, HOUR + 1800)
    assert fat(next_visit(after), LATER) > fat(next_visit(save), LATER)


def test_two_devices_set_it_once() -> None:
    once = shown(first())
    assert shown(once, "on", "tally", at=HOUR + 60) == once and has(once, "count") == 1


def test_a_report_after_the_next_visit_of_a_line_that_went_with_its_own_sets_nothing() -> None:
    save = first()
    save = next_visit(replace(save, story=replace(save.story, states={**save.story.states, StateId("late"): True})))
    assert talk(save) == ["tally"]
    after = shown(save, "on", at=LATER)
    assert has(after, "hung") is None and "on" not in after.story.said


def test_a_line_whose_state_an_older_save_has_already_does_no_harm() -> None:
    save = first()
    old = replace(save, story=replace(save.story, states={**save.story.states, StateId("hung"): True}))
    assert has(shown(old, "on"), "hung") is True


GONE = question("q", gone_past=left(soon=True))
ASKS = replace(MADE, questions={GONE.id: GONE}, lines={
    "q=left": (line("gone1", "q=left"), line("gone2", "q=left", seq=2)),
    Slot.CHATTER: (line("chat", Slot.CHATTER),)})


def passed() -> Save:
    """The question has been on screen, and the next visit goes past it."""
    save = visit(replace(start(ASKS), page=Page()), ASKS, HOUR, True).save
    save = look(save, ASKS, HOUR, Look(questions=frozenset({OfferId("q")})), frozenset())
    return visit(save, ASKS, LATER, True).save


def told(save: Save) -> list[str]:
    return [str(x.line) for x in view(save, ASKS).talk]


def test_what_a_left_question_brings_is_kept_until_it_has_been_on_screen() -> None:
    save = passed()
    assert has(save, "q") == "left" and told(save) == ["gone1", "gone2", "chat"]
    later = visit(visit(save, ASKS, 2 * LATER, True).save, ASKS, 3 * LATER, True).save
    assert told(later) == ["gone1", "gone2", "chat"]
    seen = look(later, ASKS, 3 * LATER, Look(), frozenset(), frozenset({LineKey("gone1"), LineKey("gone2")}))
    assert told(visit(seen, ASKS, 4 * LATER, True).save) == ["chat"]
