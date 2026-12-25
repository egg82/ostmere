"""The records of the stretches open now, laid out the way a visit asks for them. Made again only when a stretch opens or closes."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from functools import cached_property

from sheet_model import FILES, Record, Sheet, story_order

Slot = list[list[Record]]
"""The lines of one place, a list of versions for each `seq` in order."""
ONCE = ("chatter", "nag", "journal", "screen")
"""The slots that say each of their lines once in a game. The same `seq` in two stretches is two lines there."""
WAITING = 3
"""The `seq` of the coming-home scene that says what is waiting."""


def _slot(lines: Iterable[Record]) -> Slot:
    by_seq = defaultdict[int, list[Record]](list)
    for line in lines:
        by_seq[line["seq"]].append(line)
    return [by_seq[n] for n in sorted(by_seq)]


class Book:
    def __init__(self, sheets: list[Sheet]) -> None:
        self.sheets = sheets
        self.records = {k: [r for s in sheets for r in s[k]] for k in FILES}
        self.named: dict[str, Record] = {}
        lines, latest = defaultdict[str, list[Record]](list), dict[str, list[Record]]()
        coming_home: dict[int, list[Record]] = {}
        once: dict[str, Slot] = {where: [] for where in ONCE}
        for sheet in sheets:
            own = defaultdict[str, list[Record]](list)
            for line in sheet["lines"]:
                own[line["in"]].append(line)
                self.named.setdefault(line["id"], line)
            for where, mine in own.items():
                lines[where] = mine + lines[where] if where.startswith("long_work:") else lines[where] + mine
                if where == "goal" or where.startswith("built:"):
                    latest[where] = mine
            for where in ONCE:
                once[where] += _slot(own[where])
            coming_home |= {versions[0]["seq"]: versions for versions in _slot(own["return"])}
        self.slots = {where: _slot(mine) for where, mine in (lines | latest).items()} | once
        self.slots["return"] = [coming_home[n] for n in sorted(coming_home)]
        """A later stretch takes over only the `seq` it has lines for, so the openers carry on."""
        self.waiting = [coming_home[n] for n in coming_home if n == WAITING]
        self.landing = defaultdict[str, list[Record]](list)
        for beat in self.records["beats"]:
            self.landing[beat["lands"]].append(beat)
        self.ordinary = [b for b in self.records["beats"] if not b.get("at_once")]
        self.at_once = [b for b in self.records["beats"] if b.get("at_once")]
        self._chatter: dict[int, dict[str, int]] = {}
        self._having: dict[str, list[Record]] = {}

    @cached_property
    def called(self) -> dict[str, list[Record]]:
        """The records that give each person a name on screen, the latest stretch's first."""
        out = defaultdict[str, list[Record]](list)
        for person in (p for sheet in reversed(self.sheets) for p in sheet["people"] if "name" in p):
            out[person["person"]].append(person)
        return dict(out)

    def states(self, key: str) -> list[Record]:
        """The states that have this field, such as `hushes`, and something in it."""
        if key not in self._having:
            self._having[key] = [s for s in self.records["states"] if s.get(key)]
        return self._having[key]

    def chatter(self, act: int) -> dict[str, int]:
        """Each line of an act's chatter, and how late its stretch comes."""
        if act not in self._chatter:
            self._chatter[act] = {x["id"]: n for n, s in enumerate(self.sheets) if story_order(s.id)[0] == act
                                  for x in s["lines"] if x["in"] == "chatter"}
        return self._chatter[act]
