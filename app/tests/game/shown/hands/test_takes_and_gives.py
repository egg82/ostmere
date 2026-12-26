"""What one round of a card takes and gives, as its row on Tasks has it (SC23): a line of the mix too."""
import json
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.stages import under_way
from ashfall_app.economy.state import CardState, QueuedRun
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode
from tests.game.opening.late.stretches import FILE
from tests.game.opening.player import catalogue


@pytest.fixture(scope="session")
def kept() -> tuple[Save, ...]:
    """Saves that a play of the opening came to."""
    return tuple(decode(json.dumps(json.loads(row)["save"])) for row in FILE.read_text(encoding="utf-8").splitlines())


def test_every_card_of_the_opening_that_takes_a_store_names_it(kept: tuple[Save, ...]) -> None:
    made, seen = catalogue()[0], set[str]()
    for save in kept:
        facts = facts_of(save, made, Seam())
        for card in wire_view(view(save, made)).cards:
            record = made.cards[CardId(card.card)]
            if under_way(save.economy.cards.get(record.id, CardState())):
                continue   # it was paid as it started
            takes = {s for s, _ in record.standing.takes} if record.standing else {s for s, n in (first(record.inputs, facts.holds) or {}).items() if n}
            assert {p.store for p in card.price} >= takes, card.card
            seen |= {card.card} if takes else set()
    assert "weave_wattle" in seen and len(seen) > 3, seen


def test_a_lines_round_moves_its_stores_as_the_row_says(kept: tuple[Save, ...]) -> None:
    """The row's figures against a bar that is played to its end."""
    made, save = catalogue()[0], kept[0]
    [card] = [c for c in wire_view(view(save, made)).cards if c.card == "weave_wattle"]
    [takes], [makes] = card.price, card.makes
    assert takes.need_units > 0 and makes.units > 0 and [makes.store] == [t.id for t in card.gives]
    line = CardId("weave_wattle")
    hands = act(save, made, save.economy.time, SetRules(PLAYER, ()), save.actions)
    assert isinstance(hands, Done)
    plenty = replace(hands.save, economy=replace(hands.save.economy, stores={**hands.save.economy.stores, StoreId(takes.store): Segment(save.economy.time, 5 * takes.need_units, 0), StoreId(makes.store): Segment(save.economy.time, 0, 0)}))
    run = act(plenty, made, save.economy.time, SetQueue((QueuedRun(line),)), plenty.actions)
    assert isinstance(run, Done) and run.save.economy.days[PLAYER].tap == line
    [bar] = [q for q in wire_view(view(run.save, made)).queued if q.kind == "run"]
    over = visit(run.save, made, save.economy.time + bar.work - bar.done_work, True).save.economy
    assert abs(amount_in(over, StoreId(makes.store)) - makes.units) < 5000 and makes.units > 100_000
    assert abs(5 * takes.need_units - amount_in(over, StoreId(takes.store)) - takes.need_units) < 5000


def test_what_lies_by_the_job_is_not_taken_from_the_store_again(kept: tuple[Save, ...]) -> None:
    made, save, job, wood = catalogue()[0], kept[0], CardId("lay_to_dry"), StoreId("damp_wood")
    state = save.economy.cards.get(job, CardState())

    def laid(units: int) -> tuple[int, int]:
        cards = {**save.economy.cards, job: replace(state, pile={wood: units})}
        [card] = [c for c in wire_view(view(replace(save, economy=replace(save.economy, cards=cards)), made)).cards if c.card == job]
        [price] = [p for p in card.price if p.store == wood]
        return price.laid_units, price.need_units

    need = laid(0)[1]
    assert [laid(n)[0] for n in (0, 5, 2 * need)] == [0, 5, need]
