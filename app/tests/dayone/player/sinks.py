"""What day one's player does about its sink (docs/design/banked-time-plan.md, item 4), read off the view the way the
page shows it: the trip joins the mix once its supply store's line shows, at the share its inputs' lines hold at, and
leaves it once the comfort it feeds is built. Ids only (CLAUDE.md, "Never spoil the owner")."""
from collections.abc import Callable
from dataclasses import dataclass, replace

from ashfall_app.engine import (
    BP, AfterTime, AtMost, CardId, CardShare, InvalidVerbError, LaneId, LedgerLine, Mix, MixId, Rules, Save,
    SaveMix, SetOrders, SetQueue, StoreId, HANDS, TOWN_PREFIX, StoreValue, SwitchMix, TapCard, View, advance,
    decide, value_at,
)
from ashfall_app.engine.loop.rebuild import rebuild
from ashfall_app.engine.read.view import lane_bars, ledger
from tests.dayone.player.policy import Move


@dataclass(frozen=True)
class Trip:
    card: CardId
    supply: StoreId
    share_bp: int = BP // 2
    """The trip's share of the mix; the mix's other cards are scaled to leave it. Run dry, it pauses and its share
    goes to the rest of the mix until the supply refills (design/mixes/spent.txt, "SPENT")."""


def fed_by_another(save: Save, rules: Rules, trip: Trip) -> bool:
    """Whether another uncapped card of the active mix takes the trip's supply as an input."""
    takes = {c.id for c in rules.cards if c.cap is None and c.id != trip.card and any(a.store == trip.supply for a in c.inputs)}
    return any(isinstance(c, CardShare) and c.card in takes for m in save.mixes if m.id == save.active for c in m.components)


def in_mix(save: Save, trip: Trip) -> bool:
    return any(isinstance(c, CardShare) and c.card == trip.card
               for m in save.mixes if m.id == save.active for c in m.components)


def line_drawn(v: View, line: LedgerLine, kept: frozenset[str] = frozenset()) -> bool:
    """Whether the page draws the store's ledger line at this view: one it has kept (`kept`: a line drawn once stays,
    kept for the account, client ui/ledger/ledger.ts), or one joining now (client game/page/shown.ts, lineJoins): starved, drawn
    down by something other than the hands' tap, full while fed, or covered. A line joining by an order card's offer
    is not modelled, so this errs toward refusing."""
    if str(line.store) in kept:
        return True
    tapped = next((ln.card for ln in v.lanes if ln.lane == "hands"), None)
    drawn_down = line.falling and any(c.per_hour < 0 and c.runner != tapped for c in line.contributions)
    full_and_fed = line.cap > 0 and value_at(line.segment, v.time) >= line.cap and sum(c.per_hour for c in line.contributions) > 0
    return line.starved or drawn_down or full_and_fed or line.covered


def mix_trip(v: View, rules: Rules, save: Save, trip: Trip, kept: frozenset[str] = frozenset()) -> Move | None:
    """The trip, once shown, added to the active mix, the mix's other cards scaled to leave it: at the share the
    preview shows its inputs holding at (tuned_share; its own share for a supply that arrives in bursts, bursty), which
    shows the mix's rates whatever tap holds the hands (contract/goals/store-rows.txt, "a tap of the hands set aside").
    It waits while the supply's line is not drawn (`kept`: the lines the page already keeps), since the page offers the
    trip on that line."""
    line = next((ln for ln in v.ledger if ln.store == trip.supply), None)
    if trip.card not in {c.card for c in v.cards} or line is None or not line_drawn(v, line, kept) or in_mix(save, trip):
        return None   # waits: the page draws no line to offer the trip on yet
    share = trip.share_bp if bursty(rules, save, trip) else tuned_share(rules, save, trip)
    mixed = trip_mix(save, trip, share, MixId(f"{trip.card}_{trip.supply}_mixed"))
    return "decision", (SaveMix(mixed), SwitchMix(mixed.id))


def bursty(rules: Rules, save: Save, trip: Trip) -> bool:
    """The trip's supply comes only from cards a store rule taps (a reaping by its rule): no maker of it runs in the
    active mix or by an always rule, so between taps the ledger shows it only falling, and the player keeps the trip
    at its own share."""
    makers = {c.id for c in rules.cards
              if any(f.store == trip.supply for f in c.makes) or any(a.store == trip.supply for a in c.outcome.stores)}
    mixed = {c.card for m in save.mixes if m.id == save.active for c in m.components if isinstance(c, CardShare)}
    tapped = [(o.when, o.then.card) for o in save.orders if isinstance(o.then, TapCard) and o.then.card in makers]
    return (not makers & mixed and any(not isinstance(w, AfterTime) for w, _ in tapped)
            and all(not isinstance(w, AfterTime) for w, _ in tapped))


