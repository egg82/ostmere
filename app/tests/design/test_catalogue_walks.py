"""EN106: nobody whom one of its states names goes on any walk. Each state against each walk, from the requirement's own text."""
import re
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from test_compile_sheets import raw
from tests.design.design_sheets import compiled

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import StateTarget
from ashfall_app.design.ids import StateId

ENGINE = Path(__file__).resolve().parents[3] / "content" / "reset" / "requirements" / "engine.md"


def is_walk(card: dict[str, Any]) -> bool:
    """Design answer 286: a party's card that takes time out or crosses. No other party card is a walk."""
    return isinstance(card.get("who"), dict) and bool(card.get("hours_out") or card.get("crosses"))


@cache
def named_states() -> tuple[str, ...]:
    text, = re.findall(r"^- \*\*EN106\..*?states names them:\*\*(.*?)\. It holds", ENGINE.read_text(encoding="utf-8"), re.M)
    return tuple(re.findall(r"`(\w+)`", text))


def walks() -> list[tuple[Card, bool]]:
    """Each walk, and whether its own `leaves_out` reads `second_off`."""
    return [(compiled().cards[r["id"]], "second_off" in str(r["who"].get("leaves_out")))
            for _, r in raw()["play"] if is_walk(r)]


pytestmark = pytest.mark.usefixtures("made")


@pytest.mark.parametrize("state", named_states())
def test_nobody_it_names_goes_on_any_walk(state: str) -> None:
    found = walks()
    assert len(found) > 100 and len(named_states()) == 12
    missing = [c.id for c, reads_off in found if (StateId("second_off" if state == "second_hurt" and reads_off else state))
               not in {m.who.state for m in _out(c) if isinstance(m.who, StateTarget) and m.when == ALWAYS}]
    assert not missing


def test_the_states_name_people() -> None:
    made = compiled()
    unnamed = [s for s in (*named_states(), "second_off") if not set(made.states[StateId(s)].values) & set(made.people)]
    assert not unnamed


def _out(card: Card) -> tuple[Any, ...]:
    assert isinstance(card.doer, ByParty)
    return card.doer.leaves_out
