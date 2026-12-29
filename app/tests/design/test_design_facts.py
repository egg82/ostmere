"""The kept facts: after any change, what is remembered equals what a fresh reading gives, and a change works out again
only what read the thing changed."""
import random
from dataclasses import dataclass

import pytest

from ashfall_app.design import parse
from ashfall_app.design.conditions import Case, Cases, Condition, Fact, Name, Value
from ashfall_app.design.evaluate import reads
from ashfall_app.design.facts import DAWNED, LOOKED_IN, KeptFacts
from ashfall_app.design.ids import PersonId
from ashfall_app.design.until_change.gated import Gated
from ashfall_app.engine.core.ids import CardId
from tests.design.design_sheets import Design, design
from tests.design.worlds import Domain, OfRun, make_run

CHANGES = 20
ASKED = 2500


@dataclass(frozen=True)
class Waiting:
    when: Condition


class Held:
    """A save that is a mapping of names to values."""

    def __init__(self, values: dict[Name, Value | frozenset[str]]) -> None:
        self.values = values
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.values.get(name)

    def busy(self, person: PersonId) -> CardId | None:
        return CardId("job") if person == "p" else None


def rule(*cases: tuple[str, Value]) -> Cases[Value]:
    return tuple(Case(parse.parse(when), value) for when, value in cases)


def state(name: str) -> Name:
    return Fact.STATE, name


def made_up() -> tuple[Held, KeptFacts]:
    source = Held({state("a"): True, state("n"): 1, (Fact.STAGE, "c"): 0, (Fact.DONE, "c"): False})
    rules = {"low": rule(("a & n>=2", "both"), ("a", "one"), ("always", "none")),
             "high": rule(("low=both", True), ("always", False)), "other": rule(("z", 1), ("always", 0))}
    return source, KeptFacts(rules, {"K1": parse.parse("high")}, source)


def test_a_change_reaches_what_read_it_through_rules_and_waits_and_nothing_else():
    source, facts = made_up()
    ask = [state("low"), state("high"), state("other"), (Fact.WAITS, "K1")]
    assert [facts.value(n) for n in ask] == ["one", False, 0, False]
    before = facts.evaluations
    assert [facts.value(n) for n in ask] == ["one", False, 0, False] and facts.evaluations == before
    source.values[state("n")] = 2
    facts.changed(state("n"))
    assert [facts.value(n) for n in ask] == ["both", True, 0, True]
    after = facts.evaluations
    facts.value(state("other"))
    assert facts.evaluations == after
    source.values[(Fact.SEEN, "K1")] = True
    facts.changed((Fact.SEEN, "K1"))
    assert facts.value((Fact.WAITS, "K1")) is False


def test_kinds_the_save_keeps_together_change_together_and_dawns_and_visits_reach_every_name():
    source, facts = made_up()
    done, days, visited = map(parse.parse, ("done:c", "days:K1>=1", "visited:K1>=1"))
    assert [facts.holds(w) for w in (done, days, visited)] == [False, False, False]
    source.values |= {(Fact.DONE, "c"): True, (Fact.DAYS, "K1"): 1, (Fact.VISITED, "K1"): 1}
    facts.changed((Fact.STAGE, "c"), DAWNED, LOOKED_IN)
    assert [facts.holds(w) for w in (done, days, visited)] == [True, True, True]
    source.values[(Fact.VISITED, "K1")] = 0
    facts.changed(LOOKED_IN)
    assert not facts.holds(visited)


@pytest.mark.parametrize("report", [DAWNED, LOOKED_IN, (Fact.DAYS, "K1"), (Fact.SIGN, "K1")])
def test_a_signs_count_is_read_again_after_a_dawn_a_look_in_or_its_own_scene(report: Name):
    source, facts = made_up()
    sign = parse.parse("sign:K1>=1")
    assert not facts.holds(sign)
    source.values[(Fact.SIGN, "K1")] = 1
    facts.changed(report)
    assert facts.holds(sign)


