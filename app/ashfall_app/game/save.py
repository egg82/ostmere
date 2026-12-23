"""The save document. One JSON object, `format` first. Loading reads it as it is: nothing in it is replayed or worked out again."""
import json
from dataclasses import dataclass, field
from typing import NoReturn, cast

from ..economy.state import Economy
from ..engine.mixes.mixes import CardShare, SubMix
from ..engine.orders.orders import AfterTime, AtLeast, AtMost, CardCount, LaneRules, Running, SkillLevel, StoreValue, Unlocked
from ..story.state import Story
from .calendar import Calendar
from .codec import Codec, Json, ShapeError, codec
from .page import Page
from .versions import SAVE_FORMAT, STEPS, upgraded

TAGS = (
    (CardShare, "card"), (SubMix, "mix"),
    (AtLeast, "at_least"), (AtMost, "at_most"), (AfterTime, "after_time"),
    (StoreValue, "store"), (SkillLevel, "level"), (CardCount, "count"), (Unlocked, "unlocked"), (Running, "running"),
    (LaneRules, "lane_rules"),
)
"""The word a saved value of each class carries where it could be one of several. Released words stay."""


class SaveFormatError(ValueError):
    """Not a save, or one of a later release than this one."""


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
    return json.dumps(save_codec().write(save), ensure_ascii=False, separators=(",", ":"))


def decode(text: str) -> Save:
    """Raises SaveFormatError. An id the catalogue has lost is kept as it is, and nothing reads it."""
    try:
        return save_codec().read(upgraded(document(text), STEPS, SAVE_FORMAT), "save")
    except ShapeError as e:
        raise SaveFormatError(str(e)) from e


def document(text: str) -> dict[str, Json]:
    """The JSON object, its `format` one this build can read."""
    try:
        doc: object = json.loads(text, object_pairs_hook=_once, parse_float=_no_part, parse_constant=_no_part)
    except (ValueError, RecursionError) as e:
        raise SaveFormatError(f"not a save: {e}") from e
    if not isinstance(doc, dict):
        raise SaveFormatError("not a save: no object")
    found = cast(dict[str, Json], doc)
    at = found.get("format")
    if type(at) is not int or at < 1:
        raise SaveFormatError("not a save: no format")
    if at > SAVE_FORMAT:
        raise SaveFormatError(f"the save is in format {at}, and this build reads up to {SAVE_FORMAT}")
    return found


def _once(pairs: list[tuple[str, Json]]) -> dict[str, Json]:
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a name is there twice")
    return out


def _no_part(text: str) -> NoReturn:
    raise ValueError(f"{text} isn't a whole number, and every number in a save is")
