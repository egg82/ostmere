"""Chatter, nags, journal pages, screen notes and raid lines (EN12, EN68, EN72, EN80)."""
from collections import Counter
from dataclasses import replace

import pytest
import sheet_model

from ashfall_app.design.catalogue import Catalogue, Sum
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Join, Not, Op
from ashfall_app.design.ids import PlaceId, StateId, StretchId, SumId
from ashfall_app.design.records import Blank, Line, Slot, StateDef, StateKind
from ashfall_app.design.sum_language import Count
from ashfall_app.economy.steps import RaidsTold
from ashfall_app.engine.core.ids import LineKey, StoreId
from ashfall_app.game.calendar import Asks
from ashfall_app.game.known import Seam
from ashfall_app.game.page import Page
from ashfall_app.game.save import Save
from ashfall_app.game.visits import LookedIn
from ashfall_app.story.state import Said
from ashfall_app.story.steps import raid_heard
from tests.design.design_sheets import SHEETS, loaded
from tests.story import reader_visits
from tests.story.small import ONE_ID, TWO_ID, World, beat, card, catalogue, flag, line, look, new, owe, sets, sit, state, with_states


def chat(name: str, seq: int = 1, when: Condition = ALWAYS, at: StretchId = ONE_ID) -> Line:
    return line(name, Slot.CHATTER, seq, when, "ann", at)


def nag(name: str, seq: int = 1) -> Line:
    return line(name, Slot.NAG, seq)


def said(got: LookedIn) -> list[str]:
    return [x.line for x in got.lines]


def two_stretches(*lines: Line, states: tuple[StateDef, ...] = (), act: int = 1) -> Catalogue:
    made = catalogue(lines=lines, states=states, second_opens=flag("on"))
    return replace(made, stretches=(made.stretches[0], replace(made.stretches[1], act=act)))


def visits(made: Catalogue, save: Save, many: int) -> list[list[str]]:
    out = list[list[str]]()
    for _ in range(many):
        got = look(save, made, 1)
        save = got.save
        out.append(said(got))
    return out


def test_en72_a_visit_has_two_chatter_lines_and_one_nag_the_latest_stretch_first_and_each_once() -> None:
    made = two_stretches(chat("old.1"), chat("old.2", 2), chat("new.1", at=TWO_ID), nag("nag.1"), nag("nag.2", 2))
    assert visits(made, with_states(new(made), on=True), 3) == [["nag.1", "new.1", "old.1"], ["nag.2", "old.2"], []]


def test_en72_a_visit_leaves_a_chatter_line_for_the_next_unless_it_has_no_scene_and_it_is_the_last() -> None:
    def said(ready: int) -> list[int]:
        """How many each of three visits says, the first of them with a scene."""
        made = catalogue((beat("one"),), lines=tuple(chat(f"c.{n}", n) for n in range(1, ready + 1)))
        return [len(lines) for lines in visits(made, new(made), 3)]
    assert [said(n) for n in (1, 2, 3, 4)] == [[0, 1, 0], [1, 1, 0], [2, 1, 0], [2, 1, 1]]


def test_en72_a_line_without_words_is_not_counted_and_sets_beside_a_scene() -> None:
    made = catalogue((beat("one"),), lines=(replace(line("quiet", Slot.CHATTER, sets=sets(on=True)), text=""), chat("c.1", 2), chat("c.2", 3)), states=(state("on"),))
    got = look(new(made), made, 1)
    assert said(got) == ["c.1"] and got.save.story.states[StateId("on")] is True


def test_en71_once_one_version_of_a_line_is_said_no_other_plays() -> None:
    made = catalogue(lines=(chat("first", when=flag("on")), chat("second")), states=(state("on"),))
    save = look(with_states(new(made), on=False), made, 1).save
    assert save.story.said == {"second"}
    assert said(look(with_states(save, on=True), made, 1)) == []


def test_en72_an_acts_chatter_stops_when_the_next_act_opens_and_its_journal_does_not() -> None:
    made = two_stretches(chat("old"), chat("new", at=TWO_ID), line("page", Slot.JOURNAL), act=2)
    got = look(with_states(new(made), on=True), made, 1)
    assert said(got) == ["new"] and [x.line for x in got.save.story.journal] == ["page"]


