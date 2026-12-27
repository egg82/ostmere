"""A round that a rule began on a line of a later stretch, once another rule or the mix would have the hands: it runs to its end first (SC75)."""
from collections.abc import Callable
from dataclasses import replace

from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..limits.rooms import RULED
from ..state import Day, Economy, QueuedRun
from ..stores import Town
from ..hands.line_runs import can_begin, length
from ..hands.mixes import runs
from ..hands.times import OF, WORKED


def finishing(town: Town, called: Callable[[Town], Economy]) -> Economy:
    """The hands stay on the line by `Day.tap`, with what is done of its round in `Day.bars`, as on one that was tapped. `called` gives them to
    the first rule on a card."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    line = next((CardId(name.removeprefix(RULED)) for name in economy.tallies if name.startswith(RULED)), None)
    if line is None or day.tap is not None or runs(replace(town, economy=called(town)), PLAYER).card == line:
        return economy
    done, whole = (economy.tallies.get(WORKED + line + of, 0) for of in ("", OF))
    if not 0 < done < whole:
        return economy
    bar = max(0, length(town, QueuedRun(line)) - (whole - done))
    after = replace(economy, days={**economy.days, PLAYER: replace(day, tap=line, bars={**day.bars, line: bar})})
    return after if can_begin(replace(town, economy=after), line) else economy
