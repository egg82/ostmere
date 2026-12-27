"""The card `evening` is done: its two lines are told as the two things they speak of come up (ruling 560b), and never once the night is in."""
from dataclasses import replace


from ashfall_app.design.ids import BeatId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance, new_save
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.opening.test_handover import FIRST, made

SETTLED = {BeatId("t_settled"): Since(0, 1)}
THINGS = ("crack_glow", "ridge_light")
"""The pieces that draw the records `ground_glow` and `ridge_light`."""


def settled(*seen: str, **cards: int) -> Save:
    save = new_save(made(), 1, FIRST)
    story = replace(save.story, seen={**save.story.seen, **SETTLED, **{BeatId(b): Since(0, 1) for b in seen}})
    done = {CardId(c): CardState(stage=n) for c, n in cards.items()}
    return replace(save, story=story, economy=replace(save.economy, cards={**save.economy.cards, **done}))


def test_a_save_already_in_the_night_is_not_told_the_evening_late() -> None:
    save = settled("t_nightfall", evening=1)
    assert BeatId("t_evening") not in advance(save, made(), save.economy.time + 1).save.story.seen
