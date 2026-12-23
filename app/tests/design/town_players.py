"""Random players for the town picture: each fact the records' own conditions name is given one of the values they ask about.
No playthrough: a player is a set of facts. They need not be players the story can make."""
import random
from collections import defaultdict
from collections.abc import Iterable

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Condition, Fact, Join, Name, Not, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PersonId
from ashfall_app.design.records import Screen
from ashfall_app.design.sides import parts, words
from ashfall_app.engine.core.ids import CardId

AT_HOME = 0.85
"""How often somebody who may be in town is. A full town is where a spot runs out."""


class _Drawn:
    """A save that holds just these facts."""

    def __init__(self, facts: dict[Name, Value | frozenset[str]]) -> None:
        self._facts = facts
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self._facts.get(name)

    def busy(self, person: PersonId) -> CardId | None:
        return None


def _atoms(when: Condition) -> Iterable[Atom]:
    if isinstance(when, Atom):
        yield when
    else:
        for part in (when.part,) if isinstance(when, Not) else when.parts:
            yield from _atoms(part)


def _asked(made: Catalogue, people: list[Screen]) -> Iterable[Condition]:
    for record in people:
        yield record.when
        for side in ("day", "night"):
            yield from (case.when for case in words(parts(record.fields.get(side)).get("spot")))
    for cases in made.people.values():
        yield from (case.when for case in cases)


def _tried(fact: Fact, values: list[Value]) -> list[Value | frozenset[str]]:
    """Who is on a job is a set of them; anything else may also never have been set."""
    if fact is Fact.SENT:
        return [frozenset(), *(frozenset({str(v)}) for v in values if isinstance(v, str))]
    return [None, *values]


def domains(made: Catalogue) -> dict[Name, list[Value | frozenset[str]]]:
    """Each name that decides where somebody is, down through worked-out states and waiting scenes, with what to try."""
    people = [s for s in made.screens if s.kind == "people"]
    seen: dict[Name, set[Value]] = defaultdict(set)
    waiting: list[Condition] = [*_asked(made, people), Join(True, ())]
    followed = set[Name]()
    while waiting:
        for atom in _atoms(waiting.pop()):
            name = (atom.fact, atom.name)
            against = atom.against
            seen[name].update((against - 1, against, against + 1) if isinstance(against, int) else (against,) if against else (True,))
            if name in followed:
                continue
            followed.add(name)
            if atom.fact is Fact.STATE:
                waiting += [case.when for case in made.rules.get(atom.name, ())]
            if atom.fact is Fact.WAITS:
                waiting.append(made.whens[atom.name])
    return {name: _tried(name[0], sorted(values, key=repr)) for name, values in seen.items()
            if name[0] not in (Fact.WAITS, Fact.OPENED) and not (name[0] is Fact.STATE and name[1] in made.rules)}


def player(made: Catalogue, found: dict[Name, list[Value | frozenset[str]]], stretch: int, chance: random.Random) -> KeptFacts:
    """Somebody in the `stretch`th stretch: it and those before have opened, and no scene or card of a later one has happened."""
    order = {s.id: s.order for s in made.stretches}
    later = {(Fact.SEEN, str(i)) for i, b in made.beats.items() if order[b.stretch] > stretch}
    later |= {(fact, str(i)) for i, c in made.cards.items() if order[c.stretch] > stretch for fact in (Fact.DONE, Fact.STAGE)}
    values: dict[Name, Value | frozenset[str]] = {
        name: "town" if "town" in tried and chance.random() < AT_HOME else chance.choice(tried)
        for name, tried in found.items() if name not in later}
    values |= {(Fact.OPENED, str(s.id)): s.order <= stretch for s in made.stretches}
    return KeptFacts(made.rules, made.whens, _Drawn(values))
