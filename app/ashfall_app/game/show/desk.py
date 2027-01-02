"""What every part of a view reads: the save as it may be shown, its facts, the economy at this instant and the sheets' words."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cached_property, lru_cache

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.compile.leads import said_leads
from ...design.conditions import ALWAYS, Case, Condition, Facts
from ...design.facts import KeptFacts
from ...design.ids import OPENING, PersonId, PlaceId, SumId
from ...design.parts.tap import Lead
from ...design.records import Blank, Line, Slot
from ...design.effects import Effect
from ...design.saying.sums import Numbers
from ...design.saying.versions import versions
from ...design.scenes.moves import Held
from ...design.sides import listed, parts
from ...design.until_change.same import Same
from ...economy.cards import is_open, state_of
from ...economy.changes import held
from ...economy.changes import price as due
from ...economy.hands.mixes import retired
from ...economy.loop import Instant, Loop
from ...economy.stages import TOWN as TOWN, finished, goes, unlisted
from ...economy.stores import Town, shut
from ...engine.core.ids import CardId, LineKey, StoreId
from ...story.lines import UNKNOWN, TELLING, fill
from ...story.reading import Working
from ..blanks import numbers
from ..drawn import Light, Picture
from ..known import FromEconomy, Seam
from ..save import Save
from ..town.telling import in_order
from ..told import Beside, LinkTo
from ..town import picture, town_light
from ..town.figures import looks_of
from ..town.met import met
from ..town.now import now_of
from .before import before, unread
from .own import own_words




class Words:
    """The catalogue's lines and the page's own words, by id."""

    def __init__(self, catalogue: Catalogue) -> None:
        self.lines: Mapping[LineKey, Line] = {line.id: line for lines in catalogue.lines.values() for line in lines}
        self.seats: Mapping[LineKey, tuple[Slot | str, Fraction]] = {line.id: (where, line.seq) for where, lines in catalogue.lines.items() for line in lines}
        """Where each line plays. All the lines of one seat are versions of one another."""
        self.own: Mapping[str, str] = {s.id: str(s.fields.get("plural") or s.fields["text"]) for s in catalogue.screens if s.kind == "ui-words"}
        self.one_of = {s.id.removeprefix("item:"): str(s.fields["text"]) for s in catalogue.screens if s.kind == "ui-words" and s.id.startswith("item:") and "plural" in s.fields}
        self.causes: dict[str, list[tuple[Condition, str]]] = {}
        """A word that changes later has a row for each time, in the order they are written."""
        self.lasting: dict[str, tuple[Condition, str]] = {}
        """Each cause's first text once its stretch has ended, for a rate that goes on past it (524)."""
        ends = {s.id: s.ends for s in catalogue.stretches}
        for s in catalogue.screens:
            if s.kind == "ui-words" and s.id.startswith("cause:"):
                self.causes.setdefault(s.id.partition(":")[2], []).append((s.when, str(s.fields["text"])))
                if s.stretch in ends:
                    self.lasting.setdefault(s.id.partition(":")[2], (ends[s.stretch], str(s.fields["text"])))
        self.claims = frozenset(s.id.removeprefix("item:") for s in catalogue.screens if s.kind == "ui-words" and s.fields.get("comes_by") == "claim")
        """Hours, places and carts: they are no store to the player (525)."""
        self.page = own_words(catalogue)
        self.people = catalogue.named
        self.looks, self.drawn = looks_of(catalogue.screens)
        self.pages = tuple(s for s in catalogue.screens if s.kind == "pages")
        self.standing = _standing(catalogue)
        """The words that stand on each page while their `when` holds (SC32)."""
        self.files = tuple(s for s in catalogue.screens if s.kind == "files")
        self.season_card = tuple(s for s in catalogue.screens if (s.kind, s.id) == ("screen", "season_card"))
        self.map_opens = tuple(s for s in catalogue.screens if (s.kind, s.id) == ("screen", "map_opens"))
        self.beside: Mapping[LineKey, Beside] = {
            LineKey(str(line)): Beside(LinkTo(kind), str(name))
            for s in catalogue.screens if s.kind == "screen" and "beside" in s.fields
            for kind, name in parts(s.fields["beside"]).items()
            for line in listed(s.fields.get("lines"))}
        """What each note's line stands beside (SC53)."""
        self.note_leads: Mapping[LineKey, Lead | None] = {
            LineKey(str(line)): said_leads(parts(s.fields["leads"]) or None)
            for s in catalogue.screens if s.kind == "screen" and "leads" in s.fields
            for line in listed(s.fields.get("lines"))}
        """Of the notes whose record says where they lead (SC2); the rest lead to what they stand beside."""


