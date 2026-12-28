"""The entry of Next for the hours that an answer costs (SC81): its bar, and the step of it that the hands are on (SC23)."""
from fractions import Fraction

from ....economy.cardlife.stage_steps import steps
from ....economy.hands.claims import claim_of, on_owed
from ....economy.settling.spans import reaches
from ....economy.shares import NONE
from ....economy.state import QueuedHours
from ....engine.core.units import RATE_SCALE
from ...views.choices import Progress
from ...work import QueueRow
from ..desk import Desk

HOUR = 3600


def hours_row(d: Desk, entry: QueuedHours) -> QueueRow:
    """Its bar is of all the hours, and stands while the entry waits."""
    claims, now = d.at.town.economy.claims, d.at.town.economy.time
    claim = claim_of(d.at.town.economy, entry)
    assert claim is not None
    done, rate, ends = claim.work.start_value, NONE, None
    if entry.to is not None:
        rate = on_owed(d.at.workers).get(claims.index(claim), NONE)
        ends = reaches(rate, now, entry.to - done)
    return QueueRow(entry, claim.whole, name=claim.words, done=done // RATE_SCALE, ends=ends, steps=steps(Fraction(claim.whole, HOUR)),
                    bar=Progress(now, done, round(rate * RATE_SCALE), claim.whole * RATE_SCALE))
