"""What a mix that the player hasn't named is called, from what is in it (SC37, design 86), and which names of an old save the game gave."""
from collections.abc import Callable, Collection, Mapping, Sequence
from fractions import Fraction
from itertools import count

from ...engine.core.ids import CardId, MixId
from ..shares import WHOLE
from ..state import CardShare, Mix, MixShare

MOST = 40
"""The longest name that is given."""


def parts_in(mixes: Mapping[MixId, tuple[CardShare | MixShare, ...]], mix: MixId | None, of: Fraction,
             inside: tuple[MixId, ...]) -> list[tuple[CardId, Fraction]]:
    if mix is None or mix in inside:
        return []
    out = list[tuple[CardId, Fraction]]()
    for part in mixes.get(mix, ()):
        share = of * Fraction(part.share_bp, 10_000)
        out += [(part.card, share)] if isinstance(part, CardShare) else parts_in(mixes, part.mix, share, (*inside, mix))
    return out


def _joined(words: Sequence[str]) -> str:
    return " + ".join(words)[:MOST].strip()


def names_of(mixes: Sequence[Mix], card_name: Callable[[CardId], str], idle: str) -> dict[MixId, str]:
    """Each mix's name: the player's, or else that of a new mix of its jobs: their names in their order, a mix inside it by its own name,
    with a number where another has that. With nothing to name, `idle`."""
    by = {m.id: m for m in mixes}
    out = {m.id: m.name for m in mixes if m.name}
    taken = set(out.values())

    def called(mix: MixId) -> str:
        if mix not in out:
            out[mix] = ""   # a circle, which no save should have, adds nothing
            words = [card_name(p.card) if isinstance(p, CardShare) else called(p.mix) if p.mix in by else "" for p in by[mix].parts]
            name = base = _joined([w for w in words if w]) or idle
            numbers = count(2)
            while name in taken:
                name = f"{base} {next(numbers)}"
            out[mix] = name
            taken.add(name)
        return out[mix]

    for m in mixes:
        called(m.id)
    return out


def _says(name: str, words: Sequence[Collection[str]]) -> bool:
    """`name` is one of each of these, joined. Only what the name begins with is carried on, so many jobs of many names stay cheap."""
    begun = {""}
    for n, said in enumerate(w for w in words if w):
        longer = {(start + " + " * (n > 0) + word)[:MOST].strip() if len(start) < MOST else start for start in begun for word in said}
        begun = {start for start in longer if name.startswith(start)}
    return name in begun


def unnamed(mixes: tuple[Mix, ...], texts: Callable[[CardId], Collection[str]]) -> tuple[Mix, ...]:
    """An old save kept a given name as if it were typed. One that is what the game would give these jobs, numbered or not, or the first
    job's alone, which was the rule for a mix the game made, is taken out, so that it follows from then on. `texts`: all that a card has
    ever been called."""
    by = {m.id: m for m in mixes}

    def first(mix: Mix) -> Collection[str]:
        inside = parts_in({m.id: m.parts for m in mixes}, mix.id, WHOLE, ())
        return next((said for card, _ in inside if (said := texts(card))), ())

    def was_given(mix: Mix) -> bool:
        words = [texts(p.card) if isinstance(p, CardShare) else {by[p.mix].name} if by[p.mix].name else first(by[p.mix])
                 for p in mix.parts if isinstance(p, CardShare) or p.mix in by]
        base, _, number = mix.name.rpartition(" ")
        return any(name in first(mix) or _says(name, words) for name in (mix.name, *([base] if number.isdigit() else [])))

    return tuple(Mix(m.id, "", m.parts) if m.name and was_given(m) else m for m in mixes)