def _standing(catalogue: Catalogue) -> Mapping[str, tuple[tuple[Condition, Line], ...]]:
    said = {s.id.removeprefix("screen:"): s for s in catalogue.screens if s.kind == "ui-words" and s.id.startswith("screen:")}
    out: dict[str, tuple[tuple[Condition, Line], ...]] = {}
    for s in catalogue.screens:
        if s.kind == "screen" and "page" in s.fields:
            row = said[s.id.rpartition("/")[2]]
            blanks = {name: Blank((Case(ALWAYS, SumId(str(own))),), "") for name, own in parts(row.fields.get("fills", {})).items()}
            line = Line(LineKey(row.id), s.stretch, Slot.SCREEN, Fraction(0), TELLING, ALWAYS, str(row.fields["text"]), blanks, {})
            out[str(s.fields["page"])] = (*out.get(str(s.fields["page"]), ()), (s.when, line))
    return out


class _ById:
    def __init__(self, catalogue: Catalogue) -> None:
        self.catalogue = catalogue

    def __hash__(self) -> int:
        return id(self.catalogue)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _ById) and other.catalogue is self.catalogue


def first_day(save: Save) -> bool:
    """The opening is on, and nothing after it has opened."""
    return save.story.opened == frozenset({OPENING})


@lru_cache(maxsize=2)
def _words(key: _ById) -> Words:
    return Words(key.catalogue)


@dataclass(frozen=True)
class AtHand(FromEconomy):
    """What the economy knows, asked of the town that is already worked out."""

    town: Town

    def store(self, store: StoreId, facts: Facts) -> Held:
        return held(self.town, store)

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        return due(self.town, cost)


