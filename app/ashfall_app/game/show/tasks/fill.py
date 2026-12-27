"""What one fill of an everyday job's bar stands for, and how far into it the job is (851)."""
from fractions import Fraction

from ....design.cards import Card
from ....economy.cardlife import one_round
from ....economy.cards import paces
from ....economy.hands.line_runs import has_hands, length, rest_of, whole
from ....economy.hands.times import OF, THEIRS, WORKED, fill_of
from ....economy.loads.lying import by_load
from ....economy.stores import amount_in, cap
from ....engine.core.ids import CardId, StoreId
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ..desk import Desk
from .loaded import load_fill


def fill(d: Desk, card: CardId) -> Segment | None:
    """In engine units, QUANTITY_SCALE to a whole fill, going at the pace of now. It shows who is at work now (864): of a line that the player
    has hands on, their round; once they leave it, the others', from empty; and with nobody on it, what is left of the player's, at rate 0.
    Of a line that they never had, a fill is one whole one of the first thing it makes, so it stands where the store is between two; where something else moves the store too, it goes by the
    clock at the job's own pace, or each view would set it back. Of a job in rounds it is one round, at whose end it pays. None: it stands
    empty, since nothing is being made or done of it, or there is no room for it."""
    kind = d.catalogue.cards[card]
    if by_load(kind):
        return load_fill(d, kind)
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
    if _worked(d, card):
        if _full(d, store):
            return None
        return Segment(d.at.town.economy.time, d.at.town.economy.tallies.get(THEIRS + card.id, 0), rate) if rate > 0 else _kept(d, card)
    if rate <= 0 or _full(d, store):
        return None
    economy = d.at.town.economy
    alone = all(line.source == card.id or not line.gets for line in d.at.table.lines if line.store == store)
    return Segment(economy.time, (amount_in(economy, store) if alone else economy.time * rate) % QUANTITY_SCALE, rate)


def _worked(d: Desk, card: Card) -> bool:
    """The player has had hands on the line, and it has a round for them."""
    economy = d.at.town.economy
    return bool(WORKED + card.id in economy.tallies or rest_of(economy, card.id).done) and whole(d.at.town, card) > 0


def _kept(d: Desk, card: Card) -> Segment | None:
    """What is done of the player's round of the line, standing while nobody is on it (855): a tap's run, which the next tap goes on
    with, or else the mix's."""
    economy = d.at.town.economy
    run = rest_of(economy, card.id)
    done = run.done or economy.tallies.get(WORKED + card.id, 0)
    bar = length(d.at.town, run) if run.done else economy.tallies.get(WORKED + card.id + OF) or whole(d.at.town, card)
    return Segment(economy.time, done % bar * QUANTITY_SCALE // bar, 0) if done else None


def _round(d: Desk, card: Card) -> Segment | None:
    pace, left = paces(d.at.town, d.at.table.hands).get(card.id, (Fraction(0), 0))
    if pace <= 0 or any(_full(d, store) for store in list(one_round.makes(d.at.town, card))[:1]):
        return None
    bar = whole(d.at.town, card)
    return Segment(d.at.town.economy.time, (bar - left) * QUANTITY_SCALE // bar, int(pace * RATE_SCALE * QUANTITY_SCALE / bar))
