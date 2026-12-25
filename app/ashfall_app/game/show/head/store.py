"""One store as the page has it (SC46): what changes it, what would take from it, what went out and what raids take."""
import math
from collections.abc import Iterable
from fractions import Fraction

from ....design.conditions import Atom, Fact
from ....design.effects import CardTarget, Cause, PersonTarget
from ....design.ids import EffectId
from ....design.saying.words import digits
from ....economy.limits.held import gone_out
from ....economy.nights.raids import coming
from ....economy.settling.spans import reaches
from ....economy.stores import NO_CAP, STRIPS, cap
from ....engine.core.ids import CardId, StoreId
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ...screen import StoreView
from ..desk import Desk


def _added_up(named: tuple[tuple[str | None, int], ...], whole: int) -> tuple[tuple[str | None, int], ...]:
    """What rounding leaves of the rate goes on the largest row, so that they add up to it."""
    rest = whole - sum(by for _, by in named)
    if not named:
        return named
    at = max(range(len(named)), key=lambda n: abs(named[n][1]))
    return tuple((source, by + rest if n == at else by) for n, (source, by) in enumerate(named))


def _cause(d: Desk, source: str) -> str:
    """What a rate is shown as, so that the rates of one cause are one row. None for a person the player hasn't met, or a card
    they haven't seen."""
    effect = d.catalogue.effects.get(EffectId(source))
    named = effect.shown_as if effect else None
    match named:
        case Cause(word):
            return word if d.cause(word) else ""
        case PersonTarget(person):
            return person if person in d.met else ""
        case CardTarget(card=card):
            seen = any(c.id == card for c in d.cards) or d.facts.holds(Atom(Fact.DONE, card))
            return card if seen and d.texts(f"card:{card}") else ""
        case None:
            return ""


def _by_row(d: Desk, shown: set[CardId], rates: Iterable[tuple[str, Fraction]]) -> dict[str | None, Fraction]:
    """A card on screen is its own row, another source its cause's, and None is what has no name for the player."""
    of: dict[str | None, Fraction] = {}
    for source, by in rates:
        row = str(source) if source in shown else _cause(d, str(source)) or None
        of[row] = of.get(row, Fraction(0)) + by
    return of


def _wants(d: Desk, store: StoreId, shown: set[CardId]) -> tuple[tuple[str | None, int], ...]:
    """Of an empty store that somebody goes short of, what each taker would take of it."""
    takes = [line for line in d.at.table.lines if line.store == store and line.want < 0]
    if all(line.gets <= line.want for line in takes):
        return ()
    of = _by_row(d, shown, ((line.source, line.want) for line in takes))
    return tuple((row, math.floor(by * RATE_SCALE)) for row, by in of.items())


def store_view(d: Desk, store: StoreId) -> StoreView:
    economy, shown = d.save.economy, {c.id for c in d.cards}
    lines = [line for line in d.at.table.lines if line.store == store and line.gets]
    of = _by_row(d, shown, ((line.source, line.gets) for line in lines))
    rest = math.floor(of.pop(None, Fraction(0)) * RATE_SCALE)
    named = (*((source, math.floor(by * RATE_SCALE)) for source, by in of.items()), *(((None, rest),) if rest else ()))
    makes = tuple(card.id for card in d.cards if card.standing and any(s == store for s, _ in card.standing.makes))
    seg, new, rated = economy.stores.get(store), store not in d.real.page.looked.stores, store not in d.words.claims
    if seg is None and not d.first_day:   # past the opening nobody has counted it (SC47)
        return StoreView(store, None, None, _limit(d, store), (), makes, (), None, None, new, rated=rated)
    seg = seg or Segment(economy.time, 0, 0, None)
    if not rated:
        return StoreView(store, None, Segment(economy.time, seg.start_value, 0, None), _limit(d, store), (), makes, (), None, None, new,
                         rated=rated)
    rate, top = d.at.table.rates.get(store, Fraction(0)), _limit(d, store)
    whole, there = math.floor(rate * RATE_SCALE), seg.start_value
    named = _added_up(named, whole)
    fills = None if top is None or top <= there or rate <= 0 else reaches(rate, economy.time, top - there)
    empties = None if rate >= 0 or there == 0 else reaches(rate, economy.time, -there)
    limit = None if not whole else max(top, there) if whole > 0 and top is not None else 0 if whole < 0 else None
    return StoreView(store, None, Segment(economy.time, there, whole, limit), top, named, makes, (),
                     fills, empties, new, went_out=_out(d, store),
                     untimed=store in d.untimed, wants=_wants(d, store, shown) if not there else ())


def _limit(d: Desk, store: StoreId) -> int | None:
    """The engine holds a store with no limit to NO_CAP, and the page is told it has none. One that never held anything is in no table."""
    top = d.at.caps[store] if store in d.at.caps else cap(d.at.town, store)
    return None if top == NO_CAP else top


def raid_said(d: Desk, store: StoreId) -> str | None:
    """Only once a raid has been told (600.1). Nothing while tonight's would take none of the strips: the words have a number to
    give, and none of it would read as raids that cost nothing."""
    if store != STRIPS or not d.save.story.raid_turns or (found := coming(d.at.town)) is None:
        return None
    nights, lost = found
    if not (n := lost.get(store, 0) // QUANTITY_SCALE):
        return None
    words = d.words.own.get("state:wolves_every")
    return None if words is None else words.replace("{d}", digits(nights)).replace("{n}", str(n))


def _out(d: Desk, store: StoreId) -> tuple[str, ...]:
    """What wants some of an empty store and gets none of it, by its rate's `out_as`."""
    rates = (d.catalogue.effects[EffectId(name)] for name in gone_out(d.at.town, d.at.table, store))
    return tuple(d.words.own[f"state:{rate.out_as}"] for rate in rates if rate.out_as)