@dataclass(frozen=True)
class Desk:
    real: Save
    save: Save
    """As it was before the scenes nobody has read (SC7)."""
    catalogue: Catalogue
    work: Working
    seam: Seam

    @property
    def facts(self) -> KeptFacts:
        return self.work.facts

    @cached_property
    def held(self) -> bool:
        return unread(self.real)

    @cached_property
    def words(self) -> Words:
        return _words(_ById(self.catalogue))

    @cached_property
    def at(self) -> Instant:
        return Loop(self.save.economy, self.catalogue, self.facts).now()

    @cached_property
    def turning(self) -> dict[int, tuple[Instant, dict[StoreId, int], dict[StoreId, int]]]:
        """Of each town that a store's time has been asked of, when the jobs' changes move each store: worked out once a view."""
        return {}

    @cached_property
    def known(self) -> "AtHand":
        return AtHand(self.save.economy, self.catalogue, self.at.town)

    @cached_property
    def cards(self) -> tuple[Card, ...]:
        """Those on screen. While a scene is unread, one the player has never looked at may be the scene's, and waits."""
        looked = self.real.page.looked.cards
        return tuple(card for card in self.catalogue.cards.values() if self._shows(card) and (not self.held or card.id in looked))

    def _shows(self, card: Card) -> bool:
        town = self.at.town
        if unlisted(card) or retired(town, card.id):
            return False
        if goes(card):
            return is_open(town, card)
        return not finished(state_of(town.economy, card.id), card) and not shut(town, card) and self.facts.holds(card.when)

    @cached_property
    def light(self) -> Light:
        """The clock's, or the opening's own story's."""
        return town_light(self.catalogue, self.facts, self.save.calendar, self.save.economy.time)

    @cached_property
    def town_picture(self) -> Picture | None:
        """The roster isn't asked who is in it (ruling 521)."""
        return self.picture_of(TOWN)

    def picture_of(self, place: PlaceId) -> Picture | None:
        """A place's page, as it was before any scene nobody has read, in the light of the clock, or of the opening's own story."""
        told = replace(self.save.story, unshown=in_order(self.real.page, self.save.story.unshown))
        known = met(self.real.story, self.real.page, self.save.story, self.catalogue, None, on_screen=False)
        return picture(self.catalogue, self.facts, place, self.light, replace(now_of(self.catalogue, told, self.at), met=known))

    @cached_property
    def met(self) -> frozenset[PersonId]:
        return met(self.real.story, self.real.page, self.save.story, self.catalogue, self.town_picture)

    @cached_property
    def met_before(self) -> frozenset[PersonId]:
        """Those met without the scene that is on screen."""
        return met(self.real.story, self.real.page, self.save.story, self.catalogue, self.town_picture, on_screen=False)

    @property
    def first_day(self) -> bool:
        return first_day(self.save)

    @cached_property
    def stores(self) -> tuple[StoreId, ...]:
        """What the town has ever held, and what a card on screen asks for. A scene's gift alone opens none before it is read. A need is told
        by the states it brings, and is no store to the player. In the opening each opens by its own record."""
        if self.first_day:
            return tuple(s for s, when in self.catalogue.opens.stores.items() if self.facts.holds(when))
        there, looked = self.save.economy.stores, self.real.page.looked.stores
        asked = {store for card in self.cards for store in self.at.town.takes(self.at.town, card, None)}
        had = {s for s, seg in there.items() if not self.held or s in looked or seg.start_value}
        return tuple(sorted((had | asked) & self.catalogue.shown_stores))

    def text(self, line: Line) -> str:
        return fill(self.work, line)

    def card_name(self, card: CardId) -> str:
        return next(iter(self.texts(f"card:{card}")), "")

    def cause(self, name: str) -> str:
        """The last of its texts that holds."""
        text = next((text for when, text in reversed(self.words.causes.get(name, ())) if self.facts.holds(when)), "")
        ended = self.words.lasting.get(name)
        return text or (ended[1] if ended and self.facts.holds(ended[0]) else "")

    def texts(self, where: str) -> tuple[str, ...]:
        return tuple(self.text(line) for line in versions(self.catalogue, where, self.facts) if line.text)

    def card_texts(self, card: Card) -> tuple[str, ...]:
        """What it says under its name. Of a job at a share, a line whose number is of the share isn't said while there is none (1263)."""
        lines = self.texts(f"card:{card.id}")[1:]
        return tuple(line for line in lines if UNKNOWN not in line) if card.at_share else lines

    def line(self, key: LineKey) -> str:
        """A record names a line's first version (389). This is the one that holds. Empty: none does, or there is no such line."""
        seat = self.words.seats.get(key)
        if seat is None:
            return ""
        where, seq = seat
        return next((self.text(line) for line in versions(self.catalogue, where, self.facts) if line.seq == seq), "")


@dataclass(frozen=True, eq=False)
class _Asked:
    save: Save
    catalogue: Catalogue
    seam: Seam


def _same_desk(a: object, b: object) -> bool:
    return isinstance(a, _Asked) and isinstance(b, _Asked) and a.save is b.save and a.catalogue is b.catalogue and a.seam == b.seam


_DESK = Same[Desk](1, _same_desk)
"""A request ends on the save that its view is of, and asks of both whom the player has met."""


def desk(save: Save, catalogue: Catalogue, seam: Seam) -> Desk:
    return _DESK.of(_Asked(save, catalogue, seam), lambda: _laid(save, catalogue, seam))


def _laid(save: Save, catalogue: Catalogue, seam: Seam) -> Desk:
    was, work = before(save, catalogue, seam)
    work.numbers = kept(numbers(was, catalogue, seam), work.facts)
    return Desk(save, was, catalogue, work, seam)


def kept(asked: Numbers, facts: KeptFacts) -> Numbers:
    """Every line of a view reads the same facts, so the town is worked out for its numbers once and not for each blank."""
    one = asked(facts)
    return lambda other: one if other is facts else asked(other)