def test_a_fixed_state_keeps_its_value_and_busy_is_the_saves():
    source, facts = made_up()
    assert facts.value(state("low")) == "one" and facts.value(state("high")) is False
    source.kept["low"] = "both"
    facts.changed(state("low"))
    assert facts.value(state("low")) == "both" and facts.value(state("high")) is True
    assert facts.busy(PersonId("p")) == "job" and facts.busy(PersonId("q")) is None


@pytest.fixture(scope="module")
def sheets() -> tuple[Design, Domain, list[Condition], list[Name]]:
    built = design()
    trees = [parse.parse(text) for text in built.conditions]
    names = set[Name]().union(*(reads(tree) for tree in trees), *(reads(w) for w in built.whens.values()))
    names |= {(Fact.SEEN, ident) for fact, ident in names if fact is Fact.WAITS}
    return built, Domain.of(built), trees, sorted(names, key=lambda n: (n[0].value, n[1]))


@pytest.mark.parametrize("seed", range(4))
def test_kept_answers_equal_fresh_ones_after_random_changes(sheets: tuple[Design, Domain, list[Condition], list[Name]],
                                                             seed: int):
    built, domain, trees, names = sheets
    rng = random.Random(seed)
    run = make_run(domain, rng, names)
    source = OfRun(run)
    facts = KeptFacts(built.rules, built.whens, source)
    asked = rng.sample(trees, ASKED)
    for tree in asked:
        facts.holds(tree)
    first = facts.evaluations
    plain = [n for n in names if n[0] is not Fact.WAITS and not (n[0] is Fact.STATE and n[1] in built.rules)]
    read_by_asked = [n for n in plain if any(n in reads(tree) for tree in rng.sample(asked, 40))]
    again, most = 0, 0
    for turn in range(CHANGES):
        fact, ident = rng.choice(read_by_asked if turn % 2 else plain)
        if fact is Fact.STATE:
            run.states[ident] = rng.choice(domain.values(("state", ident)))
        elif fact is Fact.SEEN:
            run.seen.remove(ident) if ident in run.seen else run.seen.append(ident)
        elif fact in (Fact.BEGUN, Fact.STAGE, Fact.DONE):
            run.stages[ident] = int(str(rng.choice(domain.values(("stage", ident)))))
        elif fact in (Fact.SENT, Fact.PARTY):
            party = rng.choice(domain.values(("sent", ident)))
            assert isinstance(party, list)
            run.sent[ident] = party
        elif fact is Fact.OPEN:
            run.asked.pop(ident) if ident in run.asked else run.asked.update({ident: run.day})
        else:
            run.at[ident] = (run.day - rng.randrange(9), max(0, len(run.visited) - rng.randrange(9)))
        before = facts.evaluations
        facts.changed((fact, ident))
        kept = [facts.holds(tree) for tree in asked]
        again, most = again + facts.evaluations - before, max(most, facts.evaluations - before)
        fresh = KeptFacts(built.rules, built.whens, source)
        assert kept == [fresh.holds(tree) for tree in asked], (fact, ident)
    run.day += 1
    run.visited.append(len(run.visited))
    facts.changed(DAWNED, LOOKED_IN)
    fresh = KeptFacts(built.rules, built.whens, source)
    assert [facts.holds(tree) for tree in asked] == [fresh.holds(tree) for tree in asked]
    print(f"seed {seed}: {first} evaluations at first; over {CHANGES} changes {again} more, {most} at most")
    assert 0 < again < CHANGES * first / 10, (first, again)


def test_those_that_hold_are_kept_until_a_name_changes():
    source, facts = made_up()
    among = Gated((Waiting(parse.parse("n>=2")), Waiting(parse.parse("a"))))
    first = facts.holding(among)
    assert first == (Waiting(parse.parse("a")),) and facts.holding(among) is first
    source.values[state("n")] = 2
    facts.changed(state("n"))
    assert [w.when for w in facts.holding(among)] == [parse.parse("n>=2"), parse.parse("a")]
