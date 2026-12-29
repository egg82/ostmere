"""Accounts are answered side by side in one process, and their towns can be alike but for one thing. Each step of each gives what it gives with nothing
kept from any other request."""
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import cache
from typing import Any

import pytest

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.design.records import Screen
from ashfall_app.design.until_change.same import Same
from ashfall_app.economy.settling import alike
from ashfall_app.economy.state import AmountMark, MixRule, OnStore, Otherwise
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game import api, joint
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, Send, SetRules
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.show import desk
from ashfall_app.story.reading import READ
from tests.economy.small import HOUR
from tests.game.test_act import ALL, MADE, WAY, YES, A, B, done, read

type Step = Callable[[Save], Save]
SHOWN = replace(MADE, screens=(*MADE.screens, *(Screen("pages", p, ALWAYS, {"name": p}) for p in ("town", "p"))))
"""The view needs its pages."""
KEPT: list[Any] = [kept for module in (joint, alike, desk) for kept in vars(module).values() if type(kept) is Same]
"""What one request leaves to the next, by value."""
RULES = MixRule(OnStore(StoreId("ore"), False, AmountMark(5), AmountMark(9)), A), MixRule(Otherwise(), B)


def _towns() -> list[Save]:
    """One, and others that differ from it in a store, a state, a value that == doesn't tell, a stage, or the order of the player's rules."""
    save = done(read(ore=10), SaveMix(A, ALL, "a"), SaveMix(B, (), "b"), SetRules(PLAYER, RULES))
    story, economy = save.story, save.economy
    walk = CardId("walk")
    return [save, done(read(ore=9), SaveMix(A, ALL, "a"), SaveMix(B, (), "b"), SetRules(PLAYER, RULES)),
            *(replace(save, story=replace(story, states={**story.states, StateId(name): value})) for name, value in ((WAY, "deep"), ("lit", 0), ("lit", False), ("built", False))),
            replace(save, economy=replace(economy, cards={**economy.cards, walk: replace(economy.cards.get(walk, alike.CardState()), stage=1)})),
            done(save, SetRules(PLAYER, RULES[::-1]))]


def _open(after: int) -> Step:
    return lambda save: api.visit(save, SHOWN, save.economy.time + after, False).save


def _act(action: Action) -> Step:
    def step(save: Save) -> Save:
        got = api.act(save, SHOWN, save.economy.time + 3, action, save.actions)
        return save if isinstance(got, Refusal) else got.save
    return step


STEPS = (_open(3), _act(RunMix(PLAYER, A)), _open(3), _act(Send(CardId("chore"), ())), _open(HOUR), _act(YES), _open(7), _open(5 * HOUR), _open(3))


def _shown(text: str, step: Step) -> tuple[str, str]:
    save = step(decode(text))
    return encode(save), repr(api.view(save, SHOWN))


def _alone(text: str, step: Step) -> tuple[str, str]:
    """With nothing kept, and nothing to be kept."""
    with pytest.MonkeyPatch.context() as off:
        for kept in KEPT:
            off.setattr(kept, "_keeps", 0)
            off.setattr(kept, "_last", ())
        return _shown(text, step)


type Alone = Callable[[str, Step], tuple[str, str]]


@pytest.fixture(scope="module")
def towns() -> list[str]:
    return [encode(save) for save in _towns()]


@pytest.fixture(scope="module")
def alone(towns: list[str]) -> Alone:
    """`_alone`, each asked once in the module, with every town's own steps asked before any test is timed."""
    asked = cache(_alone)
    for text in towns:
        for step in STEPS:
            text = asked(text, step)[0]
    return asked


def _wrong(towns: list[str], alone: Alone) -> Iterator[Step]:
    """The steps that come out another way than alone, one by one. The first town is taken between two that are alike, so that it is next to
    each of them at every step: one of the memories holds the last answer alone."""
    first, *others = towns
    for n in range(0, len(others), 2):
        taken = [*others[n:n + 1], first, *others[n + 1:n + 2]]
        for step in STEPS:
            for i, text in enumerate(taken):
                got = _shown(text, step)
                if alone(text, step) != got:
                    yield step
                taken[i] = got[0]


def test_towns_taken_in_turn_are_as_each_is_alone(towns: list[str], alone: Alone) -> None:
    assert len(KEPT) == 3 and not any(True for _ in _wrong(towns, alone))


def test_a_part_of_the_story_left_out_of_what_facts_are_kept_by_is_seen(towns: list[str], alone: Alone, monkeypatch: pytest.MonkeyPatch) -> None:
    at = READ.index("states")

    def but_states(a: Any, b: Any) -> bool:
        return a.catalogue is b.catalogue and all(x == y for i, (x, y) in enumerate(zip(a.story, b.story, strict=True)) if i != at) and (a.now, a.rest) == (b.now, b.rest)
    facts = KEPT[0]
    monkeypatch.setattr(facts, "_alike", but_states)
    monkeypatch.setattr(facts, "_last", ())
    assert any(True for _ in _wrong(towns, alone))


@pytest.mark.parametrize("half", [0, 1])
def test_towns_asked_for_at_once_are_as_each_is_alone(towns: list[str], alone: Alone, half: int) -> None:
    some = towns[half::2]
    assert len(some) > 1, "two that differ, side by side"
    def play(text: str) -> list[tuple[str, Step, tuple[str, str]]]:
        out = list[tuple[str, Step, tuple[str, str]]]()
        for step in STEPS:
            out.append((text, step, _shown(text, step)))
            text = out[-1][2][0]
        return out
    with ThreadPoolExecutor(2) as pool:
        taken = [each for played in pool.map(play, [*some, *some]) for each in played]
    assert [i for i, (text, step, got) in enumerate(taken) if alone(text, step) != got] == []
