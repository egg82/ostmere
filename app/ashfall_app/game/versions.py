"""The save's versions. A change to any type the save holds raises SAVE_FORMAT by one step, once the game is released."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .. import RELEASED as RELEASED
from .codec import Json

@dataclass(frozen=True)
class Step:
    """From one format to the next. A field that is new, moved or changed is named in `touches`; everything else must come through
    as it was, and tests/game/test_kept_saves.py checks that on the file kept from each format."""

    change: Callable[[dict[str, Json]], dict[str, Json]]
    """Takes the whole document and gives the next one, `format` aside. It reads no catalogue and uses no type of today's code,
    because those move on and a step doesn't."""
    touches: tuple[str, ...]
    """Places, as `economy.cards.*.stage`. What is under one is covered by it."""


STEPS: Mapping[int, Step] = {}
"""By the format each one starts from."""

SAVE_FORMAT = 1 + len(STEPS)

ALONE = frozenset({"drying_wall"})
"""The jobs that work by themselves. A mix could hold one before design's ruling 676, and a step reads no catalogue."""


def upgraded(doc: dict[str, Json], steps: Mapping[int, Step], newest: int) -> dict[str, Json]:
    """The document in the newest format. Its `format` must be a whole number from 1 to `newest`."""
    at = doc["format"]
    assert isinstance(at, int)
    while at < newest:
        doc = steps[at].change(doc) | {"format": at + 1}
        at += 1
    return doc


def defaulted(doc: dict[str, Json]) -> dict[str, Json]:
    """A save from before the raid lines took turns counts none of them, and one from before a job was told ahead of its scene has told none so. A save from before the page kept the top of the work page (ruling 559) has neither of its two fields, and one from before the end screen (EN159) says
    nothing of it, or of the talk it hasn't shown (ruling 572a), or of when its unread scenes happened. One from before raids were news (ruling 612) doesn't say when the last came, nor that what ended was a job. One from before people had pages in the Book (SC52) doesn't say who spoke on the days it has, or what was known of anybody. One from before a rule could hold a share (SC75) doesn't say that a level a card is tapped by is an amount. One from before each mark of a rule had its own unit has two amounts, or two shares as `store_shares`. One from before a rule could wait on two things waits on its one. One from before the Book kept the order people were met in has none. One from before the working had an order in force (EN113, EN114) has none placed and no feeds paid for. No step: nothing is released, so the format hasn't moved. A document of any other wrong shape is left for the codec to refuse."""
    if isinstance(story := doc.get("story"), dict):
        unsaid: dict[str, Json] = {"raid_turns": {}, "raid_waits": None, "worded": []}
        doc = {**doc, "story": unsaid | story}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(raids := economy.get("raids"), dict):
        unknown: dict[str, Json] = {"last": None}
        doc = {**doc, "economy": {**economy, "raids": unknown | raids}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(orders := economy.get("orders"), dict):
        unset: dict[str, Json] = {"placed": None, "feeds_asked": 0, "feeds_paid": 0}
        doc = {**doc, "economy": {**economy, "orders": unset | orders}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(mixes := economy.get("mixes"), list):
        doc = {**doc, "economy": {**economy, "mixes": [_hands_only(mix) for mix in mixes]}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(days := economy.get("days"), dict):
        doc = {**doc, "economy": {**economy, "days": {who: _marks_named(day) for who, day in days.items()}}}
    page = doc.get("page")
    if not isinstance(page, dict):
        return doc
    page = dict(page)
    if isinstance(looked := page.get("looked"), dict):
        lacking: dict[str, Json] = {"ends": [], "known": {}}
        page["looked"] = lacking | looked
    if isinstance(last := page.get("last"), dict) and isinstance(ended := last.get("ended"), list):
        before: dict[str, Json] = {} if "top_line" in page else {"replaced": False}
        kept: list[Json] = [before | e | {"result": _job(e.get("result"))} if isinstance(e, dict) else e for e in ended]
        page["last"] = {**last, "ended": kept}
    page = {"top_line": None} | page
    page = {"stood": [], "unkept": [], "days": [], "unseen": [], "happened": {}, "spoke": {}, "met_order": None} | page
    return {**doc, "page": page}


def _hands_only(mix: Json) -> Json:
    """The mix without the jobs no hands go to: their share goes to the rest of it in proportion, or to idle where nothing is left."""
    if not isinstance(mix, dict) or not isinstance(parts := mix.get("parts"), list):
        return mix
    rest = [p for p in parts if isinstance(p, dict) and p.get("card") not in ALONE]
    if len(rest) == len(parts):
        return mix
    shares = [_share(p) for p in rest]
    total, kept = sum(_share(p) for p in parts if isinstance(p, dict)), sum(shares)
    given = [share * total // kept for share in shares] if kept else shares
    spare = total - sum(given) if kept else 0
    return {**mix, "parts": [{**p, "share_bp": share + (n < spare)} for n, (p, share) in enumerate(zip(rest, given, strict=True))]}


def _share(part: dict[str, Json]) -> int:
    share = part.get("share_bp")
    return share if isinstance(share, int) else 0


def _marks_named(day: Json) -> Json:
    if not isinstance(day, dict) or not isinstance(rules := day.get("rules"), list):
        return day
    single: dict[str, Json] = {"and_when": None}
    unlatched: dict[str, Json] = {"and_on": []}
    return {**unlatched, **day, "rules": [single | marked if isinstance(marked := _marked(rule), dict) else marked for rule in rules]}


def _marked(rule: Json) -> Json:
    if not isinstance(rule, dict) or not isinstance(when := rule.get("when"), dict):
        return rule
    if rule.get("is") == "tap_rule":
        unsaid: dict[str, Json] = {"is": "store"}
        when = unsaid | when
    for kind, keys, mark, held in (("store", ("level", "until"), "amount", "units"), ("store_shares", ("share_bp", "until_bp"), "share", "share_bp")):
        if when.get("is") == kind and all(key in when for key in keys):
            marks: dict[str, Json] = {name: {"is": mark, held: when[key]} for name, key in zip(("at", "until"), keys, strict=True)}
            kept = {name: value for name, value in when.items() if name not in keys}
            return {**rule, "when": kept | {"is": "store"} | marks}
    return {**rule, "when": when}


def _job(result: Json) -> Json:
    job: dict[str, Json] = {"is": "result"}
    return job | result if isinstance(result, dict) else result
