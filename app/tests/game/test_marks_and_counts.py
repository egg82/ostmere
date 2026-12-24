"""EN9, EN78, EN84 and what a reload shows again: each scenario is one save, one move and one read, through the save's text."""
from collections.abc import Callable, Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, PersonId, PlaceId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.arcana import gained, keep_level
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ashfall_app.game.actions import Action, GiveAnswer, SceneShown, Send
from ashfall_app.game.api import look
from ashfall_app.game.counts import Claim, claim, counted
from ashfall_app.game.page import CardLook, LastVisit, Look, looked, told
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.fixed import fix
from ashfall_app.story.state import Said, Story
from tests.game.late_save import small_save
from tests.story.small import catalogue as made_catalogue

ANSWER = GiveAnswer(OfferId("o_1"), AnswerId("room"))
OTHER = GiveAnswer(OfferId("o_1"), AnswerId("barn"))


def reload(save: Save) -> Save:
    return decode(encode(save))


def seen(save: Save, sent: Look, dismissed: frozenset[LineKey] = frozenset()) -> Save:
    """`look`, of a page with no talk to set anything."""
    return look(save, made_catalogue(), save.economy.time, sent, dismissed)


# EN78

def test_two_pages_answering_in_turn_the_second_is_refused_and_draws_again():
    start = small_save()
    first = reload(counted(start, ANSWER))
    assert claim(start, ANSWER, start.actions) is Claim.NEW
    assert claim(first, OTHER, start.actions) is Claim.OLD
    assert claim(first, OTHER, first.actions) is Claim.NEW, "drawn again, it can be given"


def test_the_same_action_sent_twice_does_nothing_the_second_time():
    start = small_save()
    first = reload(counted(start, ANSWER))
    assert claim(first, ANSWER, start.actions) is Claim.REPEAT
    assert claim(first, ANSWER, first.actions) is Claim.NEW, "against the new count it is another action"


@pytest.mark.parametrize("off", [-2, 1])
def test_any_other_count_is_old_even_for_the_last_action(off: int):
    save = counted(counted(small_save(), OTHER), ANSWER)
    assert claim(save, ANSWER, save.actions + off) is Claim.OLD


def test_actions_that_differ_in_anything_are_told_apart():
    people = PersonId("a"), PersonId("b")
    sent: list[Action] = [Send(CardId("c"), people), Send(CardId("c"), people[::-1]), Send(CardId("c"), ()), SceneShown(BeatId("c"))]
    assert len({counted(small_save(), a).last_action for a in sent}) == len(sent)


# EN9

NEAR, SHUT, DEEP = StateId("near"), StateId("shut"), StateId("deep")


def is_true(state: StateId) -> Atom:
    return Atom(Fact.STATE, state)


STATES = {
    NEAR: StateDef(NEAR, StateKind.COUNT, (), 0, None),
    SHUT: StateDef(SHUT, StateKind.FLAG, (), None, None),
    DEEP: StateDef(DEEP, StateKind.CHOICE, ("yes", "no"), None,
                   (Case(Atom(Fact.STATE, NEAR, Op.AT_LEAST, 4), "yes"), Case(ALWAYS, "no")), fixed=is_true(SHUT)),
}


class OfStory:
    def __init__(self, story: Story) -> None:
        self.story = story

    @property
    def kept(self) -> Mapping[str, Value]:
        return {str(k): v for k, v in self.story.fixed.items()}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.story.states.get(StateId(name[1]))

    def busy(self, person: PersonId) -> CardId | None:
        return None


def facts_of(source: OfStory) -> KeptFacts:
    return KeptFacts({i: s.rule for i, s in STATES.items() if s.rule is not None}, {}, source)


def with_states(story: Story, **states: Value) -> Story:
    return replace(story, states={**story.states, **{StateId(k): v for k, v in states.items()}})


