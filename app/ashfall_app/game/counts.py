"""The count of actions, which keeps two pages on one save from undoing each other (EN78)."""
import hashlib
from dataclasses import replace
from enum import Enum

from .actions import Action
from .save import Save


class Claim(Enum):
    NEW = "new"
    REPEAT = "repeat"
    """The last action, sent again because its answer was lost. It is Done with the save as it is."""
    OLD = "old"
    """Refusal(STALE). The page draws the save as it now is, and the player chooses again."""


def claim(save: Save, action: Action, after: int) -> Claim:
    """`after` is the count the page drew from."""
    if after == save.actions:
        return Claim.NEW
    if after == save.actions - 1 and save.last_action == _mark(action):
        return Claim.REPEAT
    return Claim.OLD


def counted(save: Save, action: Action) -> Save:
    """After the action has been applied. A refused one isn't counted."""
    return replace(save, actions=save.actions + 1, last_action=_mark(action))


def _mark(action: Action) -> str:
    """Short, and the same for equal actions. A release that changes how one is written out only makes a repeat OLD."""
    return hashlib.sha256(repr(action).encode("utf-8", "backslashreplace")).hexdigest()[:16]
