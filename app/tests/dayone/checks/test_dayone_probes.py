"""Day one's story and queueable checks can fail: a planted wrong record turns a check red and a clean one does not, so
no verdict on the real routes is the probe's own doing (docs/engineering.md: proven able to fail)."""
from dataclasses import replace

from ashfall_app.engine import AtLeast, Blocker, StoreId, StoreValue, new_save, view
from tests.dayone.checks import checks
from tests.dayone.checks.verdicts import story_problems
from tests.dayone.player.beats import STORY
from tests.rules.play.playthrough import opening_rules


def test_the_story_order_check_catches_a_swap_and_a_missing_beat():
    landed = {b: 100 * i for i, b in enumerate(STORY)}
    assert checks.story_order(landed) == []
    assert checks.story_order({**landed, "H7": landed["B3"] + 1})
    assert checks.story_order({b: t for b, t in landed.items() if b != "H6"})
    assert checks.story_order({b: t for b, t in landed.items() if b != "B3"}) == ["never landed: ['B3']"]
    assert checks.story_order({b: t for b, t in landed.items() if b != "B3"}, all_land=False) == []
    short = {b: t for b, t in landed.items() if b != "B3"}
    assert story_problems("typical", short) == ["never landed: ['B3']"]   # held: not a reported route
    assert story_problems("by_hand", short) == []


def test_the_queueable_check_catches_a_step_first_seen_ready_on_a_return():
    rules = opening_rules()
    base = view(new_save(rules), rules)
    card = base.cards[0]
    unready = replace(card, blocker=Blocker(AtLeast(StoreValue(StoreId("x")), 1, 1), 50))
    seen = [replace(base, time=10, cards=(unready,)), replace(base, time=20, cards=(card,))]
    boost = (card.card,)
    assert checks.boosts_shown_unready(seen, {20}, 0, boost) == []          # queued while unready, then ready
    assert checks.boosts_shown_unready(seen[1:], {20}, 0, boost)            # first seen ready on a return
    assert checks.boosts_shown_unready(seen[1:], set(), 0, boost) == []     # ready while there: tapped at once
