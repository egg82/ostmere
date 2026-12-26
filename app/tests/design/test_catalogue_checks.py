"""The static checks over the real sheets, and each seen to report a planted fault."""
import json
from collections.abc import Callable, Iterable
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest
from tests.design.design_sheets import compiled

from ashfall_app.design.cards import ByCrew, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile import checks, checks_names
from ashfall_app.design.compile.released import kept, read_released
from ashfall_app.design.compile.source import both
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, SceneTarget
from ashfall_app.design.ids import BeatId, EffectId, StateId
from ashfall_app.design.parse import parse
from ashfall_app.engine.core.ids import CardId

pytestmark = pytest.mark.usefixtures("made")

ALL: tuple[Callable[[Catalogue], Iterable[str]], ...] = (
    checks_names.names, checks_names.given, checks_names.reached, checks.ruled, checks.counted, checks.whole, checks.worded, checks.besides, checks.told_apart, checks.works)


@pytest.mark.parametrize("check", ALL, ids=lambda c: c.__name__)
def test_the_real_sheets_pass(check: Callable[[Catalogue], Iterable[str]]) -> None:
    found = list(check(compiled()))
    assert not found, "\n".join(found)


def with_card(name: str, **changes: Any) -> Catalogue:
    made = compiled()
    card: Any = made.cards[CardId(name)]
    return replace(made, cards={card.id: replace(card, **changes)})


def found(check: Callable[[Catalogue], Iterable[str]], made: Catalogue, about: str) -> list[str]:
    return [p.split(": ", 1)[1] for p in check(made) if p.split(": ")[0].endswith(about)]


@pytest.mark.parametrize(("when", "problem"), [
    ("seen:no_such", "reads seen:no_such, which isn't there"), ("seen:strain_round", "reads seen:strain_round, which a later stretch has"),
    ("season=summer", "reads season=summer, which it never is"), ("sent:hearth=nobody_here", "reads hearth=nobody_here, who is nobody")])
def test_a_name_that_is_not_there_yet(when: str, problem: str) -> None:
    assert problem in found(checks_names.names, with_card("hearth", when=parse(when)), "/hearth")


def test_a_later_stretch_may_close_a_card_and_the_card_may_not_say_so_itself() -> None:
    made = replace(compiled(), lines={}, effects={}, screens=())
    close, at = next((c, s) for s in made.stretches for c in s.closes if c.cards)
    card = made.cards[close.cards[0]]
    bar = checks_names.Not(close.when)
    assert not found(checks_names.names, made, f"/{card.id}")
    twice = replace(made, cards={**made.cards, card.id: replace(card, when=both(card.when, bar))})
    later = [a for a in checks_names.atoms(close.when) if made.stretches[at.order]]
    assert later and found(checks_names.names, twice, f"/{card.id}")


def test_a_blank_looks_ahead_only_to_a_later_rate_that_takes_over_one_it_names() -> None:
    made = compiled()
    line = next(n for group in made.lines.values() for n in group if n.id == "card_fountain_break")
    made = replace(made, lines={"one": (line,)}, screens=())
    later, earlier = made.effects[EffectId("iv-6/r_worst_day")], EffectId("iv-2/r_trip")
    assert earlier in later.takes_over
    assert not found(checks_names.names, made, f"/{line.id}")
    alone = replace(made, effects={**made.effects, later.id: replace(later, takes_over=())})
    assert f"names rate {later.id}, which a later stretch has" in found(checks_names.names, alone, f"/{line.id}")
    other = list(made.beats)[-1]
    blank = next(k for k, b in line.blanks.items() if any("r_worst_day" in c.value for c in b.sum))
    first, *rest = line.blanks[blank].sum
    cases = (Case(both(first.when, parse(f"seen:{other}")), first.value), *rest)
    planted = replace(line, blanks={blank: replace(line.blanks[blank], sum=cases)})
    assert found(checks_names.names, replace(made, lines={"one": (planted,)}), f"/{line.id}") == [f"reads seen:{other}, which a later stretch has"]


