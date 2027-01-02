"""EN76: the save as text. What was written comes back the same, and what isn't a save is refused."""
import json
from dataclasses import replace
from enum import Enum
from fractions import Fraction
from typing import Any

import pytest
from hypothesis import HealthCheck, find, given, settings
from hypothesis import strategies as st

from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.economy.state import AmountMark, Day, Economy, MixRule, NeedIs, OnStore, Otherwise, Rule, RuleKind, SeasonIs, ShareMark, TapRule
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.codec import codec
from ashfall_app.game.page import Page
from ashfall_app.game.save import TAGS, SaveFormatError, decode, encode, save_codec
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.versions import SAVE_FORMAT
from ashfall_app.story.state import Story
from tests.game.late_save import late_save, small_save

LATE_TEXT = encode(late_save())
MOST_BYTES = 1_000_000
"""Room over what late_save measured in December 2026, so that a save that grows several times over is noticed."""


def changed(text: str, *path: str | int, to: object) -> str:
    doc = json.loads(text)
    at: Any = doc
    for step in path[:-1]:
        at = at[step]
    at[path[-1]] = to
    return json.dumps(doc)


def test_a_late_save_comes_back_as_it_was():
    late = late_save()
    back = decode(LATE_TEXT)
    assert back == late and encode(back) == LATE_TEXT
    assert LATE_TEXT.startswith(f'{{"format":{SAVE_FORMAT},')
    assert 100_000 < len(LATE_TEXT.encode()) < MOST_BYTES


@pytest.fixture(scope="module")
def alphabet() -> None:
    """Timed apart: in a fresh checkout the first text drawn builds Hypothesis's table of characters."""
    find(st.text(min_size=1), bool, settings=settings(database=None, derandomize=True))


@pytest.mark.usefixtures("alphabet")
@pytest.mark.parametrize("part", [Calendar, Economy, Story, Page])
@settings(max_examples=10, deadline=None, derandomize=True, suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large])
@given(st.data())
def test_any_part_of_a_save_comes_back_as_it_was(part: type[object], data: st.DataObject):
    """`type` alone makes the values, so a new field is tried without being listed here."""
    value, written = data.draw(st.from_type(part)), codec(part, TAGS)
    if isinstance(value, Economy):   # the one field that goes by a tally: test_under_next_kept.py
        value = replace(value, days={who: replace(day, under=()) for who, day in value.days.items()})
    text = json.dumps(written.write(value))
    back = written.read(json.loads(text), "part")
    assert back == value and json.dumps(written.write(back)) == text


def test_equal_saves_give_equal_text():
    late = late_save()
    turned = replace(late, story=replace(late.story, states=dict(sorted(late.story.states.items(), reverse=True))))
    assert turned == late and encode(turned) == LATE_TEXT


@pytest.mark.parametrize(("path", "to", "says"), [
    (("extra",), 1, "unknown ['extra']"),
    (("story", "season", "extra"), 1, "save.story.season: missing [], unknown ['extra']"),
    (("format",), SAVE_FORMAT + 1, "reads up to"),
    (("format",), 0, "no format"),
    (("format",), True, "no format"),
    (("actions",), 1.0, "isn't a whole number"),
    (("actions",), True, "save.actions: wanted int, found bool"),
    (("calendar", "just_back"), 1, "save.calendar.just_back: wanted bool, found int"),
    (("economy", "unpaid"), ["a", "a"], "the same value twice"),
    (("economy", "raids", "untold"), [["post", None]], "wanted 3 values, found 2"),
    (("story", "season", "phase"), "late", "not one of"),
    (("economy", "time"), None, "save.economy.time: wanted int, found NoneType"),
])
def test_what_is_not_a_save_is_refused(path: tuple[str, ...], to: object, says: str):
    text = encode(small_save())
    assert decode(text) == small_save()
    with pytest.raises(SaveFormatError) as e:
        decode(changed(text, *path, to=to))
    assert says in str(e.value)


@pytest.mark.parametrize("text", ["", "[]", "{", '{"format":1}', "NaN"])
def test_text_that_is_no_save_is_refused(text: str):
    with pytest.raises(SaveFormatError):
        decode(text)


def test_a_name_that_is_there_twice_is_refused():
    text = encode(small_save())
    with pytest.raises(SaveFormatError, match="twice"):
        decode(text.replace('"actions":', '"actions":1,"actions":', 1))


def test_a_missing_field_is_refused():
    doc = json.loads(encode(small_save()))
    del doc["economy"]["arcana_from"]
    with pytest.raises(SaveFormatError, match="missing \\['arcana_from'\\]"):
        decode(json.dumps(doc))


