"""What is inside a mix, which may hold other mixes: which they are, and each card's part of it. However many hold a mix, it is gone
through once, since the ways to it can double with every layer."""
from collections.abc import Iterable, Iterator, Mapping
from fractions import Fraction

from ...design.until_change.same import Same
from ...engine.core.ids import CardId, MixId
from ..hands.days import CardShare, Mix, MixShare, Part
from ..shares import NONE, WHOLE

type Parts = Mapping[MixId, tuple[Part, ...]]
type Summed = tuple[int, dict[CardId, int]]
"""How many layers a mix has, and each card's part of it, in so many of 10_000 to the power of the layers. These stay whole numbers, since
reducing a Fraction at every layer is what takes longest."""
_GONE_THROUGH = Same[tuple[Parts, dict[MixId, Summed]]](6)


def inside(mixes: Parts, names: Iterable[MixId]) -> set[MixId]:
    """These mixes and all those inside them."""
    found, left = set[MixId](), list(names)
    while left:
        at = left.pop()
        if at in mixes and at not in found:
            found.add(at)
            left += _held(mixes, at)
    return found


def parts_in(mixes: tuple[Mix, ...], mix: MixId) -> dict[CardId, Fraction]:
    """Each card's part of the mix, with those of the mixes inside it scaled by their own, in the order that going through it part by part
    comes to the cards."""
    parts, known = _GONE_THROUGH.of(mixes, lambda: ({m.id: m.parts for m in mixes}, {}))
    way = {} if mix in known else {mix: _held(parts, mix)}
    while way:
        at, held = next(reversed(way.items()))
        inner = next((m for m in held if m not in known), None)
        if inner is None:
            known[at] = _summed(parts.get(at, ()), known)
            del way[at]
        elif inner in way:
            return _in_ring(parts, mix, WHOLE, ())
        else:
            way[inner] = _held(parts, inner)
    layers, cards = known[mix]
    return {card: Fraction(n, 10_000 ** layers) for card, n in cards.items()}


def _held(mixes: Parts, mix: MixId) -> Iterator[MixId]:
    return (part.mix for part in mixes.get(mix, ()) if isinstance(part, MixShare))


def _summed(parts: tuple[Part, ...], known: Mapping[MixId, Summed]) -> Summed:
    below = max((known[part.mix][0] for part in parts if isinstance(part, MixShare)), default=0)
    out = dict[CardId, int]()
    for part in parts:
        layers, cards = (0, {part.card: 1}) if isinstance(part, CardShare) else known[part.mix]
        by = part.share_bp * 10_000 ** (below - layers)
        for card, n in cards.items():
            out[card] = out.get(card, 0) + n * by
    return below + 1, out


def _in_ring(mixes: Parts, mix: MixId, of: Fraction, outer: tuple[MixId, ...]) -> dict[CardId, Fraction]:
    """`parts_in` where a mix is inside itself, which no action can make. It adds nothing there, so each way to a mix is gone by itself."""
    out = dict[CardId, Fraction]()
    for part in () if mix in outer else mixes.get(mix, ()):
        share = of * Fraction(part.share_bp, 10_000)
        for card, n in ({part.card: share} if isinstance(part, CardShare) else _in_ring(mixes, part.mix, share, (*outer, mix))).items():
            out[card] = out.get(card, NONE) + n
    return out
