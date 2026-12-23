"""A search for a world in which a condition comes out one way, since a plain random world seldom meets a long `&`.

Every raw atom limits one name, so the search keeps what each name may still be and branches only at an `|` and at which
rule gives a worked-out state. Run to the end it is exhaustive: no answer then means that no save can give that outcome.
Only the reader judges what a world found this way gives, so a fault here can lose coverage and can't make two evaluators
agree."""
import random
from collections.abc import Iterator

import sheet_conditions as reader
from sheet_model import Value

from tests.design.worlds import Domain, Key, One

type Goals = tuple[tuple[reader.Node, bool], "Goals"] | None
type Limits = dict[Key, list[Value]]


class OutOfSteps(Exception):
    pass


class Search:
    def __init__(self, domain: Domain, rng: random.Random, steps: int) -> None:
        self.domain, self.rng, self.steps = domain, rng, steps

    def solve(self, goals: Goals, limits: Limits) -> Limits | None:
        """Limits under which every goal comes out as asked, or None if there are none."""
        while goals is not None:
            self.steps -= 1
            if self.steps < 0:
                raise OutOfSteps
            (node, way), goals = goals
            if isinstance(node, reader.Not):
                goals = ((node.part, not way), goals)
            elif isinstance(node, reader.Join) and node.every == way:
                for part in reversed(node.parts):
                    goals = ((part, way), goals)
            elif isinstance(node, reader.Join):
                return self._either((((part, way), goals) for part in self.rng.sample(node.parts, len(node.parts))), limits)
            elif node.kind == "waits" or (node.kind == "state" and node.name in self.domain.design.reader.rules):
                return self._either(self._worked(node, way, goals), limits)
            else:
                narrowed = self._narrow(node, way, limits)
                if narrowed is None:
                    return None
                limits = narrowed
        return limits

    def _either(self, branches: Iterator[Goals], limits: Limits) -> Limits | None:
        for goals in branches:
            found = self.solve(goals, limits)
            if found is not None:
                return found
        return None

    def _worked(self, atom: reader.Atom, way: bool, goals: Goals) -> Iterator[Goals]:
        """The ways a `waits:` or a worked-out state can come out as the atom asks."""
        base = self.domain.design.reader
        if atom.kind == "waits":
            unseen, when = reader.Atom("seen", atom.name), reader.parse(base.whens[atom.name])
            if way:
                yield (unseen, False), ((when, True), goals)
            else:
                yield (unseen, True), goals
                yield (when, False), goals
            return
        rules = base.rules[atom.name]
        gives = [n for n, rule in enumerate(rules) if atom.holds(One(rule["value"])) == way]
        gives += [len(rules)] if atom.holds(One(None)) == way else []
        for pick in self.rng.sample(gives, len(gives)):
            after = goals
            for rule in rules[pick:pick + 1]:
                after = (reader.parse(rule["when"]), True), after
            for rule in reversed(rules[:pick]):
                after = (reader.parse(rule["when"]), False), after
            yield after

    def _narrow(self, atom: reader.Atom, way: bool, limits: Limits) -> Limits | None:
        key = ({"done": "stage", "party": "sent"}.get(atom.kind, atom.kind), atom.name)
        full = self.domain.design.reader.full.get(atom.name, 0)

        def gives(value: Value) -> bool:
            if atom.kind == "done":
                return 0 < full <= int(str(value))
            if atom.kind == "party":
                assert isinstance(value, list)
                return atom.holds(One(len(value)))
            return atom.holds(One(value))

        left = [v for v in limits.get(key, self.domain.values(key)) if gives(v) == way]
        if not left:
            return None
        out = limits | {key: left}
        return self._dated(atom.name, out) if atom.kind in ("days", "visited") else out

    def _dated(self, name: str, limits: Limits) -> Limits | None:
        """`days:` and `visited:` have a value or none together."""
        keys = (("days", name), ("visited", name))
        days, visits = (limits.get(key, self.domain.values(key)) for key in keys)
        if None not in days or None not in visits:
            days, visits = ([v for v in values if v is not None] for values in (days, visits))
        elif days == [None] or visits == [None]:
            days, visits = [None], [None]
        return limits | {keys[0]: days, keys[1]: visits} if days and visits else None
