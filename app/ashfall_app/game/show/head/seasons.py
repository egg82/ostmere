"""The season's card in the head (SC45). What a season changes is the lines the sheets seat on `card:season_<id>`."""
from ....design.conditions import Fact
from ....design.ids import StateId
from ...blanks import season_left
from ...told import SeasonView
from ..desk import Desk


def season(d: Desk) -> SeasonView | None:
    if not any(d.facts.holds(s.when) for s in d.words.season_card):
        return None
    now = str(d.facts.value((Fact.STATE, "season")))
    left = None if d.held else season_left(d.save)
    after = None if left is None else _after(d, now)
    name = None if after is None else d.words.own.get(f"season:{after}")
    return SeasonView(d.words.own.get(f"season:{now}"), d.texts(f"card:season_{now}"), name, left, now, None if name is None else after)


def _after(d: Desk, now: str) -> str:
    """The seasons go round in the order of the state's values."""
    values = d.catalogue.states[StateId("season")].values
    return values[(values.index(now) + 1) % len(values)]
