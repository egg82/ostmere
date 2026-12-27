"""The day of whoever is on a town mix with something set in it (958): the shares that are set, and the rest of the day on the open work in
equal parts. They are two parts of one's time, so what a set share can't use stays idle and never goes to the rest."""
from collections.abc import Iterator, Set
from dataclasses import replace
from fractions import Fraction

from ...design.ids import CrewId
from ...engine.core.ids import CardId
from ..hands.claims import after_claims
from ..hands.mixes import Shares, runs, saved_shares, shares_of
from ..shares import NONE, WHOLE, Part, alike, without
from ..stores import Town

type Plans = tuple[Shares, ...]
type Timed = tuple[Fraction, Plans, tuple[Part, ...], bool]
"""A part of one's time, what it goes to, the claims in it, and `Worker.keeps`."""


def merged(town: Town, mix: CrewId, open_: tuple[CardId, ...]) -> Plans:
    """What the town mix has anybody do now, as one plan. What that leaves of the day is a set share that can't run."""
    shares, part = _set(town, mix)
    able = {card: n for card, n in shares.items() if card in open_ and n}
    each = (WHOLE - part) / len(open_) if open_ else NONE
    plan = {card: n for card in (*able, *open_) if (n := able.get(card, NONE) + each)}
    return (plan,) if plan else ()


def split(town: Town, mix: CrewId, first: Plans, open_: tuple[CardId, ...], off: Set[CardId], claims: tuple[Part, ...]) -> Iterator[Timed]:
    """`first` goes before the mix in both parts, `off` is what a hurt keeps them from, and claims take the end of the day first, as from
    any mix that is set."""
    shares, part = _set(town, mix)
    shares = next(iter(without((shares,), off)), dict[CardId, Fraction]())
    claimed = sum((p.of_day for p in claims), NONE)
    could = {*open_, *(p.card for p in claims if p.card is not None)}
    if first:
        on = claimed + (WHOLE - claimed) * part
        plans: Plans = (*after_claims(first, _within(claims, on), True), {card: n / part for card, n in shares.items() if card in could})
    else:
        after = next(iter(after_claims((shares,), claims, True)), dict[CardId, Fraction]())
        cardless = sum((p.of_day for p in claims if p.card is None), NONE)
        on = min(WHOLE, sum(after.values(), NONE) + cardless + part - sum(shares.values(), NONE))
        plans = ({card: n / on for card, n in after.items() if card in could},)
    yield on, plans, _within(claims, on), True
    if on < WHOLE:
        yield WHOLE - on, (*first, *alike(card for card in open_ if card not in off)) or ({},), (), False


def _within(claims: tuple[Part, ...], on: Fraction) -> tuple[Part, ...]:
    return tuple(replace(p, of_day=p.of_day / on) for p in claims)


def _set(town: Town, mix: CrewId) -> tuple[Shares, Fraction]:
    """The shares that are set and the part of the day they have. Of a mix that has stopped that part is idle."""
    on = runs(town, mix).mix
    return shares_of(town, on), sum(saved_shares(town, on).values(), NONE)
