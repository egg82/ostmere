"""iii-8's names for a run's price and clay's worth, each said by the line of the sheets that asks for it."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, PersonId
from ashfall_app.economy.limits.runs import DAY, WORTH_SCALE
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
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


def test_clays_worth_on_the_next_run_and_the_sacks_of_this_one(made: Catalogue) -> None:
    save = start(made, clay=60)
    now = save.economy.time
    under_way = CardState(work=Segment(now, 0, 0), trip=Trip((PersonId("william"), PersonId("ralph")), (), now - 2 * DAY, now, {}))
    worths = {StoreId("clay"): put(int(Fraction("9.8") * WORTH_SCALE), now)}
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("trade_run"): under_way}, worths=worths))
    seen = story.with_states(save, trade_pay="two", message_went="lucy", season="drift", price_way="stand")
    seen = replace(seen, story=replace(seen.story, opened=seen.story.opened | {"iii-8"}, seen={**seen.story.seen, BeatId("B35"): Since(0, 0)}))
    lines = {str(line.id): line for found in made.lines.values() for line in found}

    said = [spoken(seen, made, lines[name], Seam()) for name in ("card_trade_run_ahead", "chatter.3389")]

    assert "will be worth eleven roots." in said[0], said[0]   # the next goes in a day, and this one's loads are off
    assert "eight sacks" in said[1], said[1]


def test_clays_worth_is_said_in_whole_roots(made: Catalogue) -> None:
    save = start(made, clay=60)
    worths = {StoreId("clay"): put(int(Fraction("9.8") * WORTH_SCALE), save.economy.time)}
    seen = story.with_states(replace(save, economy=replace(save.economy, worths=worths)), trade_pay="two", message_went="lucy", price_way="stand")
    seen = replace(seen, story=replace(seen.story, opened=seen.story.opened | {"iii-8"}, seen={**seen.story.seen, BeatId("B35"): Since(0, 0)}))
    lines = {str(line.id): line for found in made.lines.values() for line in found}

    assert "worth 10 and 7 roots today" in spoken(seen, made, lines["card_trade_run_pay.v3"], Seam())   # 9.8, and 6.86


def test_the_beds_line_says_what_the_bed_grows(made: Catalogue) -> None:
    lines = {str(line.id): line for found in made.lines.values() for line in found}
    for name, fed, roots in (("card_trade_run_bed", "whole", "twelve"), ("card_trade_run_bed.v2", "lesser", "six")):
        seen = story.with_states(start(made), fifth_is="bed", fed_trade=fed)
        seen = replace(seen, story=replace(seen.story, opened=seen.story.opened | {"iii-8"}))
        assert f"grows {roots} of the roots" in spoken(seen, made, lines[name], Seam()), name
