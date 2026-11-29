"""Shared reading of fixtures/builds/builds.toml for the line's and the dig's tests: the fixture with each (old, new) replaced
and loaded with every check, and the play that runs a build on its order card."""
from pathlib import Path

from ashfall_app.engine import (
    CardId, CardView, Order, Rules, Save, SetOrders, Step, TapCard, UnlockKind, advance, advance_logged, decide, new_save,
    view,
)
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import condition
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "builds" / "builds.toml"
HOUR = 3600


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


def order(o: Opening, build: str) -> Order:
    """The build's own order card as the rule a player takes: tap the build when its store is there."""
    card = next(c for c in o.order_cards if c.tap_card == build)
    return Order(condition(card.when, set()), TapCard(CardId(build)))


def started(r: Rules, o: Opening, build: str) -> Save:
    """A new save at time 0, the opening beat landed, the build's order card taken."""
    return decide(advance(new_save(r), r, 0), r, 0, SetOrders((order(o, build),)))


def played(r: Rules, o: Opening, build: str, hours: float) -> Save:
    return advance(started(r, o, build), r, int(hours * HOUR))


def told(r: Rules, o: Opening, build: str, hours: float) -> Step:
    """The same play with the lines it told."""
    return advance_logged(started(r, o, build), r, int(hours * HOUR))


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
    """The card tapped at the save's own time."""
    return decide(s, r, s.time, TapCard(CardId(card)))


def makers(r: Rules, store: str) -> list[str]:
    """The cards and standing actions that make the store with no cap of their own."""
    cap = [str(c.id) for c in r.cards if c.cap is None and any(str(a.store) == store for a in c.outcome.stores)]
    return [*cap, *(str(a.id) for a in r.standing if any(str(f.store) == store for f in a.makes))]
