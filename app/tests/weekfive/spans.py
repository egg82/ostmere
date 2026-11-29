"""Readings over a span of a played route (docs/design/weeks/week-six-plan.md, item 11), beside reads.py, made from the
saves the play recorded and nothing else, so a readout pays for no play: what a store gained, about how long a store
stood under one item, a standing fight's rounds split by whether something stood on its side in each stretch between
two recorded saves (a card's hold running, a chip shown), and the order a chip's cure opens in against the chip. Each
takes its ids from the caller. Readouts report; `cure_order` returns what it found for a test to assert. Ids and
numbers only (CLAUDE.md, "Never spoil the owner")."""
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from ashfall_app.engine import (
    QUANTITY_SCALE, AtLeast, CardId, ChipId, Rules, Save, StoreId, StoreValue, Unlock, UnlockKind, WhileRunning, segment,
)
from ashfall_app.engine.cards.counts import card_state
from ashfall_app.engine.unlocks.gates import shown_chips
from tests.weekfive.reads import first_held, unlock_order

Stretch = Callable[[Save, Save], bool]
"""Whether something stood in the stretch between two recorded saves."""


def at(s: Save, rules: Rules, store: StoreId) -> int:
    """`store`'s quantity at the save's own time (no advance)."""
    return segment(s, rules, store).start_value


def gained(saves: Sequence[Save], rules: Rules, store: StoreId) -> float:
    """Whole items `store` gained from the first save to the last (a tally's count over the span)."""
    return (at(saves[-1], rules, store) - at(saves[0], rules, store)) / QUANTITY_SCALE


def hours_under_one(saves: Sequence[Save], rules: Rules, store: StoreId) -> float:
    """About how many hours `store` stood under one whole item: each recorded save's segment of it carried on, at its
    rate, to the next recorded save. Lumps made or taken between two recorded saves (a card's outcome, a stage's
    inputs) are not seen, so a long absence is read at the rate it started with."""
    total = 0.0
    for a, b in zip(saves, saves[1:]):
        seg = segment(a, rules, store)
        lo, hi = a.time, b.time
        if seg.rate == 0:
            total += (hi - lo) if seg.start_value < QUANTITY_SCALE else 0
            continue
        cross = seg.start + (QUANTITY_SCALE - seg.start_value) / seg.rate
        total += max(0.0, hi - max(lo, cross)) if seg.rate < 0 else max(0.0, min(hi, cross) - lo)
    return total / 3600


@dataclass(frozen=True)
class Rounds:
    """A standing fight's rounds (items of its tallies, which grow by fractions) over some stretches; a share lost is
    printed once a whole round was fought."""

    fought: float = 0.0
    lost: float = 0.0

    def plus(self, fought: float, lost: float) -> "Rounds":
        return Rounds(self.fought + fought, self.lost + lost)

    def text(self) -> str:
        share = f"{self.lost / self.fought:.0%}" if self.fought >= 1 else "-"
        return f"{self.fought:.1f} fought, {self.lost:.1f} lost ({share})"


def split_rounds(saves: Sequence[Save], rules: Rules, runner: str, on: Stretch) -> tuple[Rounds, Rounds]:
    """(rounds in the stretches `on` is true for, rounds in the rest) of the standing fight `runner`, from its tallies."""
    f = next(a.fight for a in rules.standing if a.id == runner)
    assert f is not None and f.fought is not None, f"{runner} is a standing fight with a count"
    yes, no = Rounds(), Rounds()
    for a, b in zip(saves, saves[1:]):
        fought = (at(b, rules, f.fought) - at(a, rules, f.fought)) / QUANTITY_SCALE
        lost = (at(b, rules, f.lost) - at(a, rules, f.lost)) / QUANTITY_SCALE
        yes, no = (yes.plus(fought, lost), no) if on(a, b) else (yes, no.plus(fought, lost))
    return yes, no


def holders_of(rules: Rules, runner: str) -> tuple[CardId, ...]:
    """The cards whose while_running stands on the side the standing fight `runner` fights on."""
    f = next(a.fight for a in rules.standing if a.id == runner)
    assert f is not None, runner
    return tuple(c.id for c in rules.cards if any(isinstance(w, WhileRunning) and w.side == f.side for w in c.while_running))


def ran(cards: Iterable[CardId]) -> Stretch:
    """A stretch in which any of `cards` did work (its work grew), however it was run."""
    wanted = tuple(cards)

    def work(s: Save, card: CardId) -> int:
        cs = card_state(s, card)
        return 0 if cs is None else cs.work.start_value

    return lambda a, b: any(work(b, c) > work(a, c) for c in wanted)


def shown(rules: Rules, chip: ChipId) -> Stretch:
    """A stretch with `chip` shown at either end."""
    return lambda a, b: chip in shown_chips(a, rules) or chip in shown_chips(b, rules)


def cures_of(rules: Rules, chip: ChipId) -> tuple[CardId, ...]:
    """The cards that cure `chip`: those draining the store its at-least condition reads (engine invariant 129)."""
    when = next(c.when for c in rules.chips if c.id == chip)
    if not (isinstance(when, AtLeast) and isinstance(when.subject, StoreValue)):
        return ()
    store = when.subject.store
    return tuple(c.id for c in rules.cards if any(d.store == store for d in c.drains))


def cure_order(saves: Iterable[Save], pairs: Sequence[tuple[ChipId, CardId]]) -> list[str]:
    """The pairs (a chip, a card that cures it) where the cure was held before the chip was, or with the chip never held:
    a cure shown for a trouble the player has not met."""
    wanted = [u for chip, cure in pairs for u in (Unlock(UnlockKind.CHIP, chip), Unlock(UnlockKind.CARD, cure))]
    opened = first_held(saves, wanted)
    chips = {f"chip {chip}": opened[u] for chip, _ in pairs if (u := Unlock(UnlockKind.CHIP, chip)) in opened}
    return unlock_order(opened, chips, [(Unlock(UnlockKind.CARD, cure), f"chip {chip}") for chip, cure in pairs])
