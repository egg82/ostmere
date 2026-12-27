"""869, SC23: a later stage that is short of a store looks as a first stage that is short does. No share is asked, the card says what is
missing, and it has "When ready" where a first stage has it."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import Again, ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import Send, Why
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView
from tests.game.taps.test_tap_a_build import made, refused, town, whole

__all__ = ["made", "town", "whole"]
TRACK = CardId("field_track")


def asked_of(made: Catalogue, card: str) -> list[str]:
    return [s for case in made.cards[CardId(card)].inputs for s, n in case.value.items() if n and s in made.stores]


def all_short(save: Save, made: Catalogue, cards: tuple[CardId, ...], stage: int) -> Save:
    """`stage` stages done and nothing in the stores. One tap is for all the stages, but where the job asks for it again."""
    states = {**save.economy.cards, **{c: CardState(stage=stage, tapped=stage > 0 and made.cards[c].again is not Again.TAP) for c in cards}}
    stores = {**save.economy.stores, **{s: put(0, save.economy.time) for c in cards for s in asked_of(made, c)}}
    return replace(save, economy=replace(save.economy, cards=states, stores=stores))


def face(tile: CardView) -> tuple[object, ...]:
    short = tile.lacks is not None and tile.lacks.why
    return tile.share_ask, tile.one_tap, short, tile.may_queue, tile.group, tile.nobody_on


@pytest.fixture(scope="module")
def open_all(whole: Catalogue) -> tuple[Catalogue, tuple[CardId, ...]]:
    """Every job of every stretch that has a second stage which takes from a store, all open."""
    cards = tuple(c.id for c in whole.cards.values() if (c.stages or 0) > 1 and isinstance(c.doer, ByCrew) and asked_of(whole, c.id) and c.inputs[-1].value)
    return replace(whole, cards={**whole.cards, **{c: replace(whole.cards[c], when=ALWAYS, needs={}, full_heat=False) for c in cards}}), cards


def test_a_later_stage_that_is_short_is_shown_as_a_first_one(town: Save, open_all: tuple[Catalogue, tuple[CardId, ...]]) -> None:
    catalogue, cards = open_all
    first, later = ({t.card: face(t) for t in view(all_short(town, catalogue, cards, n), catalogue).cards if t.card in cards} for n in (0, 1))
    assert {CardId("larder_floor"), CardId("rack_roof")} <= {*later} and first[TRACK][:3] == (False, None, Why.SHORT)
    short = {c for c in later if first[c][2] is Why.SHORT}
    assert len(short) > 40 and TRACK in short
    assert {c: (first[c], later[c]) for c in short if later[c] != first[c]} == {}
    assert refused(all_short(town, catalogue, cards, 1), catalogue, Send(TRACK, ())).why is Why.SHORT
