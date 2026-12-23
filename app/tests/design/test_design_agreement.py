"""EN7: the game's evaluator and the reader (tools/reset_sheets/sheet_conditions.py) give the same answer for every
condition in the sheets, and the same value for every worked-out state, over seeded random saves. The conditions are split
by the stretch that has them first, so that test workers share them."""
import random
from functools import cache

import pytest
import sheet_conditions as reader
from sheet_model import Run

from ashfall_app.design import parse
from ashfall_app.design.conditions import Condition, Fact, Name
from ashfall_app.design.evaluate import reads
from ashfall_app.design.facts import KeptFacts
from tests.design.design_sheets import design
from tests.design.solver import OutOfSteps, Search
from tests.design.worlds import Domain, OfRun, make_run

GROUPS = 16
WORLDS = 12
STEPS = 20_000
"""The search's budget for one outcome of one condition."""
CONSTANT: dict[str, str] = {"always": "it is the constant"}
"""The conditions that can't come out both ways, and why."""


@cache
def prepared() -> tuple[Domain, list[list[str]], dict[str, Condition]]:
    """The groups are runs of stretches in story order with about as many conditions each."""
    built = design()
    texts = list(built.conditions)
    size = len(texts) // GROUPS + 1
    trees = {text: parse.parse(text) for text in texts}
    return Domain.of(built), [texts[n:n + size] for n in range(0, len(texts), size)], trees


def closure(trees: list[Condition]) -> frozenset[Name]:
    """Every name the trees read, through rules and waits."""
    built = design()
    found = set[Name]()
    todo = [name for tree in trees for name in reads(tree)]
    while todo:
        name = todo.pop()
        if name not in found:
            found.add(name)
            fact, ident = name
            if fact is Fact.WAITS:
                todo += [(Fact.SEEN, ident), *reads(built.whens[ident])]
            elif fact is Fact.STATE and ident in built.rules:
                todo += [n for case in built.rules[ident] for n in reads(case.when)]
    return frozenset(found)


def compare(run: Run, texts: list[str], names: frozenset[Name], trees: dict[str, Condition], took: dict[str, set[bool]]) -> None:
    built = design()
    facts = KeptFacts(built.rules, built.whens, OfRun(run))
    for text in texts:
        theirs = run.truth(text)
        assert facts.holds(trees[text]) == theirs, (text, {n: facts.value(n) for n in reads(trees[text])})
        took[text].add(theirs)
    for fact, ident in names:
        if fact is Fact.STATE and ident in built.rules:
            assert facts.value((fact, ident)) == run.value("state", ident), ident


def searched(domain: Domain, rng: random.Random, text: str, trees: dict[str, Condition], took: dict[str, set[bool]]) -> str | None:
    """Look for a save that gives the outcome the random ones missed, and compare in it. Why there is none, if none."""
    way = True not in took[text]
    try:
        limits = Search(domain, rng, STEPS).solve(((reader.parse(text), way), None), {})
    except OutOfSteps:
        return f"no save found that gives {way} in {STEPS} steps"
    if limits is None:
        return f"no save can give {way}"
    names = closure([trees[text]])
    compare(make_run(domain, rng, names, limits), [text], names, trees, took)
    return None if len(took[text]) == 2 else f"the search's save did not give {way}"


@pytest.mark.parametrize("group", range(GROUPS))
def test_every_condition_agrees_with_the_reader(group: int):
    domain, groups, trees = prepared()
    texts = groups[group]
    took: dict[str, set[bool]] = {text: set() for text in texts}
    rng = random.Random(group)
    names = closure([trees[t] for t in texts])
    for _ in range(WORLDS):
        compare(make_run(domain, rng, names), texts, names, trees, took)
    stuck: dict[str, str] = {}
    for text in texts:
        why = searched(domain, rng, text, trees, took) if len(took[text]) < 2 else None
        if why is not None:
            stuck[text] = why
    print(f"group {group}: {len(texts)} conditions, {len(stuck)} never took both values")
    assert stuck.keys() == CONSTANT.keys() & set(texts), {t: (why, design().conditions[t]) for t, why in stuck.items()}


def test_the_groups_cover_every_condition_once():
    _, groups, _ = prepared()
    dealt = [text for group in groups for text in group]
    assert len(groups) == GROUPS and sorted(dealt) == sorted(design().conditions) and len(dealt) > 1000
    print(f"{len(dealt)} distinct conditions")
