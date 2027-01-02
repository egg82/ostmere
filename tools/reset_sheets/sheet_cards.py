"""Check the fields that say how a card starts, who it takes and where its people go."""
from __future__ import annotations

from collections.abc import Callable, Iterator

from sheet_model import Record

STREETS = ("stamp", "water", "lens", "row", "stacks")
"""The warm streets a card's work can be in."""
SEASON = "season:"

Wrong = Callable[[str], Iterator[str]]
"""What is wrong with a condition."""


def problems(card: Record, wrong: Wrong, cards: set[str], crews: set[str], opening: bool = False) -> Iterator[str]:
    """`cards` is every card so far, and `crews` every crew a card may name. Only the opening has cards that start again at a `tap`, or with no `who`."""
    for field, allowed in (("lands", ("light",)), ("heat", ("full",)), ("crosses", (True,)), ("bars", (True,)), ("street", STREETS)):
        if field in card and card[field] not in allowed:
            yield f"{field} can't be {card[field]!r}"
    if not (opening and card.get("again") == "tap"):
        yield from _again(card.get("again", "night"), wrong)
    for taken in card.get("takes_over", []):
        yield from wrong(taken["when"])
        if taken["card"] not in cards:
            yield f"takes over no card: {taken['card']}"
    for paid in card.get("pays") or list[Record]():
        yield from wrong(paid.get("when", "always"))
        if "stage" in paid and not 1 <= paid["stage"] <= (card["stages"] or 0):
            yield f"pays at stage {paid['stage']}, which it hasn't got"
    party: Record = Record() if isinstance(card.get("who", ""), str) else card["who"]
    yield from (f"goes on from no card: {c}" for c in party.get("party_of", []) if c not in cards)
    yield from wrong(party.get("held", "always"))
    if "held" in party and not party.get("party_of"):
        yield "holds an older card, and goes on from none"
    along: list[str | Record] = party.get("with", [])
    for person in along:
        if not isinstance(person, str):
            yield from wrong(person["when"])
    fill: str | None = party.get("fill")
    if fill is not None and fill not in crews:
        yield f"fills its places from no crew: {fill}"


def _again(again: str, wrong: Wrong) -> Iterator[str]:
    """`night`, `season:<name>` or a condition."""
    if again != "night":
        yield from wrong(again.replace(SEASON, "season=", 1) if again.startswith(SEASON) else again)
