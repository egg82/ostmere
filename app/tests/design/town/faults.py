"""SC59's list for one player at one time: who shares a full spot, who has no place, who has no pose row."""
from collections.abc import Iterable

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.town import work_spot
from ashfall_app.game.town.figures import Lost, Stand, seated, standing, whereabouts
from ashfall_app.game.town.pieces import shut_of

type Fault = tuple[str, str, str]
"""Why (`full`, or a `Lost`'s name), the person, and the spot where the spot is full."""


class Town:
    def __init__(self, made: Catalogue) -> None:
        self.made, self.here = made, whereabouts(made)
        of = {kind: [s for s in made.screens if s.kind == kind] for kind in ("people", "spots", "poses")}
        self.people, self.spots, self.poses = of["people"], of["spots"], of["poses"]
        self.pictures = sorted({str(s.fields["picture"]) for s in self.spots if s.fields["picture"] is not None})
        self._full: dict[tuple[frozenset[str], tuple[tuple[str, str, bool], ...]], list[Fault]] = {}

    def works(self, facts: KeptFacts) -> set[str]:
        """Each person's possible work: the spot of each card that is open and not finished. Anybody may have hands on any."""
        open_: Iterable[CardId] = (ident for ident, card in self.made.cards.items()
                                   if card.spot and facts.holds(card.when) and not facts.value((Fact.DONE, ident)))
        return {spot for ident in open_ if (spot := work_spot(self.made, facts, (ident,))) is not None}

    def faults(self, facts: KeptFacts) -> set[Fault]:
        """By day and by night: with nobody at work, with everybody at one spot's work, and with everybody there but one
        whose idle spot it is."""
        out: set[Fault] = set()
        shut = shut_of(self.spots, facts)
        for side in ("day", "night"):
            idle = self._standing(facts, side, None)
            out |= self._of(idle, shut)
            for work in self.works(facts):
                busy = self._standing(facts, side, work)
                out |= self._of(busy, shut)
                for person, got in idle.items():
                    there = busy.get(person)
                    if isinstance(got, Stand) and isinstance(there, Stand) and there.at_work and got.spot == there.spot:
                        out |= self._of({**busy, person: got}, shut)
        return out

    def _standing(self, facts: KeptFacts, side: str, work: str | None) -> dict[PersonId, Stand | Lost]:
        each = {} if work is None else dict.fromkeys(self.here, work)
        return standing(self.here, facts, side, self.people, self.spots, self.poses, each)

    def _of(self, everyone: dict[PersonId, Stand | Lost], shut: frozenset[str]) -> set[Fault]:
        lost = {(got.name, str(person), "") for person, got in everyone.items() if isinstance(got, Lost)}
        where = tuple((person, got.spot, got.at_work) for person, got in everyone.items() if isinstance(got, Stand))
        if (shut, where) not in self._full:
            self._full[shut, where] = [("full", person, spot) for picture in self.pictures
                                 for person, spot in seated(everyone, picture, (), self.spots, shut=shut).unseated]
        return lost.union(self._full[shut, where])
