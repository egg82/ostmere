"""poses.jsonl names a person's state for each pose the sheets ask; this is what a state's name is."""
from __future__ import annotations

import re


def state_of(picture: str) -> str:
    """The state a written picture is one view of: without the side it is seen from, the walk's frames as "walking"."""
    name = re.sub(r"(^|_)(front|left|right|back)_[1-3]$", r"\1walking", picture)
    return re.sub(r"_((front|left|right|back)|[1-9])$", "", name)
