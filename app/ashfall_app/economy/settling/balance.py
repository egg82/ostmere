"""How the hands and the stores settle with each other (EN55, EN57, answers 321, 323 and 359), in three steps that nothing feeds back on.

First each card slows to what its part of the empty and the full stores feeds (parts.py). Then the hands that frees go on, once: to the
cards of the same plan that nothing holds back, by the plan's own shares, and where there are none to the next plan. After the last
they are idle. Then the cards slow again to what the stores feed with the hands they now have, and what that frees stays idle until
something else in the town changes."""
from collections.abc import Iterable, Mapping, Set
from dataclasses import replace
from fractions import Fraction

from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId, StoreId
from ..shares import NONE, WHOLE, Held, Line, Source, Table, Use, Worker
from .parts import parts, total

type Hands = tuple[tuple[Mapping[CardId, Fraction], ...], ...]
"""By worker and then by plan."""
type Places = Mapping[CardId, Fraction]
"""The most hands on a card, for one that has so many places."""


def _own(worker: Worker) -> bool:
    return any(who == PLAYER for who, _ in worker.people)


def _given(workers: tuple[Worker, ...], stay: Hands, shut: Set[CardId], free: Set[CardId]) -> Hands:
    """All hands by their plans' shares, but for the `shut` cards, which keep those in `stay`. The `free` ones are never shut to the
    player."""
    out: list[tuple[Mapping[CardId, Fraction], ...]] = []
    for worker, kept in zip(workers, stay, strict=True):
        closed = shut - free if _own(worker) else shut
        left, plans = worker.whole, list[Mapping[CardId, Fraction]]()
        for plan, had in zip(worker.plans, kept, strict=True):
            hands = {c: had.get(c, NONE) for c in plan if c in closed}
            left = left * total(plan.values()) - total(hands.values())
            if open_ := total(n for c, n in plan.items() if c not in closed):
                hands |= {c: left * n / open_ for c, n in plan.items() if c not in closed}
                left = NONE
            plans.append(hands)
        out.append(tuple(plans))
    return tuple(out)


def _placed(workers: tuple[Worker, ...], stay: Hands, shut: Set[CardId], places: Places, free: Set[CardId]) -> Hands:
    """The same, and what a card has no place for goes on as well. Each turn fills up another card, and it stays full."""
    hands = _given(workers, stay, shut, free)
    while full := {c: places[c] / n for c, n in _by_card(hands).items() if c in places and n > places[c]}:
        shut = shut | full.keys()
        hands = _given(workers, _scaled(hands, full), shut, free)
    return hands


def _scaled(hands: Hands, by: Mapping[CardId, Fraction]) -> Hands:
    return tuple(tuple({c: n * by.get(c, WHOLE) for c, n in plan.items()} for plan in plans) for plans in hands)


def _by_card(hands: Hands) -> dict[CardId, Fraction]:
    return _summed(plan for plans in hands for plan in plans)


def _summed(plans: Iterable[Mapping[CardId, Fraction]]) -> dict[CardId, Fraction]:
    out: dict[CardId, Fraction] = {}
    for plan in plans:
        for card, n in plan.items():
            out[card] = out.get(card, NONE) + n
    return out


def _free(uses: tuple[Use, ...], held: Mapping[StoreId, Held]) -> Set[CardId]:
    """The cards that a dry pot holds to what is used, though they take nothing: the called hands only, never the player's (EN56)."""
    slows = {card for how in held.values() for card in how.slows}
    return {CardId(u.source) for u in uses if u.source in slows and not u.takes}


def _slowed(workers: tuple[Worker, ...], uses: tuple[Use, ...], held: Mapping[StoreId, Held],
            hands: Hands) -> tuple[Hands, Mapping[Source, Fraction], Set[CardId]]:
    """The hands that each card can use of those it has, the pace of everything, and the cards that a store holds back."""
    on, free = _by_card(hands), _free(uses, held)
    mine = _by_card(tuple(plans for worker, plans in zip(workers, hands, strict=True) if _own(worker)))
    kept: dict[Source, Fraction] = {c: n for c, n in mine.items() if n and c in free}
    paces, back = parts(uses, held, {u.source: on.get(CardId(u.source), NONE) if u.worked else WHOLE for u in uses}, kept)
    by = {c: (paces[c] - kept.get(c, NONE)) / (n - kept.get(c, NONE)) for c, n in on.items() if c in paces and n > kept.get(c, NONE)}
    scaled = tuple(tuple({c: n if _own(worker) and c in kept else n * by.get(c, WHOLE) for c, n in plan.items()} for plan in plans)
                   for worker, plans in zip(workers, hands, strict=True))
    return scaled, paces, {CardId(s) for s in back}


