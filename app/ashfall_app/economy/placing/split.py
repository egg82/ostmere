"""The day of whoever is on a town mix with something set in it (958): the shares that are set, and the rest of the day on the open work in
equal parts. They are two parts of one's time, so what a set share can't use goes to the others that are set, as in any mix, and never to
the rest (966)."""
from collections.abc import Iterator, Set
from dataclasses import replace
from fractions import Fraction

from ...design.ids import CrewId
from ...engine.core.ids import CardId
from ..hands.claims import after_claims
from ..hands.mixes import Shares, runs, saved_shares, shares_of
from ..shares import NONE, WHOLE, Part, alike
from ..stores import Town

HALF = Fraction(50, 10_000)
"""Less than this that isn't set is what three thirds leave over, and none of the day (SC38). The page's own HALF
(client/src/reset/mixes/shares.ts) says it so."""
type Plans = tuple[Shares, ...]
type Timed = tuple[Fraction, Plans, tuple[Part, ...]]
"""A part of one's time, what it goes to, and the claims in it."""


def merged(town: Town, mix: CrewId, open_: tuple[CardId, ...], off: Set[CardId]) -> Plans:
    """What the town mix has anybody do now, as one plan. What that leaves of the day is set, and none of what is set can run."""
    able, part = _set(town, mix, {*open_}, off)
    each = (WHOLE - part) / len(open_) if open_ else NONE
    plan = {card: n for card in (*able, *open_) if (n := able.get(card, NONE) + each)}
    return (plan,) if plan else ()


def split(town: Town, mix: CrewId, first: Plans, open_: tuple[CardId, ...], off: Set[CardId], claims: tuple[Part, ...]) -> Iterator[Timed]:
    """`first` goes before the mix in both parts, `off` is what a hurt keeps them from, and claims take the end of the day first, as from
    any mix that is set."""
    shares, part = _set(town, mix, {*open_} - off)
    claimed = sum((p.of_day for p in claims), NONE)
    if first:
        on = claimed + (WHOLE - claimed) * part
        plans: Plans = (*after_claims(first, _within(claims, on), True), {card: n / part for card, n in shares.items()})
    else:
        after = next(iter(after_claims((shares,), claims, True)), dict[CardId, Fraction]())
        cardless = sum((p.of_day for p in claims if p.card is None), NONE)
        on = min(WHOLE, sum(after.values(), NONE) + cardless + part - sum(shares.values(), NONE))
        plans = ({card: n / on for card, n in after.items()},)
    yield on, plans, _within(claims, on)
    if on < WHOLE:
        yield WHOLE - on, (*first, *alike(card for card in open_ if card not in off)) or ({},), ()


def _within(claims: tuple[Part, ...], on: Fraction) -> tuple[Part, ...]:
    return tuple(replace(p, of_day=p.of_day / on) for p in claims)


def _set(town: Town, mix: CrewId, able: Set[CardId], off: Set[CardId] = frozenset()) -> tuple[Shares, Fraction]:
    """The part of the day that is set, and what those of its cards that are `able` have of it: all of it between them, in their own
    proportions. With none that is, or in a mix that has stopped, that part is idle.
    A rule's job is all of the day."""
    now = runs(town, mix, able - off)
    if now.card is not None:
        return {now.card: WHOLE}, WHOLE
    on = now.mix
    told = sum(saved_shares(town, on).values(), NONE)
    part = WHOLE if WHOLE - told < HALF else told
    shares = {card: n for card, n in shares_of(town, on).items() if card in able and n}
    more = part / sum(shares.values(), NONE) if shares else NONE
    return {card: n * more for card, n in shares.items()}, part