def test_a_fixed_state_keeps_the_value_it_had_as_its_condition_first_held():
    source = OfStory(replace(small_save().story, states={NEAR: 5}, fixed={}))
    facts = facts_of(source)
    assert facts.value((Fact.STATE, DEEP)) == "yes" and fix(source.story, STATES, facts) == (source.story, frozenset())

    source.story = with_states(source.story, shut=True)
    facts.changed((Fact.STATE, SHUT))
    source.story, names = fix(source.story, STATES, facts)
    facts.changed(*names)
    assert names == {(Fact.STATE, DEEP)} and source.story.fixed == {DEEP: "yes"}

    source.story = with_states(source.story, near=0, shut=None)
    facts.changed((Fact.STATE, NEAR), (Fact.STATE, SHUT))
    assert facts.value((Fact.STATE, DEEP)) == "yes"
    after = reload(replace(small_save(), story=source.story)).story
    after = with_states(after, shut=True)
    fresh = facts_of(OfStory(after))
    assert fresh.value((Fact.STATE, DEEP)) == "yes" and fix(after, STATES, fresh) == (after, frozenset())


# EN84

def test_the_arcana_level_is_kept_once_as_its_stretch_opens():
    economy = replace(small_save().economy, arcana_from=None)
    assert keep_level(economy, False, 3) == economy and gained(economy, 9) == 0
    opened = keep_level(economy, True, 5)
    later = reload(replace(small_save(), economy=keep_level(opened, True, 7))).economy
    assert later.arcana_from == 5 and gained(later, 7) == 2


def test_an_old_save_past_the_opening_counts_from_the_level_it_loads_with():
    old = keep_level(replace(small_save().economy, arcana_from=None), True, 8)
    assert gained(old, 8) == 0 and gained(old, 9) == 1


# What the page keeps

CARD = CardId("clay")


def said(key: str) -> Said:
    return Said(LineKey(key), f"words of {key}", 3)


def price(amount: int) -> CardLook:
    return CardLook(1, {StoreId("wood"): amount}, False)


LOOKS: list[Callable[[], Look]] = [
    lambda: Look(screens=frozenset({"book"})), lambda: Look(places=frozenset({PlaceId("post")})),
    lambda: Look(sheets=frozenset({"flats"})), lambda: Look(stores=frozenset({StoreId("wood")})),
    lambda: Look(questions=frozenset({OfferId("o_1")})), lambda: Look(read=frozenset({"day_0_1"})),
    lambda: Look(cards={CARD: price(2)}), lambda: Look(people=frozenset({PersonId("ann")})),
]


@pytest.mark.parametrize("made", LOOKS)
def test_what_was_opened_stays_opened_through_a_reload_and_is_no_action(made: Callable[[], Look]):
    save, one = small_save(), made()
    after = reload(seen(save, one))
    assert after.page.looked == one and after.actions == save.actions
    assert replace(after, page=save.page) == save
    both = seen(seen(save, LOOKS[0]()), one)
    assert both.page.looked.screens >= {"book"} and seen(both, one) == both


def test_two_devices_marks_add_up_and_a_card_keeps_its_latest_look():
    page = looked(looked(small_save().page, LOOKS[0]()), LOOKS[6]())
    now = looked(page, Look(screens=frozenset({"map"}), cards={CARD: price(9)}))
    assert now.looked.screens == {"book", "map"} and now.looked.cards == {CARD: price(9)}


def test_a_note_stays_until_it_is_dismissed_and_then_keeps_its_words():
    save = replace(small_save(), page=told(small_save().page, True, LastVisit(), (said("n1"), said("n2"))))
    after = reload(seen(save, Look(), frozenset({LineKey("n1")})))
    assert [(n.said.text, n.dismissed) for n in after.page.notes] == [("words of n1", True), ("words of n2", False)]


def test_the_last_visits_words_stay_until_the_next_one_begins():
    late = LastVisit((said("home"),), (), (said("talk"),))
    page = told(small_save().page, True, late)
    assert reload(replace(small_save(), page=page)).page.last == late
    more = told(page, False, LastVisit(talk=(said("raid"),)))
    assert more.last == LastVisit((said("home"),), (), (said("talk"), said("raid")))
    shown = looked(more, Look(), shown=frozenset({LineKey("home")}))
    assert told(shown, True, LastVisit()).last == LastVisit()
