"""What comes only after a role's cast (api/contract/town/casting.txt, "CASTING", "Text" (c) and (d)): the owners gated on
a feature of the role or on an unlock every giver of which is the casting outcome or such an owner, read to a fixed point.
Pure; cast_checks.py reads it."""
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...entries.entries import ConditionEntry, UnlockEntry

if TYPE_CHECKING:
    from ...schema import Opening

type Key = tuple[str, str]


def after_owners(o: "Opening", role: str, features: set[str]) -> set[str]:
    """The owners ("card x", "trigger x", "offer x", "answer x", "aim x") whose texts can show only once `role` is cast.
    The casting outcome gives what comes after the cast; its owner's own texts are not among them (an answer's label shows
    before it is given)."""
    givers = _givers(o)
    start = {(u.unlock_kind, u.id) for u in o.start}
    keys: set[Key] = {("feature", f) for f in features}
    casting = set(_casting(o, role))
    gated: set[str] = set()
    while True:
        keys |= {k for k, gs in givers.items() if k not in start and gs and gs <= gated | casting}
        grown = _gated(o, keys)
        if grown == gated:
            return gated
        gated = grown


def _casting(o: "Opening", role: str) -> Iterable[str]:
    yield from (f"trigger {t.id}" for t in o.triggers if any(c.role == role for c in t.outcome.casts))
    yield from (f"answer {a.id}" for x in o.offers for a in x.answers if any(c.role == role for c in a.outcome.casts))


def _givers(o: "Opening") -> dict[Key, set[str]]:
    """Each unlock with the owners whose outcomes give it; an answer's and an offer's unlocks are given by its offer."""
    out: dict[Key, set[str]] = {}

    def give(owner: str, unlocks: Iterable[UnlockEntry]) -> None:
        for u in unlocks:
            out.setdefault((u.unlock_kind, u.id), set()).add(owner)

    for c in o.cards:
        give(f"card {c.id}", (*c.outcome.unlocks, *c.finished.unlocks))
    for t in o.triggers:
        give(f"trigger {t.id}", t.outcome.unlocks)
    for x in o.offers:
        for a in x.answers:
            give(f"answer {a.id}", a.outcome.unlocks)
            out.setdefault(("answer", a.id), set()).add(f"offer {x.id}")
        out.setdefault(("answered", x.id), set()).add(f"offer {x.id}")
        out.setdefault(("offer", x.id), set()).add(f"offer {x.id}")
    return out


def _gated(o: "Opening", keys: set[Key]) -> set[str]:
    """The owners a condition or `after` of theirs puts after `keys`."""
    def reads(c: ConditionEntry) -> bool:
        if c.test != "at_least" or c.value < 1 or c.id is None:
            return False
        if c.subject_kind == "unlocked":
            return (c.unlock_kind or "", c.id) in keys
        return c.subject_kind in ("card_count", "running") and ("card", c.id) in keys

    owners = {f"card {c.id}" for c in o.cards if ("card", c.id) in keys or any(map(reads, c.requires))}
    owners |= {f"trigger {t.id}" for t in o.triggers if any(map(reads, (t.when, *t.requires)))}
    owners |= {f"aim {a.id}" for a in o.aims if a.after is not None and (a.after.unlock_kind, a.after.id) in keys}
    for x in o.offers:
        if any(map(reads, (x.gate, *x.requires))):
            owners |= {f"offer {x.id}", *(f"answer {a.id}" for a in x.answers)}
    return owners