def _each(workers: tuple[Worker, ...], hands: Hands) -> dict[PersonId, Mapping[CardId, Fraction]]:
    out: dict[PersonId, Mapping[CardId, Fraction]] = {}
    for worker, plans in zip(workers, hands, strict=True):
        on = {card: n for card, n in _summed(plans).items() if n}
        out |= {who: {card: n * able / worker.whole for card, n in on.items()} for who, able in worker.people}
    return out


def table(uses: tuple[Use, ...], workers: tuple[Worker, ...], held: Mapping[StoreId, Held], places: Places | None = None) -> Table:
    working, places = tuple(w for w in workers if w.whole), places or {}
    free = _free(uses, held)
    first = _placed(working, tuple(tuple({} for _ in w.plans) for w in working), frozenset(), places, free)
    can_use, _, back = _slowed(working, uses, held, first)
    hands, paces, _ = _slowed(working, uses, held, _placed(working, can_use, back, places, free))
    whole = _by_card(first)
    wants = {u.source: max(paces[u.source], whole.get(CardId(u.source), NONE)) if u.worked else WHOLE for u in uses}
    lines = [Line(u.source, s, sign * n * wants[u.source], sign * n * paces[u.source])
             for u in uses for sign, flows in ((-1, u.takes), (1, u.makes)) for s, n in flows if wants[u.source]]
    on = {card: n for card, n in _by_card(hands).items() if n}
    spared = _spare(lines, {u.source: paces[u.source] for u in uses if u.worked}, {u.source for u in uses if u.spares}, held)
    return replace(spared, lines=(*spared.lines, *_dug(uses, spared.lines)), hands=on, each=_each(working, hands))


def _dug(uses: tuple[Use, ...], lines: tuple[Line, ...]) -> list[Line]:
    """What comes out of a heap is what a card delivers from it, so that what a full store has no room for stays there."""
    carries = {u.source: u.carries for u in uses if u.carries}
    return [Line(x.source, carried[1], -x.gets, -x.gets) for x in lines
            if (carried := carries.get(x.source)) and x.store == carried[0] and x.gets > 0]


def _spare(lines: list[Line], working: Mapping[Source, Fraction], spares: Set[Source], held: Mapping[StoreId, Held]) -> Table:
    """What a full store can't keep goes to the builds that want it, or is lost, and a reserve gives what an empty one can't. One that
    is over its cap keeps nothing of what comes in."""
    piles: dict[tuple[CardId, StoreId], Fraction] = {}
    wasted: dict[Source, Fraction] = {}
    for store, how in held.items():
        stay = spares if how.over else frozenset[Source]()
        made = total(line.gets for line in lines if line.store == store and line.gets > 0 and line.source not in stay)
        over = made if how.over else total(line.gets for line in lines if line.store == store)
        if how.full and over > 0 and how.wanted_by:
            for card in how.wanted_by:
                share = piles[card, store] = over / len(how.wanted_by)
                lines.append(Line(card, store, -share, -share))
        elif how.full and over > 0:
            for line in [x for x in lines if x.store == store and x.gets > 0 and x.source in working]:
                wasted[line.source] = max(wasted.get(line.source, NONE), working[line.source] * over / made)
            lines = [Line(x.source, store, x.want, x.gets * (1 - over / made))
                     if x.store == store and x.gets > 0 and x.source not in stay else x for x in lines]
        elif how.short and over < 0 and how.backing is not None:
            source, reserve = how.backing
            lines += [Line(source, store, -over, -over), Line(source, reserve, over, over)]
    return Table(tuple(lines), piles, wasted)
