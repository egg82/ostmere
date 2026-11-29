"""Shared reading of fixtures/outpost/outpost.toml for the outpost's and the raid's tests: the fixture with each (old, new)
replaced and loaded with every check, and the play that builds the outpost on its order card."""
from pathlib import Path

from ashfall_app.engine import (
    AfterTime, CardId, CardView, Order, Rules, Save, SetOrders, StoreId, TapCard, UnlockKind, advance, decide, new_save, value_at,
    segment, view,
)
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import build_rules, condition
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "outpost" / "outpost.toml"
HOUR = 3600
LANES = ("o_a", "o_b", "o_c")
ANCHOR_JOIN = 'id = "o_join_{}"\nwhen = {{ test = "after_time", value = 0 }}'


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


def rules_of(tmp_path: Path, *edits: tuple[str, str]) -> Rules:
    return build_rules(opening_of(tmp_path, *edits))


def only_joining(lane: str) -> tuple[tuple[str, str], ...]:
    """Edits holding every candidate but `lane` back until after the cast, so the cast has one person to give the role."""
    return tuple((ANCHOR_JOIN.format(x), ANCHOR_JOIN.format(x).replace("value = 0", "value = 90000"))
                 for x in LANES if x != lane)


def orders(o: Opening, *watch: str) -> SetOrders:
    """The build's own order card as the rule a player takes (tap the build when its store is there), then each named card
    tapped for good on its own lane."""
    card = next(c for c in o.order_cards if c.tap_card == "o_camp")
    build = Order(condition(card.when, set()), TapCard(CardId("o_camp")))
    return SetOrders((build, *(Order(AfterTime(0), TapCard(CardId(w))) for w in watch)))


def played(r: Rules, o: Opening, hours: int, *watch: str) -> Save:
    """A new save under `orders` run to `hours` hours."""
    return advance(decide(advance(new_save(r), r, 0), r, 0, orders(o, *watch)), r, hours * HOUR)


def features(s: Save, r: Rules) -> set[str]:
    return {u.id for u in view(s, r).unlocked if u.kind == UnlockKind.FEATURE}


def cards(s: Save, r: Rules) -> dict[str, CardView]:
    return {c.card: c for c in view(s, r).cards}


def stored(s: Save, r: Rules, store: str) -> int:
    """The store's level at the save's time in engine units, a tally store included."""
    return value_at(segment(s, r, StoreId(store)), s.time)
