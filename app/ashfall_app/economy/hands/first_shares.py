"""What a rate on a card's first share of the player's day does to the saved mixes (rulings 394 and 395; format.md, "Rates")."""
import math
from collections.abc import Container, Iterator, Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import count

from ...design.effects import CardTarget, Effect
from ...design.ids import PLAYER, CrewId
from ...engine.core.ids import CardId, MixId
from ..shares import NONE, WHOLE
from ..state import CardShare, Day, Economy, Mix, MixShare, Part, TapRule
from ..stores import Town
from ..saying.mix_names import parts_in
from .mixes import retired

ALL = 10_000
CREW_STARTS = {CrewId("n1"): CardId("n1_forage")}
"""The one job that a crew starts on, as a mix that the player can change. No field in the sheets says so."""


def start_crews(town: Town) -> Economy:
    """A crew whose day nobody has set gets its start, once: it has a day from then on."""
    economy = town.economy
    for crew, name in CREW_STARTS.items():
        card = town.plan.catalogue.cards.get(name)
        if crew not in economy.days and card and town.facts.holds(card.when) and not retired(town, name):
            ident = fresh({m.id for m in economy.mixes}, name)
            mix = Mix(ident, "", (CardShare(name, ALL),))
            economy = replace(economy, mixes=(*economy.mixes, mix), days={**economy.days, crew: Day(ident, given=True)})
    return economy


def start_with(town: Town, effect: Effect) -> Economy:
    """Each mix that the player runs, by choice or by a rule, has the card at that much of their day or more, or with 0 not at all. With
    none chosen they get one with this line alone. Rates on one card are one setting: each acts as it comes to hold, and lets the others
    act again."""
    economy, target, day = town.economy, effect.within[0], town.economy.days.get(PLAYER, Day(None))
    assert isinstance(target, CardTarget) and isinstance(effect.amount, Fraction)
    least = int(effect.amount * 100)
    own = _Own(economy, target.card, least)
    active = own.of(day.active) if day.active is not None and day.active in own.mixes else None
    made = active is None and bool(least)
    if made:
        active = own.new(target.card, "", (CardShare(target.card, least),))
    rules = tuple(rule if isinstance(rule, TapRule) else replace(rule, mix=own.of(rule.mix)) for rule in day.rules)
    days = economy.days if (active, rules) == (day.active, day.rules) else {**economy.days, PLAYER: replace(day, active=active, rules=rules, given=made or day.given)}
    others = {e.id for e in town.plan.first_shares if e.within == effect.within}
    spent = {**{e: n for e, n in economy.spent.items() if e not in others}, effect.id: 1}
    return replace(economy, mixes=tuple(own.mixes.values()), days=days, spent=spent)


@dataclass
class _Own:
    """The player's mixes as they are written. One that anybody else runs too, or that is inside one they run, is left as it was, and the
    player gets a copy."""

    economy: Economy
    card: CardId
    least: int
    mixes: dict[MixId, Mix] = field(init=False)
    done: dict[MixId, MixId] = field(default_factory=dict[MixId, MixId])
    """What stands for each now."""

    def __post_init__(self) -> None:
        self.mixes = {m.id: m for m in self.economy.mixes}
        self.runs = frozenset(_named(self.economy.days.get(PLAYER, Day(None))))
        self.theirs = others_mixes(self.economy)

    def new(self, name: str, words: str, parts: tuple[Part, ...]) -> MixId:
        ident = fresh(self.mixes, name)
        self.mixes[ident] = Mix(ident, words, parts)
        return ident

    def of(self, mix: MixId) -> MixId:
        """The player's own form of it, once those inside it have theirs."""
        if mix in self.done or mix not in self.mixes:
            return self.done.get(mix, mix)
        self.done[mix], was = mix, self.mixes[mix]
        parts = self._with(mix, tuple(replace(p, mix=self.of(p.mix)) if isinstance(p, MixShare) else p for p in was.parts))
        if parts != was.parts and mix in self.theirs:
            self.done[mix] = self.new(mix, was.name, parts)
        elif parts != was.parts:
            self.mixes[mix] = replace(was, parts=parts)
        return self.done[mix]

    def _with(self, mix: MixId, parts: tuple[Part, ...]) -> tuple[Part, ...]:
        if not self.least:
            return tuple(p for p in parts if not (isinstance(p, CardShare) and p.card == self.card))
        return self._raised(parts) if mix in self.runs else parts

    def _on_it(self, part: Part) -> Fraction:
        """How much of a part is the card's already."""
        if isinstance(part, CardShare):
            return WHOLE if part.card == self.card else NONE
        inner = parts_in({m.id: m.parts for m in self.mixes.values()}, part.mix, WHOLE, ())
        return sum((n for card, n in inner if card == self.card), NONE)

    def _raised(self, parts: tuple[Part, ...]) -> tuple[Part, ...]:
        """Idle time goes first, and then the last of the mix."""
        out, on_it = list(parts), [self._on_it(p) for p in parts]
        wants = self.least - sum((p.share_bp * n for p, n in zip(parts, on_it, strict=True)), NONE)
        if wants <= 0:
            return parts
        more = min(math.ceil(wants), ALL - sum(p.share_bp for p in parts))
        wants -= more
        for i in reversed(range(len(out))):
            if wants > 0 and on_it[i] < 1:
                less = min(out[i].share_bp, math.ceil(wants / (1 - on_it[i])))
                out[i], more, wants = replace(out[i], share_bp=out[i].share_bp - less), more + less, wants - less * (1 - on_it[i])
        at = next((i for i, p in enumerate(out) if isinstance(p, CardShare) and p.card == self.card), None)
        if at is None:
            out.append(CardShare(self.card, more))
        else:
            out[at] = replace(out[at], share_bp=out[at].share_bp + more)
        return tuple(p for p in out if p.share_bp)


def others_mixes(economy: Economy) -> frozenset[MixId]:
    """The mixes that somebody besides the player runs, by choice or by a rule, and those inside them."""
    mixes = {m.id: m for m in economy.mixes}
    return frozenset(inner for who, day in economy.days.items() if who != PLAYER for mix in _named(day) for inner in _inside(mixes, mix, ()))


def _inside(mixes: Mapping[MixId, Mix], mix: MixId, outer: tuple[MixId, ...]) -> Iterator[MixId]:
    if mix in mixes and mix not in outer:
        yield mix
        for part in mixes[mix].parts:
            if isinstance(part, MixShare):
                yield from _inside(mixes, part.mix, (*outer, mix))


def fresh(mixes: Container[str], name: str) -> MixId:
    """The id of a mix that the game makes, by the card or the mix it is made for."""
    return next(MixId(ident) for n in count(1) if (ident := f"{name}.{n}") not in mixes)


def _named(day: Day) -> tuple[MixId, ...]:
    return (*([day.active] if day.active is not None else ()), *(rule.mix for rule in day.rules if not isinstance(rule, TapRule)))
