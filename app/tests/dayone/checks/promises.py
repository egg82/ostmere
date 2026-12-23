"""Every time the page draws comes true with nobody deciding (verdicts.py, "promises"): card countdowns, a ledger
line's "full in" or "empty in", a skill row's next level, read off samples of a played route."""
from collections.abc import Iterator
from functools import cache

from ashfall_app.api.service import FORECAST_S
from ashfall_app.engine import (
    HANDS, AtLeast, AtMost, Forecast, Rules, Save, StoreId, StoreValue, UnlockKind, View, advance, forecast, view,
)
from tests.dayone.player.player import DayOnePlayer
from tests.rules.play.playthrough import opening

SAMPLE_S = 600


@cache
def pays() -> dict[str, frozenset[int]]:
    """Each skill's levels that carry a marker (a pays entry), as the page's catalog has them."""
    return {s.id: frozenset(lv.level for lv in s.levels) for s in opening().skills}


def samples(p: DayOnePlayer) -> Iterator[tuple[Save, View]]:
    """The saves the player saw from the end until B3 is seen, at most one per SAMPLE_S, then each visit's exit."""
    assert p.end_at is not None
    stop = p.seen_at.get("B3", p.save.time)
    last = None
    for save, v in p.history:
        tapping = any(b.lane == HANDS and b.card is not None for b in v.lanes)   # a tap holds the mix: no setup now
        if p.end_at <= save.time <= stop and not tapping and (last is None or save.time - last >= SAMPLE_S):
            last = save.time
            yield save, v
    for visit in p.visits:
        if visit.exit is not None and visit.exit.time != last and visit.exit.time <= stop:
            yield visit.exit, view(visit.exit, p.rules)


def stops_short(save: Save, store: str, need: int) -> bool:
    """game/cards/ready.ts: an under-x-until-y rule on the store that is on lets go below the need."""
    watched = StoreValue(StoreId(store))
    return any(on and isinstance(o.when, AtMost) and o.when.subject == watched and o.when.release + 1 < need
               for o, on in zip(save.orders, save.latches))


def page_forecast(save: Save, rules: Rules) -> Forecast:
    """The forecast the API serves with this save's view (api/service.py)."""
    shown = tuple(StoreId(u.id) for u in save.unlocked if u.kind is UnlockKind.STORE)
    return forecast(save, rules, save.time + FORECAST_S, shown)


def drawn(save: Save, v: View, rules: Rules) -> list[tuple[str, str, int]]:
    """(kind, id, time) for every time the page draws: card countdowns, a ledger line's "full in" or "empty in", a
    skill row's next level, each the first the forecast lists after now (game/page/forecast.ts). The Camp store has no ledger
    line (ui/ledger/ledger.ts draws it as the Camp bar, which shows no time), so no fill or emptying of it is drawn."""
    out: list[tuple[str, str, int]] = []
    f = page_forecast(save, rules)
    for c in v.cards:
        b = c.blocker
        if b is None or b.ready_at is None:
            continue
        w = b.condition
        if isinstance(w, AtLeast) and isinstance(w.subject, StoreValue) and stops_short(save, w.subject.store, w.value):
            continue
        at = full_ready_at(v, f, w, b.ready_at) if isinstance(w, AtLeast) else b.ready_at
        if at is not None:
            out.append(("card", c.card, at))
    camp = opening().camp
    lines = [ln for ln in v.ledger if camp is None or ln.store != camp.store]
    rising = {ln.store for ln in lines if ln.net_per_hour > 0}
    falling = {ln.store for ln in lines if ln.falling}
    out += [("full", st, at) for st, ts in f.fills.items() if st in rising if (at := _first(ts, save.time))]
    out += [("empty", st, at) for st, ts in f.empties.items() if st in falling if (at := _first(ts, save.time))]
    out += [("level", sk, at) for sk, ts in f.level_ups.items()
            if any(lv > _level(v, sk) for lv in pays().get(sk, frozenset())) if (at := _first(ts, save.time))]
    return out


def full_ready_at(v: View, f: Forecast, w: AtLeast, ready_at: int) -> int | None:
    """game/cards/ready.ts: a card waiting on its store's whole cap is drawn at the forecast's fill (None past its horizon);
    any other wait at the blocker's ready_at."""
    if not isinstance(w.subject, StoreValue):
        return ready_at
    store = w.subject.store
    line = next((ln for ln in v.ledger if ln.store == store), None)
    return ready_at if line is None or w.value < line.cap else _first(f.fills.get(store, ()), v.time)


def _first(times: tuple[int, ...], now: int) -> int | None:
    return next((t for t in times if t > now), None)


def _level(v: View, skill: str) -> int:
    return next(b.level for b in v.skills if b.skill == skill)


def kept(save: Save, rules: Rules, v: View, kind: str, ident: str, at: int) -> bool:
    later = view(advance(save, rules, at), rules)
    if kind == "card":
        c = next((x for x in later.cards if x.card == ident), None)
        return c is None or c.blocker is None
    if kind in ("full", "empty"):
        after = next(x for x in later.ledger if x.store == ident)
        return after.segment.start_value >= after.cap if kind == "full" else after.segment.start_value == 0
    level = next(b.level for b in v.skills if b.skill == ident)
    return next(b.level for b in later.skills if b.skill == ident) > level


def promise_problems(p: DayOnePlayer) -> list[str]:
    assert p.end_at is not None
    if "B3" not in p.seen_at:
        return []   # reaches_b3 owns that verdict
    out: list[str] = []
    for save, v in samples(p):
        for kind, ident, at in drawn(save, v, p.rules):
            if not kept(save, p.rules, v, kind, ident, at):
                out.append(f"{kind} {ident} drawn at {(save.time - p.end_at) / 60:.0f}m for "
                           f"{(at - save.time) / 60:.0f}m later, not kept")
    return out
