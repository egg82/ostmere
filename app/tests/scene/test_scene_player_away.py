"""tools/scene/cast/player_away.py: the player's idle poses at the camp fire give way while the hands run a card worked
anywhere else (its `site` is not one of AT_FIRE, or it has none), so the figure never sits at the fire through work done
away from it. AWAY is held to the content both ways."""
import json
import sys
from pathlib import Path

from PIL import Image

from ashfall_app.rules.schema import Opening

SCENE = Path(__file__).resolve().parent.parents[2] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from cast import player_away   # tools/scene, on the path from the line above
from frame.conditions import State, holds
from frame.output import Layer

SHOWN = SCENE / "audits" / "shown.json"


def away_in(o: Opening) -> set[str]:
    return {c.id for c in o.cards if c.lane == "hands" and c.site is not None
            and (c.site.layer is None or c.site.layer not in player_away.AT_FIRE)}


def test_away_is_every_hands_card_worked_off_the_fire(written_opening: Opening):
    want = away_in(written_opening)
    assert len(want) > 20, "almost no hands cards seen away from the fire: the check is blind"
    have = set(player_away.AWAY)
    assert sorted(want - have) == [], "add these to player_away.AWAY"
    assert sorted(have - want) == [], "drop these from player_away.AWAY (gone, or now worked at the fire)"
    assert len(player_away.AWAY) == len(have), "a card is listed twice"


def test_the_fire_sites_are_scene_layers():
    assert player_away.AT_FIRE <= set(json.loads(SHOWN.read_text())["layers"])


DOT = Image.new("RGBA", (1, 1))


def stool() -> Layer:
    return Layer(id="figure_on_stool", img=DOT, when="feature:stool", until="running:knap_edge")


def shown(layer: Layer, *facts: str) -> bool:
    state = State(frozenset(facts))
    return holds(layer["when"], state) and not holds(layer.get("until"), state)


def test_the_stool_pose_gives_way_to_an_away_card_tapped_or_mixed():
    [sat] = player_away.step_away([stool()], ("far_dig",))
    assert shown(sat, "feature:stool")
    assert not shown(sat, "feature:stool", "running:far_dig")
    assert not shown(sat, "feature:stool", "mix:far_dig")
    assert not shown(sat, "feature:stool", "running:knap_edge"), "its own give-way is kept"
    assert shown(sat, "feature:stool", "running:roast_roots"), "a card at the fire keeps the player seated"


def test_only_the_idle_poses_change():
    other = Layer(id="figure_gathering", img=DOT, when="running:gather_wood")
    [got] = player_away.step_away([other], ("far_dig",))
    assert "until" not in got
