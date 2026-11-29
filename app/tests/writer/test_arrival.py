"""The arrival kind (writer/kinds.json): it loads and validates, about a third of its lens slots are plain records, it
has its model in live.json, the service locator's writer knows it, and a job of it assembles from the shipped content's
people (rules/people.py, arrival) with the page's own day line as the stand-in, which never reaches the prompt."""
from fractions import Fraction

import pytest

from ashfall_app.rules.people import arrival, day_key, told
from ashfall_app.rules.schema import Opening
from ashfall_app.writer.brief import assemble
from ashfall_app.writer.interface import Job
from ashfall_app.writer.kinds import SHIPPED, JobKind, load_kinds
from ashfall_app.writer.live import KEY_VAR, build_writer, load_config, render
from tests.kills import kills

POOL_FLOOR = 30
"""Items a pool holds at least: the research's sizing, so a month of a save's arrivals rarely repeats one."""


@pytest.fixture(scope="module")
def kind() -> JobKind:
    [found] = [k for k in load_kinds(SHIPPED) if k.name == "arrival"]
    return found


def plain_share(kind: JobKind) -> Fraction:
    slots = [lens.ending for lens in kind.lenses for _ in range(lens.weight)]
    return Fraction(slots.count("record"), len(slots))


def test_the_shipped_kinds_load_and_the_arrival_kind_is_a_log_kind_with_big_pools(kind: JobKind):
    assert kind.log, "its plain ledger lenses need a log kind"
    assert kind.facts == ("people",)
    assert {p: len(items) >= POOL_FLOOR for p, items in kind.pools.items()} == {"carried": True, "behind": True}


@kills(1)
def test_about_a_third_of_the_arrival_lens_slots_are_plain_records(kind: JobKind):
    assert plain_share(kind) == Fraction(1, 3)
    assert {lens.ending for lens in kind.lenses} == {"record", "turn"}


@kills(12)
def test_live_json_gives_the_arrival_kind_the_sonnet_model_and_names_no_unknown_kind(kind: JobKind):
    config = load_config()
    assert config.model(kind.name) == config.models["default"] and "sonnet" in config.models[kind.name]
    assert set(config.models) <= {"default"} | {k.name for k in load_kinds(SHIPPED)}


@kills(11)
@pytest.mark.parametrize("env", [{}, {KEY_VAR: "test-key"}], ids=["null", "live"])
def test_the_locators_writer_knows_the_shipped_kinds(env: dict[str, str]):
    assert build_writer(env).registry.get("arrival").name == "arrival"


@kills(2, 3)
def test_a_day_line_is_drawn_from_the_band_the_count_reaches(shipped_opening: Opening):
    people = shipped_opening.people
    assert people is not None and len(people.came) >= 2
    for band in people.came:
        reached = [day_key(people, 7, "joined", band.at_least, day) for day in range(len(band.keys))]
        assert sorted(k or "" for k in reached) == sorted(band.keys), "a round of days draws each of the band's keys"
    assert day_key(people, 7, "joined", 0, 3) is None


@kills(4)
def test_an_arrival_job_assembles_from_the_shipped_contents_people(shipped_opening: Opening, kind: JobKind):
    lanes, people = sorted(told(shipped_opening, "mention"))[:2], shipped_opening.people
    assert len(lanes) == 2 and people is not None, "the shipped content has mention people and their bands"
    stand_in, facts = arrival(shipped_opening, 7, 3, lanes)
    assert stand_in and stand_in == shipped_opening.text[day_key(people, 7, "joined", 2, 3) or ""]
    brief = assemble(kind, Job("7", kind.name, stand_in, facts, 0))
    assert [name for name, _ in brief.facts] == ["people", "carried", "behind"]
    assert dict(brief.facts)["people"] == {"count": "2"}
    prompt = render(brief, load_config())
    assert 'count="2"' in prompt and stand_in not in prompt and kind.name not in prompt


@pytest.mark.parametrize("lanes", [[], ["not_a_lane"]], ids=["nobody", "not-a-mention-person"])
def test_an_arrival_of_no_mention_person_is_refused(shipped_opening: Opening, lanes: list[str]):
    with pytest.raises(ValueError):
        arrival(shipped_opening, 7, 3, lanes)
