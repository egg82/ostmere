"""Why a rule that is on taps nothing, on the wire (contract/cards/rule-blocked.txt, "Rule blocked"; re-exported from models.py)."""
from enum import StrEnum

from pydantic import BaseModel


class BlockedBy(StrEnum):
    PAUSED = "paused"
    """The rule's card holds a dry pause: `store`, an input of it, ran dry, and its tap waits for the store to be back at `resume_at`."""
    SPENT = "spent"
    """As paused, but nothing in play can make `store` again."""


class RuleBlocked(BaseModel):
    why: BlockedBy
    store: str
    resume_at: int
    """The quantity of `store`, in the store's own scale, at which the pause lifts."""
