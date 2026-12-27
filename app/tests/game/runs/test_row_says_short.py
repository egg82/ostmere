"""The player's row of a mix says that its job is short of a store, as the job's tile does (907 b)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.known import Seam
from ashfall_app.game.show.whole import shown
from tests.game.joined import with_mix
from tests.game.runs.test_held_by_a_flag import pinned
from tests.story.conftest import made

__all__ = ["made"]


@pytest.mark.parametrize("line", ["weave_wattle", "cook_pot"], ids=["a_trickle_comes_in", "nothing_comes_in"])
def test_the_players_row_says_what_its_job_is_short_of_as_the_tile_does(made: Catalogue, line: str) -> None:
    card = made.cards[CardId(line)]
    sheets = replace(made, cards={**made.cards, card.id: replace(card, when=ALWAYS)})
    save = pinned(sheets)
    bare = replace(save.economy, stores={s: n for s, n in save.economy.stores.items() if s != StoreId("damp_wood")})

    view = shown(with_mix(replace(save, economy=bare), "mine", **{line: 10_000}), sheets, Seam())

    tile = next(c for c in view.cards if c.card == card.id).lacks
    assert tile is not None and tile.short and dict(view.days[0].line_waits).get(card.id) == tile
