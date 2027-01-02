"""The save document. One JSON object, `format` first. Loading reads it as it is: nothing in it is replayed or worked out again."""
import json
from dataclasses import dataclass, field, replace
from typing import Any, NoReturn

from ..design.ids import PLAYER
from ..economy.state import CardShare, Economy, MixRule, MixShare, NeedIs, Otherwise, QueuedHours, QueuedMix, QueuedRun, QueuedTap, SeasonIs, AmountMark, OnStore, ShareMark, SkillAt, StoreAt, StoreShare, TapRule
from ..story.state import RaidTold, Result, Story
from .calendar import Calendar
from .codec import Codec, Json, ShapeError, codec
from .page import Page
from .versions import SAVE_FORMAT, STEPS, defaulted, upgraded

TAGS = (
    (CardShare, "card"), (MixShare, "mix"),
    (OnStore, "store"), (AmountMark, "amount"), (ShareMark, "share"), (SeasonIs, "season"), (Otherwise, "otherwise"), (MixRule, "mix_rule"), (TapRule, "tap_rule"),
    (QueuedTap, "queued_tap"), (QueuedMix, "queued_mix"), (QueuedRun, "queued_run"), (QueuedHours, "queued_hours"),
    (Result, "result"), (RaidTold, "raid"), (StoreAt, "store_at"), (StoreShare, "store_share"), (SkillAt, "skill_at"), (NeedIs, "need"),
)
"""The word a saved value of each class carries where it could be one of several. Released words stay. A store's rule keeps "store", which an old tap rule is read as;
"store_shares" went with the second kind, unreleased, and `defaulted` still reads it."""


UNDER_NEXT = "under_next"
"""The tally of how many of the player's rules are under Next's row (SC75). None: the row is under them all."""


class SaveFormatError(ValueError):
    """Not a save, or one of a later release than this one."""


class LaterFormatError(SaveFormatError):
    """A save of a later format than this build writes."""


@dataclass(frozen=True)
class Save:
    format: int
    seed: int
    """Chosen by the caller at new_save. Every roll comes from it and the thing rolled for."""
    made_under: str
    """The catalogue digest it was last written with, for reports."""
    actions: int
    """How many actions it holds. An action names the count it was made against (EN78)."""
    calendar: Calendar
    economy: Economy
    story: Story
    last_action: str = ""
    """What counts.py knows the last action by, so that one sent twice is seen."""
    page: Page = field(default_factory=Page)


def save_codec() -> Codec:
    return codec(Save, TAGS)


def encode(save: Save) -> str:
    """Canonical JSON: equal saves give equal text."""
    if save.format != SAVE_FORMAT:
        raise SaveFormatError(f"a save is written in format {SAVE_FORMAT}, not {save.format}")
    return json.dumps(_written(save), ensure_ascii=False, separators=(",", ":"))


def decode(text: str) -> Save:
    """Raises SaveFormatError. An id the catalogue has lost is kept as it is, and nothing reads it."""
    try:
        return _under_next(save_codec().read(defaulted(upgraded(document(text), STEPS, SAVE_FORMAT)), "save"))
    except ShapeError as e:
        raise SaveFormatError(str(e)) from e


def _written(save: Save) -> Json:
    """How many rules are under Next goes in a tally, which the image before this one keeps and doesn't read: a new field it would refuse."""
    economy = save.economy
    if PLAYER in economy.days and (under := economy.days[PLAYER].under):
        save = replace(save, economy=replace(economy, tallies={**economy.tallies, UNDER_NEXT: len(under)}))
    doc: Any = save_codec().write(save)
    for day in doc["economy"]["days"].values():
        del day["under"]
    return doc


def _under_next(save: Save) -> Save:
    economy = save.economy
    if UNDER_NEXT not in economy.tallies:
        return save
    tallies, days = {name: n for name, n in economy.tallies.items() if name != UNDER_NEXT}, economy.days
    if PLAYER in days:
        rules = days[PLAYER].rules
        end = next((n for n, rule in enumerate(rules) if isinstance(rule.when, Otherwise)), len(rules))
        days = {**days, PLAYER: replace(days[PLAYER], under=tuple(range(max(0, end - economy.tallies[UNDER_NEXT]), end)))}
    return replace(save, economy=replace(economy, tallies=tallies, days=days))


def document(text: str) -> dict[str, Json]:
    """The JSON object, its `format` one this build can read."""
    try:
        doc: Json = json.loads(text, object_pairs_hook=_once, parse_float=_no_part, parse_constant=_no_part)
    except (ValueError, RecursionError) as e:
        raise SaveFormatError(f"not a save: {e}") from e
    if not isinstance(doc, dict):
        raise SaveFormatError("not a save: no object")
    at = doc.get("format")
    if type(at) is not int or at < 1:
        raise SaveFormatError("not a save: no format")
    if at > SAVE_FORMAT:
        raise LaterFormatError(f"the save is in format {at}, and this build reads up to {SAVE_FORMAT}")
    return doc


def _once(pairs: list[tuple[str, Json]]) -> dict[str, Json]:
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a name is there twice")
    return out


def _no_part(text: str) -> NoReturn:
    raise ValueError(f"{text} isn't a whole number, and every number in a save is")