def test_only_exact_values_are_written():
    wrongs: list[Any] = [1.5, Fraction(1, 3), True]
    for wrong in wrongs:
        with pytest.raises(ValueError):
            encode(replace(small_save(), actions=wrong))
    with pytest.raises(SaveFormatError):
        encode(replace(small_save(), format=SAVE_FORMAT + 1))


def test_every_class_of_a_union_has_its_own_word():
    words = [word for _, word in TAGS]
    assert len(set(words)) == len(words)
    assert save_codec() is save_codec()


class Hue(Enum):
    RED = "red"


@pytest.mark.parametrize("hint", [float, Fraction, dict[str, int], frozenset[int], str | Hue])
def test_a_type_the_text_cannot_hold_is_refused_before_any_save(hint: object):
    with pytest.raises(TypeError):
        codec(hint, TAGS)


def ruled(when: RuleKind) -> str:
    save = small_save()
    day = Day(None, (MixRule(when, MixId("m")),))
    return encode(replace(save, economy=replace(save.economy, days={PersonId("p"): day})))


@pytest.mark.parametrize(("when", "word"), [
    (OnStore(StoreId("s"), True, AmountMark(9), AmountMark(7)), "store"), (OnStore(StoreId("s"), True, ShareMark(7500), AmountMark(2500)), "store"), (SeasonIs("wet"), "season"), (NeedIs(StateId("low")), "need"), (Otherwise(), "otherwise")])
def test_each_kind_of_rule_comes_back_from_the_save(when: RuleKind, word: str):
    text = ruled(when)
    assert json.loads(text)["economy"]["days"]["p"]["rules"][0]["when"]["is"] == word
    assert decode(text).economy.days[PersonId("p")].rules[0].when == when


AMOUNTS = OnStore(StoreId("s"), False, AmountMark(9), AmountMark(12))
SHARES = OnStore(StoreId("s"), False, ShareMark(2500), ShareMark(7500))


@pytest.mark.parametrize(("meant", "old", "rules"), [
    (AMOUNTS, {"is": "store", "store": "s", "over": False, "level": 9, "until": 12}, (TapRule(AMOUNTS, CardId("c")), MixRule(AMOUNTS, MixId("m")))),
    (SHARES, {"is": "store_shares", "store": "s", "over": False, "share_bp": 2500, "until_bp": 7500}, (TapRule(SHARES, CardId("c")), MixRule(SHARES, MixId("m")))),
    (AMOUNTS, {"store": "s", "over": False, "level": 9, "until": 12}, (TapRule(AMOUNTS, CardId("c")),)),
])
def test_a_save_from_before_each_mark_had_its_unit_means_what_it_meant(meant: OnStore, old: dict[str, object], rules: tuple[Rule, ...]):
    """The oldest had no word on a level that a card is tapped by, since it could be nothing else."""
    save = small_save()
    doc = json.loads(encode(replace(save, economy=replace(save.economy, days={PersonId("p"): Day(None, rules)}))))
    day = Day(None, rules)
    for rule in doc["economy"]["days"]["p"]["rules"]:
        assert rule["when"]["at"]
        rule["when"] = old
    assert decode(json.dumps(doc)).economy.days[PersonId("p")] == day


def test_a_rule_on_two_things_comes_back_and_one_from_before_there_were_two_waits_on_one():
    both = Day(None, (TapRule(AMOUNTS, CardId("c"), NeedIs(StateId("low"))), MixRule(SeasonIs("wet"), MixId("m"), SHARES)), (0,), and_on=(1,))
    one = Day(None, (TapRule(AMOUNTS, CardId("c")), MixRule(SHARES, MixId("m"))), (0,))
    texts = [encode(replace(save := small_save(), economy=replace(save.economy, days={PersonId("p"): day}))) for day in (both, one)]
    assert decode(texts[0]).economy.days[PersonId("p")] == both
    doc = json.loads(texts[1])
    old = doc["economy"]["days"]["p"]
    assert old.pop("and_on") == [] and [rule.pop("and_when") for rule in old["rules"]] == [None, None]
    assert decode(json.dumps(doc)).economy.days[PersonId("p")] == one


@pytest.mark.parametrize("word", ["at_least", "at_most", "after_time", "level", "count", "unlocked", "running", "lane_rules"])
def test_a_tag_of_the_old_game_is_refused(word: str):
    text = ruled(Otherwise())
    path = ("economy", "days", "p", "rules", 0, "when")
    with pytest.raises(SaveFormatError, match="wanted .*otherwise"):
        decode(changed(text, *path, to={"is": word}))
