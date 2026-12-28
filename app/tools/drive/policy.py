"""Who is playing. A JSON file holds any of the fields; the rest keep these."""
import json
import random
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, Literal


@dataclass(frozen=True)
class Policy:
    seed: int = 1
    """Of the random picks. Each is drawn from it and the thing picked for, so a start from a save picks the same."""
    game_seed: int = 1
    second_of_day: int = 43_200
    """The player's own clock as the game begins."""
    answers: dict[str, str] = field(default_factory=dict[str, str])
    """Question id to answer id."""
    default: Literal["first", "last", "random"] = "first"
    """For a question `answers` doesn't name, or whose named answer isn't open."""
    jobs: Literal["goal", "random"] = "goal"
    """`goal`: what eases a need, then leads to the goal, then fills the emptiest store."""
    visit_hours: tuple[int, ...] = (8, 12, 18, 22)
    stay_s: int = 1_200
    goal_taps: int = 8
    """How often Next repeats a tap of the goal's."""
    own_rules: tuple[str, ...] = ("damp_wood", "dry_wood", "meals")
    """Stores the player sets a rule of their own on."""
    prefer: tuple[str, ...] = ("cook_pot",)
    """Makers tried first for such a rule."""
    rules_off: tuple[str, ...] = ()
    """Stores whose rules the player takes off."""
    rules_until: dict[str, int] = field(default_factory=dict[str, int])
    """Store to the share (of 10000) at which its rules let go."""
    stuck_after: int = 8
    """Visits in a row that show nothing new."""

    def pick[T](self, how: str, options: list[T], *what: object) -> T:
        if how == "random":
            return random.Random(f"{self.seed}:{what}").choice(options)
        return options[0 if how != "last" else -1]


def _held(value: Any) -> Any:
    """A JSON list as the tuple a frozen policy holds."""
    items: Any = value
    return tuple(items) if isinstance(value, list) else value


def load(path: Path | None) -> Policy:
    doc: dict[str, Any] = {} if path is None else json.loads(path.read_text())
    unknown = set(doc) - {f.name for f in fields(Policy)}
    if unknown:
        raise ValueError(f"no such policy fields: {sorted(unknown)}")
    return Policy(**{k: _held(v) for k, v in doc.items()})
