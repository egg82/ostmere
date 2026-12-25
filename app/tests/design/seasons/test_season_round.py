"""The head names the next season before it comes (SC45), so every scene that turns one keeps the round: the season's values in
their order, the first after the last."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.design.sets import SetTo

__all__: list[str] = []

SEASON = StateId("season")


def test_every_scene_that_turns_the_season_turns_it_to_the_next(made: Catalogue) -> None:
    state, order = made.states[SEASON], {s.id: s.order for s in made.stretches}
    now, turns, broken = state.start, 0, list[str]()
    for beat in sorted(made.beats.values(), key=lambda b: order[b.stretch]):
        if (to := beat.sets.get(SEASON)) is None:
            continue
        after = state.values[(state.values.index(str(now)) + 1) % len(state.values)]
        if to != SetTo(after):
            broken.append(f"{beat.id}: {to} after {now}")
        now, turns = to.value if isinstance(to, SetTo) else now, turns + 1
    assert turns, "no scene turns the season, so nothing was walked"
    assert not broken
