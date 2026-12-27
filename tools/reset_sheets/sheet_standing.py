"""Check the standing cards: what they take and make, and that every store fills from one or says what else fills it."""
from __future__ import annotations

from collections.abc import Iterator

from sheet_check import Names
from sheet_model import OPENING, Record, Sheet

COMES_BY = ("job", "scene", "find", "claim")


def problems(sheets: list[Sheet], words: list[Record], skills: set[str], opening: frozenset[str] = frozenset()) -> list[str]:
    """`opening` is the stores that only the opening has."""
    names, items, out = Names(), {w["id"]: w for w in words if w["kind"] == "item"}, list[str]()
    for sheet in sheets:
        names.add(sheet)
    rates = {f"{s.id}/{r['id']}" for s in sheets for r in s["rates"]}
    says = {w["id"] for w in words if w["kind"] == "state"}
    cards = [(s.id, c) for s in sheets for c in s["play"]]
    for stretch, card in cards:
        out += [f"{stretch}: card {card['id']}: {x}" for x in (*_card(card, set(items) | (opening if stretch == OPENING else frozenset()), skills | ({None} if stretch == OPENING else set()), rates, names), *_left(card, says, names))]
    counts = {s["id"] for sheet in sheets for s in sheet["states"] if s["kind"] == "count"}
    out += [f"{s}: card {c['id']}: no count called {c['out_of']}" for s, c in cards if "out_of" in c and c["out_of"] not in counts]
    out += _heirs([c for _, c in cards], names)
    made = {m["what"] for _, c in cards for m in c.get("makes", [])}
    return out + list(_stores(items, made))


def _card(card: Record, items: set[str], skills: set[str | None], rates: set[str], names: Names) -> Iterator[str]:
    if "kind" not in card:
        yield from (f"{key} is only for a standing card" for key in ("takes", "makes", "meets", "retired_by", "share_to", "by_itself", "pool", "out_of") if key in card)
        return
    if card["kind"] != "standing":
        yield f"no kind of card called {card['kind']}"
    if card["stages"] is not None or card["inputs"]:
        yield "a standing card has no stages and no inputs"
    if not card.get("makes") and "meets" not in card:
        yield "it makes nothing"
    for entry in [*card.get("takes", []), *card.get("makes", [])]:
        if entry["what"] not in items:
            yield f"no item called {entry['what']}"
        if not isinstance(entry["amount"], (int, float)) or entry["amount"] <= 0:
            yield f"no amount of {entry['what']}"
    if card["skill"] not in skills | {"none"}:
        yield f"no skill called {card['skill']}"
    if "pool" in card and card["pool"] not in rates:
        yield f"no rate called {card['pool']}"
    yield from names.wrong(card.get("retired_by", "always"))


def _left(card: Record, says: set[str], names: Names) -> Iterator[str]:
    """What a card says is left is of something it thins, in a word of the page's own."""
    if "says_left" not in card:
        return
    if "thins" not in card:
        yield "it says what is left, and thins nothing"
    if card["says_left"]["word"] not in says:
        yield f"no word called {card['says_left']['word']}"
    yield from names.wrong(card["says_left"]["when"])


def _heirs(cards: list[Record], names: Names) -> Iterator[str]:
    """A share goes on to a standing card, and only from one that can leave the mix."""
    kinds = {c["id"]: c.get("kind") for c in cards}
    for card in (c for c in cards if "share_to" in c):
        to: str | list[Record] = card["share_to"]
        cases: list[Record] = to if isinstance(to, list) else [{"when": "always", "card": to}]
        if "retired_by" not in card:
            yield f"card {card['id']}: its share can't go on, because nothing retires it"
        yield from (f"card {card['id']}: its share can't go to {c['card']}, which is no standing card" for c in cases if kinds.get(c["card"]) != "standing")
        yield from (f"card {card['id']}: {w}" for c in cases for w in names.wrong(c["when"]))


def _stores(items: dict[str, Record], made: set[str]) -> Iterator[str]:
    for name, item in items.items():
        by = item.get("comes_by")
        if item.get("rounds", "up") != "up":
            yield f"item {name}: rounds {item['rounds']}, and up is the only way there is"
        if by is None and name not in made:
            yield f"item {name}: no standing card makes it, and it doesn't say what does"
        elif by is not None and by not in COMES_BY:
            yield f"item {name}: comes by {by}, which is no way to come"
        elif by is not None and name in made:
            yield f"item {name}: a standing card makes it, so it can't come by {by}"


def needs(sheets: list[Sheet], rows: list[Record], words: list[Record]) -> Iterator[str]:
    """A need of the town's comes on by fires, stores and jobs that there are, and a job that meets one is in its list."""
    rates = {f"{s.id}/{r['id']}" for s in sheets for r in s["rates"]}
    items = {w["id"] for w in words if w["kind"] == "item"}
    cards = {c["id"]: c for s in sheets for c in s["play"]}
    for row in rows:
        named = [(r, rates) for on in row["on"] for r in on.get("of", [])] + [(on["empty"], items) for on in row["on"] if "empty" in on]
        yield from (f"need {row['id']}: there is no {name}" for name, known in named if name not in known)
        yield from (f"need {row['id']}: no card called {c}" for c in row["met_by"] if c not in cards)
    met = {(row["id"], c) for row in rows for c in row["met_by"]}
    yield from (f"card {i}: it isn't in the list of what meets {c['meets']['need']}" for i, c in cards.items() if "meets" in c and (c["meets"]["need"], i) not in met)
