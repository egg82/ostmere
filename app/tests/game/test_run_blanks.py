"""iii-8's names for a run's price and clay's worth, each said by the line of the sheets that asks for it."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId
from ashfall_app.game.blanks import spoken
from ashfall_app.game.known import Seam
from ashfall_app.story.lines import UNKNOWN
from ashfall_app.story.state import Since
from tests.game.joined import start
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]


def test_the_runs_price_and_clays_worth_are_said_in_their_own_lines(made: Catalogue) -> None:
    save = start(made, clay=60)
    lines = {str(line.id): line for found in made.lines.values() for line in found}
    facts = {"notches": 8, "sacks_way": "second", "trade_pay": "one", "message_went": "lucy", "season": "drift", "price_way": "stand"}
    seen = story.with_states(save, **facts)
    seen = replace(seen, story=replace(seen.story, opened=seen.story.opened | {"iii-8"}, seen={**seen.story.seen, BeatId("B35"): Since(0, 0)}))

    said = {
        "card_trade_run_price.v2": "The elder's full price: 46 roots.",
        "card_price_ask": "which is 69 roots and not 46.",
        "card_trade_run_pay.v3": "worth 20 and 14 roots today",
        "card_trade_run_ahead": "will be worth eighteen roots.",
        "B35.5": "give me forty-six roots.",
        "first_run.9": "the next run is six roots more.",
    }
    for name, words in said.items():
        text = spoken(seen, made, lines[name], Seam())
        assert UNKNOWN not in text and words in text, name