TUNE_STEP_BP = 100
"""The finest share step a player sets the trip at while reading its inputs' lines."""


def with_share(mix: Mix, card: CardId, share: int, kept: frozenset[CardId] = frozenset()) -> Mix:
    """`mix` with `card` at `share`, the `kept` cards at theirs where they leave room, and the other cards scaled to
    leave them."""
    held = tuple(c for c in mix.components if isinstance(c, CardShare) and c.card in kept and c.card != card)
    if share + sum(c.share_bp for c in held) >= BP:
        held, kept = (), frozenset[CardId]()
    room = BP - share - sum(c.share_bp for c in held)
    rest = without(mix, frozenset({card}) | kept, mix.id)
    scaled = tuple(CardShare(c.card, c.share_bp * room // BP) for c in (rest.components if rest else ())
                   if isinstance(c, CardShare))
    return Mix(mix.id, (*scaled, *held, CardShare(card, share)), mix.layer)


def watched(rules: Rules, save: Save, trip: Trip) -> frozenset[StoreId]:
    """The trip's inputs whose lines the player keeps from falling when setting its share: its supply, and any the
    player keeps with an "Under" rule of their own, which the trip running it down would set fighting the trip. Its
    other inputs are left to the dry store's handover."""
    ruled = {o.when.subject.store for o in save.orders if isinstance(o.when, AtMost)
             and isinstance(o.when.subject, StoreValue) and not isinstance(o.then, SwitchMix)}
    inputs = {a.store for c in rules.cards if c.id == trip.card for a in c.inputs}
    return frozenset({trip.supply} | (ruled & inputs))


def trip_mix(save: Save, trip: Trip, share: int, mix_id: MixId) -> Mix:
    """The active mix with the trip at `share`, the other cards scaled to leave it."""
    base = next((m for m in save.mixes if m.id == save.active), None)
    rest = without(base, frozenset({trip.card}), MixId("rest")) if base else None
    scaled = tuple(CardShare(c.card, c.share_bp * (BP - share) // BP) for c in (rest.components if rest else ())
                   if isinstance(c, CardShare))
    return Mix(mix_id, (*scaled, CardShare(trip.card, share)))


def tuned_share(rules: Rules, save: Save, trip: Trip, edited: Mix | None = None, top: int | None = None) -> int:
    """The largest share, up to `top` (the trip's own) and in TUNE_STEP_BP steps, at which the page's preview of the
    mix (the active one, or `edited`, the mix a player is saving) shows
    none of its watched inputs falling: a player dragging the trip's share while reading the lines' rates. A share past
    that drinks a store dry and pauses, the dry store's handover giving the share back until it has refilled, which a
    player reads as a red line, as is a line the preview shows starved (its takers paused dry at 0, so its net reads 0
    at any share); one under it lets the store fill and spill. The preview is of the mix itself beside
    the other lanes and the town's mix, with no hands mix rule running over it, no rule or queue entry tapping on the
    hands, and from when a tap holding the hands, or a store rule's tap on a town lane, lands; the floor is one step.
    The supply's line must also leave what the standing taps on other lanes would draw (standing_draw)."""
    bare = preview_base(rules, save)
    kept, top = watched(rules, save, trip), trip.share_bp if top is None else top
    left = {trip.supply: standing_draw(rules, bare, trip)}
    def holds(share: int) -> bool:
        m = trip_mix(save, trip, share, MixId("preview")) if edited is None \
            else Mix(MixId("preview"), with_share(edited, trip.card, share).components, edited.layer)
        shown = ledger(decide(decide(bare, rules, bare.time, SaveMix(m)), rules, bare.time, SwitchMix(m.id)), rules)
        return all(ln.net_per_hour >= left.get(ln.store, 0) and not ln.starved for ln in shown if ln.store in kept)
    key = (trip.card, edited is None)
    if (found := confirmed(TUNED.get(key), top, holds)) is not None:
        return found
    TUNED[key] = result = searched(top, holds)
    return result


def standing_draw(rules: Rules, bare: Save, trip: Trip) -> int:
    """Per hour, what the standing tap orders' first-choice cards on lanes other than the hands would draw from the
    trip's supply while running, less what `bare` already shows them drawing: an order that taps a card whenever its
    input is there (the pot's) is a consumer the player leaves room for, or the trip drinks the supply dry under it."""
    cards = {c.id: c for c in rules.cards}
    total = 0
    for o in bare.orders:
        c = cards.get(o.then.card) if isinstance(o.then, TapCard) else None
        if c is None or c.id == trip.card or c.lane == HANDS or all(a.store != trip.supply for a in c.inputs):
            continue
        total += max(0, _draw(_running(bare, rules, c.id, c.lane), rules, trip.supply, c.id)
                     - _draw(bare, rules, trip.supply, c.id))
    return total


def _running(save: Save, rules: Rules, card: CardId, lane: LaneId) -> Save:
    """`save` with `card` tapped on its lane, whatever held the lane let go; `save` itself when the tap is refused."""
    freed = replace(save, lanes=tuple(replace(ls, card=None, speed=None) if ls.lane == lane else ls for ls in save.lanes))
    try:
        return decide(rebuild(freed, rules), rules, save.time, TapCard(card))
    except InvalidVerbError:
        return save


def _draw(save: Save, rules: Rules, store: StoreId, card: CardId) -> int:
    return -sum(c.per_hour for ln in ledger(save, rules) if ln.store == store
                for c in ln.contributions if str(c.runner) == str(card))


TUNED: dict[tuple[CardId, bool], int] = {}
"""Each trip's last tuned share (per active or edited mix): the player remembers it, and it is read first next time."""


def confirmed(last: int | None, top: int, holds: Callable[[int], bool]) -> int | None:
    """`last` when two previews show it is the answer (it holds and the step above it does not, `top` itself if it was
    top), None when they do not: the search then runs in full. The preview is monotone in the share, so what holds
    below the first share that fails is the whole answer."""
    if last == top:
        return top if holds(top) else None
    if last is None or last % TUNE_STEP_BP or not TUNE_STEP_BP <= last < top // TUNE_STEP_BP * TUNE_STEP_BP:
        return None   # the search never answers a step at or past the one `top` falls in, bar `top` itself
    above = last + TUNE_STEP_BP
    if last == TUNE_STEP_BP:   # the floor: its own share need not hold
        return last if not holds(above) else None
    return last if holds(last) and not holds(above) else None


def searched(top: int, holds: Callable[[int], bool]) -> int:
    if holds(top):
        return top
    lo, hi = 0, top // TUNE_STEP_BP   # hi does not hold; lo holds, or is the floor
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if holds(mid * TUNE_STEP_BP) else (lo, mid)
    return max(lo, 1) * TUNE_STEP_BP


_PREVIEWED: list[tuple[Save, Rules, Save]] = []


def preview_base(rules: Rules, save: Save) -> Save:
    """`save` as the preview shows it: the hands' mix rule, tap orders on the hands and queue entries left out, and
    advanced to when a tap holding the hands, or a store rule's tap on a town lane, lands. Built once per save: a
    player tuning two trips reads the one preview."""
    if _PREVIEWED and _PREVIEWED[0][0] is save and _PREVIEWED[0][1] is rules:
        return _PREVIEWED[0][2]
    bare = _preview_base(rules, save)
    _PREVIEWED[:] = [(save, rules, bare)]
    return bare


def _preview_base(rules: Rules, save: Save) -> Save:
    hands = {c.id for c in rules.cards if c.lane == HANDS}
    town = {m.id for m in save.mixes if str(m.id).startswith(TOWN_PREFIX)}
    by_rule = {o.then.card for o in save.orders if isinstance(o.then, TapCard) and not isinstance(o.when, AfterTime)}
    own = tuple(o for o in save.orders if not (isinstance(o.then, SwitchMix) and o.then.mix not in town)
                and not (isinstance(o.then, TapCard) and (o.then.card in hands or not isinstance(o.when, AfterTime))))
    bare = decide(decide(save, rules, save.time, SetOrders(own)), rules, save.time, SetQueue(()))
    held = max((b.completes_at for b in lane_bars(bare, rules) if b.card is not None and b.completes_at is not None
                and (b.lane == HANDS or b.card in by_rule)), default=None)
    return bare if held is None else advance(bare, rules, held)


def without(base: Mix, cards: frozenset[CardId], mix_id: MixId) -> Mix | None:
    """`base` less `cards`, the other cards scaled back to the whole mix, or None when nothing else is in it."""
    rest = [c for c in base.components if isinstance(c, CardShare) and c.card not in cards]
    total = sum(c.share_bp for c in rest)
    return Mix(mix_id, tuple(CardShare(c.card, c.share_bp * BP // total) for c in rest)) if total else None


def drop_trip(v: View, save: Save, trip: Trip, done: CardId) -> Move | None:
    """Once `done` (the comfort the trip feeds) is completed, the trip taken out of the active mix, the other cards scaled back to the whole mix: what it made has no use left."""
    base = next((m for m in save.mixes if m.id == save.active), None)
    if base is None or done not in {c.card for c in v.completed} or not in_mix(save, trip):
        return None
    kept = without(base, frozenset({trip.card}), MixId(f"without_{trip.card}"))
    return None if kept is None else ("decision", (SaveMix(kept), SwitchMix(kept.id)))
