"""The game picks the scenes that the sheets' own reader does, in the order the requirements give."""
from functools import cache

import pytest
import sheet_model

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId
from tests.design.design_sheets import SHEETS
from tests.story.reader_visits import Compared, compare

STRETCHES = tuple(sorted(p.parent.name for p in SHEETS.glob("*/stretch.json")))


@cache
def sheets() -> list[sheet_model.Sheet]:
    return sheet_model.load(SHEETS)


def differs(made: Catalogue, visit: Compared) -> list[str]:
    """Why the two played differently, each reason checked, or `fault` for none that a requirement gives."""
    why = ["order"] if visit.reader != visit.ruled and not visit.ended else []
    why += ["319"] if visit.ended else []
    if visit.unbarred != visit.ruled:
        why.append("fault")
    if visit.nobody_out != visit.unbarred:
        order = {s.id: s.order for s in made.stretches}
        quiet = max((order[at] for x in visit.hushing if (at := made.states[StateId(x)].hushes) is not None), default=-1)
        kept = [made.beats[BeatId(b)] for b in visit.unbarred if b not in visit.nobody_out]
        why.append("EN12" if any(order[b.stretch] < quiet for b in kept) else "fault")
    if visit.game != visit.nobody_out:
        moved = [made.beats[BeatId(b)] for b in {*visit.game} ^ {*visit.nobody_out}]
        why.append("EN19" if any({*b.who, *b.waits_for} & visit.out for b in moved) else "fault")
    return why


def play(made: Catalogue, stretch: str, player: int) -> list[Compared]:
    upto = next(n for n, s in enumerate(sheets(), 1) if s.id == stretch)
    return compare(made, sheets()[:upto], player)


@pytest.mark.parametrize("stretch", STRETCHES)
def test_the_reader_and_the_game_play_the_same_scenes(made: Catalogue, stretch: str) -> None:
    visits = play(made, stretch, 1)
    assert not [v for v in visits if "fault" in differs(made, v)]
    assert len(visits) == 8 and any(v.game for v in visits)


@pytest.mark.parametrize(("why", "stretch", "player"), (("order", "ii-4", 0), ("319", "i-3", 7), ("EN12", "v-6", 1), ("EN19", "ii-2", 0)))
def test_each_known_difference_is_met(made: Catalogue, why: str, stretch: str, player: int) -> None:
    """So that a comparison with none of them can't pass for agreement."""
    assert why in {found for v in play(made, stretch, player) for found in differs(made, v)}
