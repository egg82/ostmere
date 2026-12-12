"""When a route gives back a role it took up, read off what the page shows (docs/decisions/people.md, "a share set back
to 0 returns them"): a card the route's rules tap waits on a store the page says keeps running out (client
game/cards/ready.ts, runsOutOn), and the role's card is among that store's drains on its ledger line (a contribution
below 0, or LedgerLine.paused). The role card goes to no share, and stays there while a card the rules tap that is still
on the panel needs a store the role card needs, so the route takes it back up once, after that card is done, never
visit by visit."""
from collections.abc import Callable

from ashfall_app.api.service import FORECAST_S
from ashfall_app.engine import (
    AtLeast, CardId, CardView, LedgerLine, Rules, Save, StoreId, StoreValue, TapCard, View, forecast,
)
from ashfall_app.engine.people.castparts import role_cards


def is_role_card(rules: Rules, card: CardId) -> bool:
    """`card` is a role's card: its requires name a cast feature (castparts.role_cards), so a share above 0 takes the role
    up and a share of 0 gives it back."""
    return any(card in cards for cards in role_cards(rules).values())


def ordered(save: Save) -> frozenset[CardId]:
    """The cards the route's rules tap (each action of each order), as the Rules tab lists them."""
    return frozenset(a.card for o in save.orders for a in o.actions if isinstance(a, TapCard))


def waits_on(card: CardView) -> StoreId | None:
    """The store `card`'s blocker waits on to reach a level, with a ready time the engine gives; else None."""
    b = card.blocker
    if b is None or b.ready_at is None or not isinstance(b.condition, AtLeast):
        return None
    subject = b.condition.subject
    return subject.store if isinstance(subject, StoreValue) else None


def drains(line: LedgerLine) -> frozenset[str]:
    """The runners the ledger line names as costing the store: a contribution below 0, or a drain paused dry on it."""
    return frozenset({str(c.runner) for c in line.contributions if c.per_hour < 0} | {str(p.runner) for p in line.paused})


def runs_out(card: CardView, line: LedgerLine, empty_at: Callable[[StoreId], int | None]) -> bool:
    """runsOutOn, for a card waiting on `line`'s store: the line is starved by a paused drain that resumes below the need,
    or the page's forecast empties the store by the card's ready time. `empty_at`: the forecast's first emptying of a
    store after now, asked only when the line alone does not settle it."""
    b = card.blocker
    assert b is not None and b.ready_at is not None and isinstance(b.condition, AtLeast)
    if line.starved and any(p.resume_at < b.condition.value for p in line.paused):
        return True
    empty = empty_at(line.store)
    return empty is not None and empty <= b.ready_at


def page_empty_at(save: Save, rules: Rules) -> Callable[[StoreId], int | None]:
    """The page's forecast (api/service.py Game.forecast, FORECAST_S on): a store's first emptying after now."""
    def at(store: StoreId) -> int | None:
        f = forecast(save, rules, save.time + FORECAST_S, (store,))
        return next((t for t in sorted(f.empties.get(store, ())) if t > save.time), None)
    return at


def starves(v: View, save: Save, rules: Rules, role: CardId) -> bool:
    """A card the rules tap waits on a store that keeps running out, and `role` is among that store's drains."""
    lines = {line.store: line for line in v.ledger}
    wanted = ordered(save)
    for c in v.cards:
        store = waits_on(c) if c.card in wanted else None
        line = lines.get(store) if store is not None else None
        if line is not None and str(role) in drains(line) and runs_out(c, line, page_empty_at(save, rules)):
            return True
    return False


def held_back(v: View, save: Save, role: CardId) -> bool:
    """After a role card was given back: a card the rules tap is still on the panel and needs a store `role` needs."""
    cards = {c.card: c for c in v.cards}
    mine = cards.get(role)
    if mine is None:
        return False
    stores = {n.store for n in mine.needs}
    return any(c in cards and any(n.store in stores for n in cards[c].needs) for c in ordered(save) if c != role)
