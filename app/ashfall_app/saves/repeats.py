"""What the player keeps doing, counted from the save's decision log (api/contract/time/repeats.txt, "Repeats"): the same hands
card tapped while the hands ran a mix that does not hold it, and the same switch of the player's own mix made while a
chip showed. Each logged decision keeps its context (engine DecisionContext), so the count reads the log alone, needs
no replay, and comes out the same for a save rebuilt by replaying that log. How many make a habit, and over how much
game time, is opening.toml's [repeat_offers]. A card tapped on most of the player's last visits is offered too (`visit_taps`)."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, replace

from .. import engine as e


@dataclass(frozen=True)
class RepeatRules:
    """opening.toml's [repeat_offers]."""

    hand_taps: int
    """Taps of one card that make it offered to the mix."""
    hand_taps_within_s: int
    """The game seconds back from now that taps are counted over."""
    switches: int
    """Switches to one mix under one chip that make a rule offered."""
    switches_within_s: int
    """The game seconds back from now that switches are counted over."""
    visit_taps: int
    """Visits, among the last `visits`, a card must be tapped on to be offered."""
    visits: int
    """How many of the player's latest visits are looked at."""
    visit_gap_s: int
    """The most game seconds between two decisions of one visit."""


@dataclass(frozen=True)
class Logged:
    """One decision as the log keeps it."""

    at: int
    verb: e.Verb
    context: e.DecisionContext | None
    """None on a row written before contexts were kept: it counts for nothing."""


@dataclass(frozen=True)
class Repeats:
    """The repeats that reached their count, each with its count, in the order each was first made in the window."""

    taps: tuple[tuple[e.CardId, int], ...] = ()
    switches: tuple[tuple[e.ChipId, e.MixId, int], ...] = ()


def since(r: RepeatRules, now: int) -> dict[str, int]:
    """The earliest game time counted, per logged kind (write.KINDS)."""
    return {"tap_card": now - r.hand_taps_within_s, "switch_mix": now - r.switches_within_s}


def count(log: Iterable[Logged], now: int, hands: frozenset[e.CardId], r: RepeatRules) -> Repeats:
    """The repeats in `log` (in decision order) as of game time `now`. A tap counts when its card is on the hands lane
    (`hands`) and the hands ran a mix that did not hold it; a switch counts once for each chip shown when it was made,
    unless the hands already ran that mix."""
    taps: Counter[e.CardId] = Counter()
    switches: Counter[tuple[e.ChipId, e.MixId]] = Counter()
    for d in log:
        c = d.context
        if c is None:
            continue
        if isinstance(d.verb, e.TapCard) and d.at >= now - r.hand_taps_within_s and d.verb.card in hands \
                and c.mix is not None and not c.in_mix:
            taps[d.verb.card] += 1
        if isinstance(d.verb, e.SwitchMix) and d.at >= now - r.switches_within_s and c.mix != d.verb.mix:
            for chip in c.chips:
                switches[(chip, d.verb.mix)] += 1
    return Repeats(taps=tuple((k, n) for k, n in taps.items() if n >= r.hand_taps),
                   switches=tuple((chip, mix, n) for (chip, mix), n in switches.items() if n >= r.switches))


def visit_taps(newest_first: Iterable[Logged], hands: frozenset[e.CardId],
               r: RepeatRules) -> tuple[tuple[e.CardId, int], ...]:
    """The hands cards tapped, while the hands ran a mix without them, on at least `r.visit_taps` of the last `r.visits`
    visits, each with the visits it was tapped on, in the order each was first tapped. A visit is a run of decisions of any
    kind no further than `r.visit_gap_s` apart; `newest_first` is read only as far back as the oldest visit counted."""
    seen: list[dict[e.CardId, None]] = []
    last = 0
    for d in newest_first:
        if not seen or last - d.at > r.visit_gap_s:
            if len(seen) == r.visits:
                break
            seen.append({})
        last = d.at
        c = d.context
        if isinstance(d.verb, e.TapCard) and d.verb.card in hands and c is not None and c.mix is not None and not c.in_mix:
            seen[-1][d.verb.card] = None
    visits: Counter[e.CardId] = Counter()
    for cards in reversed(seen):
        for card in reversed(cards):
            visits[card] += 1
    return tuple((card, n) for card, n in visits.items() if n >= r.visit_taps)


def with_visits(repeats: Repeats, taps: tuple[tuple[e.CardId, int], ...]) -> Repeats:
    """`repeats` with the cards of `taps` it does not list yet added to its taps."""
    listed = {card for card, _ in repeats.taps}
    return replace(repeats, taps=repeats.taps + tuple((card, n) for card, n in taps if card not in listed))


def hands_cards(rules: e.Rules) -> frozenset[e.CardId]:
    return frozenset(c.id for c in rules.cards if c.lane == e.HANDS)
