"""The sounds of the page's own buttons (presses.jsonl, SC87)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Press:
    on: str
    """`press`, `refused`, `done` or `skill:<skill>`."""
    pieces: tuple[str, ...]
    """Recordings, parts of one sound."""
