"""Shared reading of fixtures/region/longgoal.toml: the fixture with each (old, new) replaced and loaded with every check,
and the play that runs the goal on its order card."""
from pathlib import Path

from ashfall_app.engine import (
    QUANTITY_SCALE, CardId, CardView, Order, Rules, Save, SetOrders, TapCard, UnlockKind, advance, decide, new_save,
    StoreId, value, view,
)
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import build_rules, condition
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "region" / "longgoal.toml"
HOUR = 3600
GOAL, STEP, MORNING = "t_goal", "t_cross", 30 * HOUR


def opening_of(tmp_path: Path, *edits: tuple[str, str]) -> Opening:
    """The fixture with each (old, new) replaced, old unique, loaded with every check."""
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    o = load_opening(OPENING, (path,))
    check_opening(o)
    return o


def world(tmp_path: Path, *edits: tuple[str, str]) -> tuple[Opening, Rules]:
    o = opening_of(tmp_path, *edits)
    return o, build_rules(o)


def built(r: Rules, o: Opening, hours: float) -> Save:
    """A new save at time 0, the opening beat landed, the goal's order card taken, then played `hours` on."""
    order = next(c for c in o.order_cards if c.tap_card == GOAL)
    s = decide(advance(new_save(r), r, 0), r, 0, SetOrders((Order(condition(order.when, set()), TapCard(CardId(GOAL))),)))
    return advance(s, r, int(hours * HOUR))


def at(s: Save, r: Rules, hours: float) -> Save:
    return advance(s, r, int(hours * HOUR))


def cards(s: Save, r: Rules) -> dict[str, CardView]:
    return {c.card: c for c in view(s, r).cards}


def completions(s: Save, r: Rules, card: str) -> int:
    v = view(s, r)
    return next((c.completions for c in (*v.cards, *v.completed) if c.card == card), 0)


def features(s: Save, r: Rules) -> set[str]:
    return {u.id for u in view(s, r).unlocked if u.kind == UnlockKind.FEATURE}


def tap(s: Save, r: Rules, card: str) -> Save:
    return decide(s, r, s.time, TapCard(CardId(card)))


def amount(s: Save, r: Rules, store: str) -> float:
    """The store's value in items at the save's time."""
    return value(s, r, StoreId(store), s.time) / QUANTITY_SCALE