def test_a_state_that_hushes_is_read_by_a_hush_from_any_stretch_and_by_no_when_before_its_own() -> None:
    made = replace(compiled(), effects={}, screens=())
    order = {s.id: s.order for s in made.stretches}
    line = next(n for group in made.lines.values() for n in group if order[n.stretch] == 0 and n.hush != ALWAYS)
    last = max((s for s in made.states.values() if s.hushes), key=lambda s: order[s.stretch]).id
    def of(planted: Any) -> list[str]:
        return found(checks_names.names, replace(made, lines={"one": (planted,)}), f"/{line.id}")
    assert not of(line)
    assert of(replace(line, when=parse(f"!{last}"))) == [f"reads state:{last}, which a later stretch has"]
    assert of(replace(line, hush=both(line.hush, parse("season=summer")))) == [
        "is hushed by state:season, which is no state that hushes"]


def test_a_set_of_what_is_not_declared() -> None:
    made = compiled()
    beat = next(iter(made.beats.values()))
    for sets, problem in (({StateId("no_such"): SetTo(True)}, "sets no_such, which isn't declared"),
                          ({StateId("season"): SetTo("summer")}, "sets season=summer, which isn't declared")):
        assert problem in found(checks_names.given, replace(made, beats={beat.id: replace(beat, sets=sets)}), f"/{beat.id}")


def test_an_effect_on_what_is_not_there() -> None:
    made = compiled()
    effect = next(iter(made.effects.values()))
    bad = replace(effect, each=(SceneTarget(BeatId("i-1/K1")),))
    assert found(checks_names.reached, replace(made, effects={effect.id: bad}), effect.id)


@pytest.mark.parametrize("field", ["in_place_of", "first_waits_for"])
def test_a_rate_that_goes_by_a_state_that_is_not_there(field: str) -> None:
    made = compiled()
    effect = next(iter(made.effects.values()))
    bad = replace(effect, **{field: StateId("no_such")})
    assert found(checks_names.reached, replace(made, effects={effect.id: bad}), effect.id) == ["names state no_such, which isn't there"]


def test_a_ruled_count_with_no_state() -> None:
    made = compiled()
    left = {i: s for i, s in made.states.items() if i != "game:mark"}
    assert list(checks.ruled(replace(made, states=left))) == ["iv-1 gap 49: the game keeps game:mark, and no state is there for it"]


@pytest.mark.parametrize(("change", "problem"), [
    ({"state": "no_such"}, "counts from no_such, and no state is there for it"),
    ({"cards": {"road": "post_road", "moon": "post_elk"}}, "counts from site=moon, which it never is"),
    ({"cards": {"road": "no_such"}}, "counts from no_such, and no card is there for it"),
    ({"stage": 0}, "counts from stage 0 of post_road, which has 6"), ({"stage": 7}, "counts from stage 7 of post_road, which has 6")])
def test_a_name_that_counts_its_days_from_what_is_not_there(change: dict[str, Any], problem: str) -> None:
    """Ruling 480."""
    screens = compiled().screens
    row = next(s for s in screens if s.kind == "sum-names" and "since" in s.fields)
    real: Any = row.fields["since"]
    bad = replace(row, fields={**row.fields, "since": {**real, "cards": {"road": "post_road"}, **change}})
    made = replace(compiled(), screens=tuple(bad if s is row else s for s in screens))
    assert list(checks.counted(made)) == [f"{row.id}: {problem}"] and f"{row.id}: {problem}" in checks.problems(made, {})


def test_parts_of_a_store_that_come_to_no_whole() -> None:
    by_stage = (Case(parse("stage:hearth>=1"), {"stones": Fraction(1, 2)}), Case(ALWAYS, {"stones": Fraction(3, 2)}))
    assert not list(checks.whole(with_card("hearth", stages=2, inputs=by_stage)))
    assert found(checks.whole, with_card("hearth", stages=3, inputs=by_stage), "/hearth") == ["its stages take 5/2 stones in all"]


