"""SC43 over the real sheets: the steps are said the first time a mix of the player's stops, and never again."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import Action, SaveMix
from ashfall_app.game.api import Done, act, view
from ashfall_app.game.save import Save
from tests.game.stops.test_a_place_taken import OWN, STONES, WOOD, after, before, gone, holding
from tests.story.conftest import made

__all__ = ["after", "made"]


def done(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def saved(save: Save, made: Catalogue, *cards: CardId) -> Save:
    return done(save, made, SaveMix(OWN, tuple(CardShare(c, 10_000 // len(cards)) for c in cards), ""))


def test_the_steps_are_said_until_a_stopped_mix_is_saved_without_the_old_job_and_never_after(after: Save, made: Catalogue) -> None:
    old = CardId("cook_roots")
    stopped = gone(holding(before(after, old), old, WOOD), old)
    assert view(stopped, made).stop_lesson
    kept = saved(stopped, made, old, STONES)
    assert view(kept, made).stop_lesson and view(kept, made).greyed_mixes, "the old job is in it still"
    runs = saved(kept, made, WOOD)
    assert not view(runs, made).greyed_mixes and not view(runs, made).stop_lesson
    again = holding(runs, old)
    assert view(again, made).greyed_mixes and not view(again, made).stop_lesson
