"""The recorded opening up to the scene that brings dusk, played once. The save is also kept as it is before that scene is read.

The play is made in parts, since the time gate times each shared fixture by itself."""
from dataclasses import dataclass, field, replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.ids import BeatId
from ashfall_app.game.actions import Action, SceneShown
from ashfall_app.game.api import view
from ashfall_app.game.drawn import Light
from ashfall_app.game.save import Save
from tests.game.opening import plays
from tests.game.opening.player import Player, catalogue, stops
from tests.game.opening.player import begun as opening


@dataclass
class KeepsUnread(Player):
    unread: Save | None = None
    """As it is just before t_settled is read."""

    def do(self, at: int, action: Action) -> bool:
        if action == SceneShown(BeatId("t_settled")):
            self.unread = self.save
        return super().do(at, action)


@dataclass
class Played:
    player: KeepsUnread
    told: list[list[tuple[int, int]]] = field(default_factory=lambda: [list[tuple[int, int]]()])
    """What the goal stands beside, each time it changes."""


def play(played: Played, after: int, to: int) -> Played:
    player = played.player
    for row in plays.rows("base"):
        if row["kind"] != "act" or not after < row["at"] <= to:
            continue
        stops(player, iter([row]), row["at"])
        goal = wire_view(view(player.save, player.made)).goal
        now = [] if goal is None else [(c.have, c.of) for c in goal.tallies]
        if now:
            assert "knap_edge" in [r["id"] for r in player.seen] and "t_settled" not in player.save.story.seen
        if now != played.told[-1]:
            played.told.append(now)
    return played


@pytest.fixture(scope="module")
def to_48() -> Played:
    got = opening(catalogue()[0])
    player = KeepsUnread(got.made, got.save)
    player.opens(0)
    return play(Played(player), -1, 48)


@pytest.fixture(scope="module")
def to_145(to_48: Played) -> Played:
    return play(to_48, 48, 145)


@pytest.fixture(scope="module")
def to_301(to_145: Played) -> Played:
    return play(to_145, 145, 301)


@pytest.fixture(scope="module")
def to_368(to_301: Played) -> Played:
    return play(to_301, 301, 368)


@pytest.fixture(scope="module")
def to_421(to_368: Played) -> Played:
    return play(to_368, 368, 421)


@pytest.fixture(scope="module")
def played(to_421: Played) -> Played:
    got = play(to_421, 421, 500)
    assert "t_settled" in got.player.save.story.seen
    return got


def test_a_play_of_the_opening_counts_to_the_scene_that_waits_on_three(played: Played) -> None:
    assert played.told == [[], [(0, 3)], [(1, 3)], [(2, 3)], []]


def test_the_scene_that_brings_dusk_is_not_drawn_in_its_own_dusk(played: Played) -> None:
    save, made = played.player.unread, played.player.made
    assert save is not None
    got = view(save, made)
    assert got.scene is not None and got.scene.beat == "t_settled" and got.scene.picture is not None
    assert got.picture is not None and got.scene.picture.light is got.picture.light is Light.DAY
    read = save.story.unshown
    after = view(replace(save, story=replace(save.story, unshown=read[1:])), made).picture
    assert after is not None and after.light is Light.DUSK