def test_en12_a_hushed_line_plays_later() -> None:
    made = two_stretches(chat("old"), states=(replace(state("mourning"), hushes=TWO_ID),))
    held = look(with_states(new(made), mourning=True), made, 1)
    assert said(held) == [] and said(look(with_states(held.save, mourning=False), made, 1)) == ["old"]


def test_en72_a_journal_page_and_a_note_are_written_once_as_each_becomes_true() -> None:
    lines = (line("page", Slot.JOURNAL, when=flag("on")), replace(line("page.n", Slot.JOURNAL), text=""),
             line("note", Slot.SCREEN, when=flag("on")), line("next", Slot.JOURNAL, 2, when=flag("later")))
    made = catalogue(lines=lines, states=(state("on"), state("later")))
    before = look(new(made), made, 1)
    assert (before.save.story.journal, before.notes) == ((), ())
    due = look(with_states(before.save, on=True), made, 1)
    assert [x.line for x in due.save.story.journal] == ["page"] and [x.line for x in due.notes] == ["note"] and said(due) == []
    after = look(due.save, made, 1)
    assert (after.save.story.journal, after.notes) == (due.save.story.journal, ())
    more = look(with_states(after.save, later=True), made, 1)
    assert [x.line for x in more.save.story.journal] == ["page", "next"]


def test_en72_a_page_and_a_note_that_come_true_while_the_page_is_open_are_written_then() -> None:
    lines = (line("page", Slot.JOURNAL), line("note", Slot.SCREEN), chat("talk"), nag("nag"))
    made = catalogue((beat("b", stage=("hut", 1)),), lines, (card("hut"),))
    save = look(new(made), made, 1).save
    save = replace(save, story=replace(save.story, said=frozenset(), journal=()))
    got = sit(owe(save, "hut"), made, World({"hut": 1}))
    assert not got.began and said(got) == []
    assert [x.line for x in got.save.story.journal] == ["page"] and [x.line for x in got.notes] == ["note"]


def counted() -> Catalogue:
    made = catalogue(lines=(replace(line("page", Slot.JOURNAL), text="We have {n}.",
                                    blanks={"n": Blank((Case(ALWAYS, SumId("it")),), "")}),),
                     states=(state("sacks", StateKind.COUNT),))
    body = Count("sacks")
    return replace(made, sums={SumId("it"): Sum(SumId("it"), body)})


def test_en80_a_page_keeps_the_number_it_was_written_with() -> None:
    made = counted()
    save = look(with_states(new(made), sacks=3), made, 1).save
    later = look(with_states(save, sacks=7), made, 1).save
    assert [x.text for x in later.story.journal] == ["We have three."]


@pytest.mark.parametrize("slot", (Slot.JOURNAL, Slot.SCREEN, Slot.CHATTER, Slot.NAG))
def test_a_line_waits_for_a_number_that_nobody_knows_yet_and_no_other_version_takes_its_place(slot: Slot) -> None:
    """Ruling 428."""
    known = counted()
    page = replace(known.lines[Slot.JOURNAL][0], where=slot, blanks={"n": Blank((Case(flag("told"), SumId("it")),), "")})
    made = replace(known, lines={slot: (page, replace(page, id=LineKey("page.other"), text="We have some.", blanks={}))})

    def told(got: LookedIn) -> list[str]:
        return [x.text for x in (*got.lines, *got.notes, *got.save.story.journal)]

    waits = look(with_states(new(made), sacks=3, told=False), made, 1)
    assert told(waits) == [] and not waits.save.story.said
    assert told(look(with_states(waits.save, told=True), made, 1)) == [f"We have {'3' if slot is Slot.SCREEN else 'three'}."]


