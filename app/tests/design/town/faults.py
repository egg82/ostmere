"""SC59's list for one player at one time: who shares a full spot, who has no place, who has no pose row."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Facts
from ashfall_app.game.town.figures import Lost, Stand, seated, standing

type Fault = tuple[str, str, str]
"""Why (`full`, or a `Lost`'s name), the person, and the spot where the spot is full."""


class Town:
    def __init__(self, made: Catalogue) -> None:
        self.roster = dict(made.people)
        of = {kind: [s for s in made.screens if s.kind == kind] for kind in ("people", "spots", "poses")}
        self.people, self.spots, self.poses = of["people"], of["spots"], of["poses"]
        self.pictures = sorted({str(s.fields["picture"]) for s in self.spots if s.fields["picture"] is not None})
        self._full: dict[tuple[tuple[str, str], ...], list[Fault]] = {}

    def faults(self, facts: Facts) -> set[Fault]:
        """By day and by night. `Lost.WAITS` is in it too, so that whoever reads it can count those apart."""
        out: set[Fault] = set()
        for side in ("day", "night"):
            everyone = standing(self.roster, facts, side, self.people, self.spots, self.poses)
            out |= {(got.name, person, "") for person, got in everyone.items() if isinstance(got, Lost)}
            where = tuple((person, got.spot) for person, got in everyone.items() if isinstance(got, Stand))
            if where not in self._full:
                self._full[where] = [("full", person, spot) for picture in self.pictures
                                     for person, spot in seated(everyone, picture, (), self.spots).unseated]
            out.update(self._full[where])
        return out
