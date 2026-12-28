"""EN75 for i-1 to i-7, from the sheets' fields: every stretch can end, whatever one answer or outcome is the only one that
ever comes, and a goal line leads to every step the player has to take. What `ends_graph` can't see is said there."""
import pytest
from ends_graph import Graph
from test_compile_sheets import raw

from ashfall_app.design.compile.leads import line_leads
from ashfall_app.design.parse import parse

STRETCHES = tuple(f"i-{n}" for n in range(1, 8))
NO_GOAL_LEADS_TO = {"walk_edge", "field_track", "fill_rack", "spear", "stand_wolves", "wall_gap", "wall_stream",
                    "wall_ridge", "dig_cellar", "hall"}
"""Known gaps, for design to close (issue 1054). The set may only shrink."""


@pytest.fixture(scope="module")
def graph() -> Graph:
    return Graph(raw(), STRETCHES)


def test_every_stretch_can_end(graph: Graph) -> None:
    ways = list(graph.one_way_only())
    print(f"stretches={len(graph.ends)} nodes={len(graph.nodes)} ways={len(ways)}")
    assert len(graph.ends) == 7 and len(graph.nodes) > 700 and len(ways) > 100
    assert not graph.lost()
    assert not {one: lost for one, others in ways if (lost := graph.lost(others))}


def test_a_goal_line_leads_to_every_step(graph: Graph) -> None:
    """A step is a card without which a stretch can't end, or such a question that is never left."""
    rows = raw()
    led = {(at, lead.to.value, lead.id) for at, r in rows["lines"]
           if at in STRETCHES and r["in"] == "goal" and (lead := line_leads(r, parse(r["when"])))}
    stays = {r["id"] for _, r in rows["offers"] if not r["left"]}
    steps, unled = 0, set[str]()
    for name, node in graph.nodes.items():
        kind, _, step = name.partition(":")
        if kind != "card" and not (kind == "offer" and step in stays):
            continue
        lost = graph.lost({name})
        if not lost:
            continue
        steps += 1
        speaking = STRETCHES[STRETCHES.index(node.at):STRETCHES.index(lost[0]) + 1]
        if not any((at, kind, step) in led for at in speaking):
            unled.add(step)
    print(f"steps={steps} unled={len(unled)}")
    assert steps >= 15 and unled == NO_GOAL_LEADS_TO
