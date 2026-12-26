"""What one fill of an everyday job's bar stands for, and how far into it the job is (851)."""
from fractions import Fraction

from ....design.cards import Card
from ....economy.cardlife import one_round
from ....economy.cards import paces
from ....economy.hands.line_runs import has_hands, whole
from ....economy.hands.times import fill_of
from ....economy.stores import amount_in, cap
from ....engine.core.ids import CardId, StoreId
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ..desk import Desk


def fill(d: Desk, card: CardId) -> Segment | None:
    """In engine units, QUANTITY_SCALE to a whole fill, going at the pace of now. Of a line that the player's hands are on it is their
    round (854). Of any other line a fill is one whole one of the first thing it makes, so it stands where the store is between two; where
    something else moves the store too, it goes by the clock at the job's own pace, or each view would set it back. Of a job in rounds it
    is one round, at whose end it pays. None: it stands
    empty, since nothing is being made or there is no room for it."""
    kind = d.catalogue.cards[card]
    return _line(d, kind) if kind.standing else _round(d, kind)


def _full(d: Desk, store: StoreId) -> bool:
    return amount_in(d.at.town.economy, store) >= cap(d.at.town, store)


def _line(d: Desk, card: Card) -> Segment | None:
    assert card.standing is not None
    if not card.standing.makes:
        return None
    store = card.standing.makes[0][0]
    rate = int(sum((line.gets for line in d.at.table.lines if line.source == card.id and line.store == store), Fraction(0)) * RATE_SCALE)
    if own := fill_of(d.at.town, d.at.table.each, card):
        return own if rate > 0 or has_hands(d.at.town.economy, card.id) else None
    if rate <= 0 or _full(d, store):
        return None
    economy = d.at.town.economy
    alone = all(line.source == card.id or not line.gets for line in d.at.table.lines if line.store == store)
    return Segment(economy.time, (amount_in(economy, store) if alone else economy.time * rate) % QUANTITY_SCALE, rate)


def _round(d: Desk, card: Card) -> Segment | None:
    pace, left = paces(d.at.town, d.at.table.hands).get(card.id, (Fraction(0), 0))
    if pace <= 0 or any(_full(d, store) for store in list(one_round.makes(d.at.town, card))[:1]):
        return None
    bar = whole(d.at.town, card)
    return Segment(d.at.town.economy.time, (bar - left) * QUANTITY_SCALE // bar, int(pace * RATE_SCALE * QUANTITY_SCALE / bar))
