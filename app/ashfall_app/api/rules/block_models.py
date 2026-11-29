"""Why a rule that is on taps nothing, on the wire (contract/cards/rule-blocked.txt, "Rule blocked"; re-exported from models.py)."""
from enum import StrEnum

from pydantic import BaseModel


class BlockedBy(StrEnum):
    MIX_PAUSED = "mix_paused"
    """The rule's card runs in the running mix and is paused: `store`, an input of it, ran dry, and its tap waits for the store to return."""
    MIX_SPENT = "mix_spent"
    """As mix_paused, but nothing in play can make `store` again."""


class RuleBlocked(BaseModel):
    why: BlockedBy
    store: str
