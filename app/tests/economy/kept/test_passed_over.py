"""The loop goes on past a finish only from a town that the story has looked at as it stands."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Facts
from ashfall_app.economy import steps
from ashfall_app.economy.state import Finished
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Rest, Seam
from ashfall_app.game.save import Save
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Since
from tests.game.stops.cooking import SPAN, begun, crossing_a_mark


def passed_over(save: Save, made: Catalogue, facts: Facts) -> list[Finished]:
    """Ten steps over the same facts, each told that nothing came of the last."""
    economy, over, out = save.economy, None, list[Finished]()
    for _ in range(10):
        step = steps.run(economy, made, facts, SPAN, save.seed, frozenset(), over=over)
        economy, over = step.economy, step.over
        out += step.earlier
    return out


def test_a_count_the_facts_have_not_heard_of_is_handed_over_at_each_finish() -> None:
    """It is cold from the start. The facts of the game say so, and those of the story alone don't."""
    made, _ = crossing_a_mark()
    save = begun(made, warmth=3, wood=100)
    alone = Working(save.story, made, Rest(save.calendar, Seam().known(save.economy, made)), Since(0, 0)).facts
    assert passed_over(save, made, facts_of(save, made, Seam()))
    assert not passed_over(save, made, alone)