def test_a_line_with_no_words_does_what_it_sets_once_and_is_never_shown() -> None:
    """Ruling 427. One that sets nothing isn't said at all, so the real line can still come."""
    quiet = replace(line("page.asked", Slot.JOURNAL, when=flag("on")), text="", sets=sets(form="asked"))
    never = replace(line("other.n", Slot.JOURNAL, 2), text="")
    made = catalogue(lines=(quiet, replace(quiet, id=LineKey("page.b"), when=ALWAYS, text="Later."), never),
                     states=(state("on"), state("form", StateKind.CHOICE)))
    got = look(with_states(new(made), on=True), made, 1)
    assert got.save.story.states[StateId("form")] == "asked"
    assert (got.lines, got.notes, got.save.story.journal, got.save.story.said) == ((), (), (), {quiet.id})
    later = look(with_states(got.save, on=False, form="changed"), made, 1).save.story
    assert later.states[StateId("form")] == "changed" and later.journal == ()


def test_every_real_line_with_no_words_that_sets_something_sets_it(made: Catalogue) -> None:
    quiet = [x for x in made.lines[Slot.JOURNAL] if not x.text and x.sets]
    assert len(quiet) >= 11 and any("strip_form" in x.sets for x in quiet)
    for one in quiet:
        alone = catalogue(lines=(replace(one, when=ALWAYS, hush=ALWAYS, stretch=ONE_ID),), states=tuple(state(s) for s in one.sets))
        assert set(one.sets) <= set(look(new(alone), alone, 1).save.story.states)


def raided(save: Save, *places: str) -> Save:
    untold = tuple((PlaceId(p), StoreId("wood"), 3) for p in places)
    return replace(save, economy=replace(save.economy, raids=replace(save.economy.raids, untold=untold)))


def test_en68_one_line_of_the_latest_stretch_that_holds_tells_every_raid() -> None:
    lines = (line("old", Slot.RAID), line("new", Slot.RAID, 2, when=flag("late"), at=TWO_ID))
    made = catalogue(lines=lines, states=(state("late"),), second_opens=flag("on"))
    save = with_states(new(made), on=True, late=False)
    assert said(look(raided(save, "road"), made, 2)) == ["old"]
    assert said(look(raided(with_states(save, late=True), "road", "gate"), made, 2)) == ["new"]
    assert said(look(with_states(save, late=True), made, 2)) == []


@pytest.mark.parametrize(("places", "told"), [(("food", "wood"), 1), (("town", "town", "food"), 2), (("town", "town"), 2), (("food", "town"), 1)])
def test_a_line_tells_one_raid_on_the_road_or_all_that_came_to_the_gate_before_it(places: tuple[str, ...], told: int) -> None:
    made = catalogue(lines=(line("any", Slot.RAID),))
    waits = look(raided(new(made), *places), made, 2).save.story.raid_waits
    assert waits is not None and waits.raids == told


def test_the_raid_lines_of_the_latest_stretch_that_holds_take_turns() -> None:
    lines = (line("old", Slot.RAID), line("new.1", Slot.RAID, 2, at=TWO_ID), line("new.2", Slot.RAID, 3, when=flag("late"), at=TWO_ID),
             line("new.3", Slot.RAID, 4, at=TWO_ID))
    made = catalogue(lines=lines, states=(state("late"),), second_opens=flag("on"))
    save, told = with_states(new(made), on=True, late=False), list[str]()
    for late in (False, False, False, True, True, True, True):
        got = look(raided(with_states(save, late=late), "road"), made, 2)
        save = replace(got.save, story=raid_heard(got.save.story, frozenset(x.line for x in got.lines))[0])
        told += said(got)
    assert told == ["new.1", "new.3", "new.1", "new.2", "new.2", "new.3", "new.1"]


def took(place: str, op: Op = Op.IS) -> Condition:
    return Atom(Fact.STATE, "raid_took", op, place)


def test_only_a_line_that_names_the_larder_or_the_yard_tells_of_a_raid_there() -> None:
    """Every other speaks of a cart, also one that says it is not the larder's, and one that comes before it in the same place."""
    lines = (line("cart", Slot.RAID), line("yard", Slot.RAID, 1, Join(True, (flag("late"), took("town")))),
             line("no.larder", Slot.RAID, 2, Not(took("larder")), at=TWO_ID), line("not.larder", Slot.RAID, 3, took("larder", Op.IS_NOT), at=TWO_ID),
             line("larder", Slot.RAID, 4, Join(False, (took("larder"), took("food")))))
    made = catalogue(lines=lines, states=(state("late"), state("raid_took", StateKind.CHOICE)), second_opens=flag("on"))
    save = with_states(new(made), on=True, late=True)
    assert [said(look(raided(with_states(save, raid_took=place), place), made, 2)) for place in ("town", "larder", "food")] == [
        ["yard"], ["larder"], ["no.larder"]]


