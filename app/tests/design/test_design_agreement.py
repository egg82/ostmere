"""EN7: the game's evaluator and the reader (tools/reset_sheets/sheet_conditions.py) give the same answer.

First each condition alone, on random values of the names it reads itself (a worked-out state is a plain input here: its
rules are conditions too), drawn toward what the condition compares with. Then whole random saves, with the rules worked
out. Both are dealt into groups so that test workers share them."""
import random
from collections import defaultdict
from dataclasses import dataclass

import pytest
import sheet_conditions as reader

from ashfall_app.design import parse
from ashfall_app.design.conditions import Condition, Fact, Name, Value
from ashfall_app.design.evaluate import holds, reads
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import StateKind
from tests.design.design_sheets import Design, design
from tests.design.worlds import NOBODY, Domain, OfRun, make_run

GROUPS = 16
DRAWS = 30
LEANS = (0.1, 0.5, 0.9)
"""How likely a yes-or-no name is to be yes, one of these a draw, so that long `&`s and `|`s both turn."""
BOTH_FLOOR = 0.71
"""The least share of a group's conditions that must take both values. Measured 2026-12-22: 0.73 in the lowest group, 0.85 over all."""
SAVES = 16
SAMPLE = 200
type Key = tuple[str, str]
type Got = Value | list[str]
type Pool = tuple[list[Value], list[Value]]
"""The values at what the condition compares with (and unset, for a choice), and every value of the name's kind."""


@dataclass
class Drawn:
    """The reader's run, holding one value for each name."""

    values: dict[Key, Got]

    def value(self, kind: str, name: str) -> Got:
        return self.values[kind, name]


def pools(tree: reader.Node, built: Design) -> dict[Key, Pool]:
    against = defaultdict[Key, set[str]](set)
    for atom in reader.atoms(tree):
        against[atom.kind, atom.name] |= {atom.val} if atom.val is not None else set[str]()
    return {key: _pool(key, found, built) for key, found in against.items()}


def _pool(key: Key, against: set[str], built: Design) -> Pool:
    kind, name = key
    numbers = sorted(int(v) for v in against if v.isdigit())
    near: list[Value] = [*sorted({n + by for n in numbers for by in (-1, 0, 1) if n + by >= 0})]
    counts: list[Value] = [*range(max(numbers, default=1) + 2)]
    if kind == "state":
        state = built.states[StateId(name)]
        if state.kind is StateKind.COUNT:
            return near or counts, counts
        every: list[Value] = [None, True, False] if state.kind is StateKind.FLAG else [None, *state.values]
        return ([None, *sorted(against)] if state.kind is StateKind.CHOICE and against else every), every
    if kind in ("days", "visited", "sign"):
        return [None, *near], [None, *counts]
    if kind in ("stage", "party"):
        return near or counts, counts
    if kind == "sent":
        return [*sorted(against)], []
    assert kind in ("seen", "waits", "begun", "done", "open"), kind
    return [False, True], [False, True]


def draw(rng: random.Random, found: dict[Key, Pool]) -> dict[Key, Got]:
    lean, out = rng.choice(LEANS), dict[Key, Got]()
    for key, (near, every) in found.items():
        if key[0] == "sent":
            out[key] = [str(p) for p in near if rng.random() < lean] + [NOBODY] * rng.randrange(2)
        elif any(v is True for v in every):
            out[key] = True if rng.random() < lean else rng.choice([v for v in every if v is not True])
        else:
            out[key] = rng.choice(near if rng.random() < 0.8 else every)
    return out


def as_game(values: dict[Key, Got]):
    def value(name: Name) -> Value | frozenset[str]:
        got = values[name[0].value, name[1]]
        return frozenset(got) if isinstance(got, list) else got
    return value


@dataclass
class Prepared:
    built: Design
    groups: list[list[str]]
    """Runs of stretches in story order with about as many conditions each."""
    trees: dict[str, Condition]
    domain: Domain
    names: frozenset[Name]
    """Every name any condition reads, through rules and waits."""


@pytest.fixture(scope="module")
def parsed() -> tuple[Design, dict[str, Condition]]:
    built = design()
    return built, {text: parse.parse(text) for text in built.conditions}


@pytest.fixture(scope="module")
def prepared(parsed: tuple[Design, dict[str, Condition]]) -> Prepared:
    built, trees = parsed
    texts = list(trees)
    size = len(texts) // GROUPS + 1
    names = set[Name]().union(*(reads(tree) for tree in trees.values()))
    names |= {(Fact.SEEN, ident) for fact, ident in names if fact is Fact.WAITS}
    names |= {n for when in built.whens.values() for n in reads(when)}
    return Prepared(built, [texts[n:n + size] for n in range(0, len(texts), size)], trees, Domain.of(built),
                    frozenset(names))


@pytest.mark.parametrize("group", range(GROUPS))
def test_each_condition_agrees_with_the_reader(prepared: Prepared, group: int):
    rng, texts = random.Random(group), prepared.groups[group]
    wrong: dict[str, dict[Key, Got]] = {}
    one_way: list[str] = []
    for text in texts:
        theirs, mine = reader.parse(text), prepared.trees[text]
        found, took = pools(theirs, prepared.built), set[bool]()
        for _ in range(DRAWS):
            values = draw(rng, found)
            answer = theirs.holds(Drawn(values))
            took.add(answer)
            if holds(mine, as_game(values)) != answer:
                wrong[text] = values
        if len(took) < 2:
            one_way.append(text)
    print(f"group {group}: {len(texts)} conditions, {len(one_way)} never took both values")
    print(*(f"  {t}" for t in rng.sample(one_way, min(2, len(one_way)))), sep="\n")
    assert not wrong, dict(list(wrong.items())[:5])
    assert 1 - len(one_way) / len(texts) >= BOTH_FLOOR


@pytest.mark.parametrize("group", range(GROUPS))
def test_whole_saves_agree_with_the_reader(prepared: Prepared, group: int):
    built, rng = prepared.built, random.Random(group)
    texts = list(prepared.trees)
    waits = [n for n in prepared.names if n[0] is Fact.WAITS]
    given = set[tuple[str, Value]]()
    for _ in range(SAVES):
        run = make_run(prepared.domain, rng, prepared.names)
        facts = KeptFacts(built.rules, built.whens, OfRun(run))
        for state in built.rules:
            theirs = run.value("state", state)
            assert facts.value((Fact.STATE, state)) == theirs, state
            given.add((state, str(theirs)))
        for fact, ident in waits:
            assert facts.value((fact, ident)) == run.value("waits", ident), ident
        for text in rng.sample(texts, SAMPLE):
            assert facts.holds(prepared.trees[text]) == run.truth(text), text
    assert len(given) > len(built.rules), "the saves never turned a rule"


def test_the_groups_cover_every_condition_once(prepared: Prepared):
    dealt = [text for group in prepared.groups for text in group]
    assert len(prepared.groups) == GROUPS and sorted(dealt) == sorted(prepared.built.conditions) and len(dealt) > 1000
    print(f"{len(dealt)} distinct conditions, {len(prepared.built.rules)} worked-out states")