def test_only_what_is_claimed_may_be_taken_in_parts() -> None:
    """Hours are claimed. Lamp-nights come by a job, and are a store like any other."""
    half = {name: (Case(ALWAYS, {name: Fraction(1, 2)}),) for name in ("hand_hours", "lamp_nights")}
    assert not list(checks.whole(with_card("hearth", stages=1, inputs=half["hand_hours"])))
    assert found(checks.whole, with_card("hearth", stages=1, inputs=half["lamp_nights"]), "/hearth") == [
        "its stages take 1/2 lamp_nights in all"]


def test_a_released_id_stays() -> None:
    text = "\n".join(json.dumps(r) for r in (
        {"id": "card/hearth"}, {"id": "card/taken_out"}))
    assert list(kept(compiled(), read_released(text))) == ["card/taken_out: a release had it, and it isn't here"]


def test_a_value_with_no_words() -> None:
    made = compiled()
    left = tuple(s for s in made.screens if s.id not in ("value:feed=all", "value:city_first=true"))
    problems = "\n".join(checks.worded(replace(made, screens=left)))
    assert "no words for feed_post=all" in problems and "no words for city_first=True" in problems


@pytest.mark.parametrize(("beside", "problem"), [
    ({"card": "no_such"}, "beside names card no_such, which isn't there"),
    ({"store": "no_such"}, "beside names store no_such, which isn't there"),
    ({"skill": "no_such"}, "beside names skill no_such, which isn't there"),
    ({"part": "no_such"}, "beside names part no_such, which isn't there"),
    ({"card": "hearth", "part": "mix"}, "beside is not exactly one of card, store, skill and part"),
    ({}, "beside is not exactly one of card, store, skill and part"),
    ({"place": "town"}, "beside is not exactly one of card, store, skill and part")])
def test_what_a_note_stands_beside_is_one_thing_that_is_there(beside: dict[str, str], problem: str) -> None:
    made = compiled()
    screens = tuple(replace(s, fields={**s.fields, "beside": beside}) if (s.kind, s.id) == ("screen", "crafting_top") else s
                    for s in made.screens)
    assert problem in found(checks.besides, replace(made, screens=screens), "crafting_top")


@pytest.mark.parametrize("tells", [
    {"cart_size=big": "cart_size.1001"}, {"cart_size=big": "cart_size.1001", "cart_size=small": "cart_size.1001"},
    {"cart_size=big": "cart_size.1001", "cart_size=huge": "cart_size.1002"}, {"no_such=big": "cart_size.1001", "no_such=small": "cart_size.1002"}],
    ids=["a value left out", "a line left out", "a value it never has", "no such state"])
def test_tells_names_every_value_and_every_line_once(tells: dict[str, str]) -> None:
    made = compiled()
    screens = tuple(replace(s, fields={**s.fields, "tells": tells}) if (s.kind, s.id) == ("screen", "cart_sizes") else s for s in made.screens)
    assert found(checks.told_apart, replace(made, screens=screens), "cart_sizes")


def test_a_note_stands_beside_the_settings() -> None:
    made = compiled()
    assert any(s.fields.get("beside") == {"part": "settings"} for s in made.screens)
    assert not found(checks.besides, made, "reminders_mention")


def test_heard_is_of_the_scenes_who() -> None:
    made = compiled()
    beat = next(b for b in made.beats.values() if b.heard)
    other = next(p for p in made.people if p not in beat.who)
    planted = replace(made, beats={**made.beats, beat.id: replace(beat, heard=(*beat.heard, other))})
    assert found(checks.stood, planted, str(beat.id))
    assert not list(checks.stood(made))


@pytest.mark.parametrize(("card", "problem"), [("no_such", "works no_such, which isn't there"), ("dig_roots", "has works, and card dig_roots is its own")])
def test_a_crew_works_only_cards_there_are_and_has_none_of_its_own(card: str, problem: str) -> None:
    made = compiled()
    crew = next(c for c in made.crews if c.works)
    name = CardId(card)
    if name in made.cards:
        own = replace(made.cards[name], doer=ByCrew(CrewTarget(crew.crew)), stretch=crew.stretch)
        made = replace(made, cards={**made.cards, name: own})
    else:
        made = replace(made, crews=(replace(crew, works=(name,)),))
    assert problem in found(checks.works, made, f"/{crew.crew}")