def test_a_raid_that_no_line_tells_of_is_let_go_and_the_next_is_told() -> None:
    made = catalogue(lines=(line("cart", Slot.RAID),), states=(state("raid_took", StateKind.CHOICE),))
    save, asked = raided(with_states(new(made), raid_took="larder"), "larder", "food"), World()
    assert said(look(save, made, 1, asked)) == [] and RaidsTold(1) in asked.applied
    asked = World()
    assert said(look(raided(with_states(new(made), raid_took="food"), "food"), made, 1, asked)) == ["cart"]
    assert not any(isinstance(change, RaidsTold) for change in asked.applied)


STRETCHES = tuple(sorted(p.parent.name for p in SHEETS.glob("*/stretch.json")))


@pytest.mark.parametrize("stretch", ("i-4", "ii-4", "iii-5", "v-5"))
def test_en72_over_the_readers_visits_nobody_hears_a_line_twice_or_too_many(made: Catalogue, stretch: str,
                                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader's players, with what the game has said carried from each visit to the next."""
    assert stretch in STRETCHES
    once = {x.id: (x.stretch, x.seq, x.where) for where in (Slot.CHATTER, Slot.NAG, Slot.JOURNAL, Slot.SCREEN)
            for x in made.lines[where]}
    heard, journal = frozenset[LineKey](), tuple[Said, ...]()
    told: list[list[LineKey]] = []
    game = reader_visits.visit

    def carried(save: Save, book: Catalogue, now: int, asks: Asks, seam: Seam) -> LookedIn:
        nonlocal heard, journal
        story = replace(save.story, said=(save.story.said - once.keys()) | heard, journal=journal)
        got = game(replace(save, story=story, page=Page()), book, now, asks, seam)
        heard, pages = got.save.story.said & once.keys(), got.save.story.journal[len(journal):]
        journal = got.save.story.journal
        told.append([x.line for x in (*got.lines, *got.notes, *pages) if x.line in once])
        return got

    monkeypatch.setattr(reader_visits, "visit", carried)
    sheets = sheet_model.played([*loaded()])
    upto = next(n for n, s in enumerate(sheets, 1) if s.id == stretch)
    reader_visits.compare(made, sheets[:upto], 1)
    all_told = [once[x] for visit_told in told for x in visit_told]
    assert not [x for x, n in Counter(all_told).items() if n > 1]
    for visit_told in told:
        slots = Counter(once[x][2] for x in visit_told)
        assert slots[Slot.CHATTER] <= 2 and slots[Slot.NAG] <= 1, slots
    assert {Slot.CHATTER, Slot.JOURNAL} <= {x[2] for x in all_told}


@pytest.mark.parametrize(("slot", "zero", "says"), (
    (Slot.CHATTER, "", False), (Slot.NAG, "", False), (Slot.CHATTER, "none", True), (Slot.NAG, "none", True), (Slot.JOURNAL, "", True)))
def test_daily_talk_that_would_count_nothing_waits_and_is_not_used_up(slot: Slot, zero: str, says: bool) -> None:
    """Ruling 615."""
    known = counted()
    counts = replace(known.lines[Slot.JOURNAL][0], where=slot, blanks={"n": Blank((Case(ALWAYS, SumId("it")),), "", zero)})
    made = replace(known, lines={slot: (counts,)})

    def told(got: LookedIn) -> int:
        return len((*got.lines, *got.save.story.journal))

    none = look(with_states(new(made), sacks=0, told=True), made, 1)
    assert told(none) == int(says) and bool(none.save.story.said or none.save.story.journal) == says
    assert told(look(with_states(new(made), sacks=3, told=True), made, 1)) == 1
    if not says:
        assert told(look(with_states(none.save, sacks=3), made, 1)) == 1
