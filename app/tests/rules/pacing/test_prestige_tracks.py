"""A shipped prestige node given more than one rank loads."""
from ashfall_app.rules.checks.run import check_structure
from ashfall_app.rules.schema import Opening


def test_a_multi_rank_node_loads(shipped_opening: Opening):
    nodes = [n.model_copy(update={"ranks": 2}) if n.id == "wc_lever" else n for n in shipped_opening.nodes]
    check_structure(shipped_opening.model_copy(update={"nodes": nodes}))
