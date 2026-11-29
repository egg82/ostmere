"""Two chains on two group threats in one save (week-six-plan item 5's check; engine design/combat/spells.txt, "SPELLS"): due,
reach and the links are each computed on the chain's own runner. The groups differ in members and the chains in reach,
and one chain's reach is raised by an entry, so a chain that read the other group's due fights, tally or reach would
land a different count."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, ActionId, AfterTime, Amount, AtLeast, CardCount, CardDef, CardId, ChainDef, ChainReach, FightDef, LineKey,
    Modifier, ModifierKind, Outcome, PacingCurve, QueueEntry, Rules, Save, SetQueue, SideDef, SideId, SourceId,
    StandingDef, StoreDef, StoreId, TapCard, ThreatDef, ThreatId, TriggerDef, TriggerId, advance, advance_logged,
    chain_views, decide, new_save, per_hour, validate_rules, view,
)
from ashfall_app.engine.core.api import Line

WORK_S = 600
"""The fights run six an hour, one every WORK_S: a cast landing at WORK_S * f lands with f fights fought on each."""
HAND = SideId("hand")
BIG = 10**6 * Q
GROUPS = {"a": (4, 2), "b": (6, 2)}
"""Per group: (members, the chain's base reach). Group b's chain gets +50% reach, to 3, from an entry (PAY)."""
PAY = Modifier(ChainReach(CardId("jump_b")), ModifierKind.ADD_BP, 5_000, SourceId("pay"))


def _ids(g: str) -> tuple[ActionId, CardId, StoreId, StoreId, StoreId]:
    return ActionId(f"raid_{g}"), CardId(f"jump_{g}"), StoreId(f"fought_{g}"), StoreId(f"lost_{g}"), StoreId(f"chained_{g}")


def _links(g: str) -> tuple[LineKey, ...]:
    return tuple(LineKey(f"{g}_link_{i}") for i in range(1, 6))


def world() -> Rules:
    stores: list[StoreDef] = [StoreDef(StoreId("hair"), BIG, BIG)]
    standing: list[StandingDef] = []
    cards: list[CardDef] = []
    threats: list[ThreatDef] = []
    for g, (members, reach) in GROUPS.items():
        raid, jump, fought, lost, chained = _ids(g)
        stores += [StoreDef(s, BIG, 0) for s in (fought, lost, chained)]
        threat = ThreatId(f"group_{g}")
        threats.append(ThreatDef(threat, 1, members))
        standing.append(StandingDef(raid, fight=FightDef(HAND, threat, lost, fought, per_hour(6), chained=chained)))
        cards.append(CardDef(jump, WORK_S, inputs=(Amount(StoreId("hair"), Q),), chain=ChainDef(raid, reach, _links(g))))
    r = Rules(tuple(stores), (), tuple(standing), PacingCurve((10**15,)), cards=tuple(cards),
              triggers=(TriggerDef(TriggerId("pay"), AfterTime(0), Outcome(modifiers=(PAY,))),),
              sides=(SideDef(HAND, 1),), threats=tuple(threats))
    validate_rules(r)
    return r


def _whole(save: Save, store: StoreId) -> int:
    return next(st.segment.start_value for st in save.stores if st.store == store) // Q


def _chained(save: Save) -> dict[str, int]:
    return {g: _whole(save, _ids(g)[4]) for g in GROUPS}


def _keys(lines: list[Line]) -> list[str]:
    return [str(ln.key) for ln in lines if ln.card is not None and str(ln.card).startswith("jump_")]


def watched(r: Rules, at: int) -> tuple[Save, list[Line]]:
    """Group a's working tapped at `at`, group b's at its landing, a look at every step between."""
    s, lines = advance(new_save(r), r, at), list[Line]()
    for card, start in ((_ids("a")[1], at), (_ids("b")[1], at + WORK_S)):
        s = decide(advance(s, r, start), r, start, TapCard(card))
        for t in range(start + 60, start + WORK_S + 1, 60):
            step = advance_logged(s, r, t)
            s, lines = step.save, lines + list(step.lines)
            view(s, r)
    return s, lines


def queued(r: Rules, at: int) -> tuple[Save, list[Line]]:
    """Both workings queued at `at`, each for one completion, then away until both have landed."""
    s = advance(new_save(r), r, at)
    s = decide(s, r, at, SetQueue(tuple(QueueEntry(TapCard(_ids(g)[1]), AtLeast(CardCount(_ids(g)[1]), 1, 1)) for g in GROUPS)))
    step = advance_logged(s, r, at + 2 * WORK_S)
    return step.save, list(step.lines)


def expected(fought_a: int) -> dict[str, int]:
    """Group a's chain lands with fought_a fights fought on its runner, b's a fight later, each on its own tally."""
    (ma, ra), (mb, rb) = GROUPS["a"], GROUPS["b"]
    return {"a": min(ma - fought_a % ma, ra), "b": min(mb - (fought_a + 1) % mb, rb + 1)}


def test_each_chain_lands_on_its_own_threat_watched_or_queued() -> None:
    r = world()
    for fought_a in (1, 3, 4, 5):
        at = WORK_S * (fought_a - 1)
        (ws, wl), (qs, ql) = watched(r, at), queued(r, at)
        want = expected(fought_a)
        assert _chained(ws) == _chained(qs) == want, f"fought {fought_a}"
        keys = [f"a_link_{i}" for i in range(1, want["a"] + 1)] + [f"b_link_{i}" for i in range(1, want["b"] + 1)]
        assert _keys(wl) == _keys(ql) == keys
        assert _whole(qs, _ids("a")[2]) == fought_a + 1 and _whole(qs, _ids("b")[2]) == fought_a + 1


def test_the_reach_shown_on_each_card_is_its_own_and_the_reach_run() -> None:
    r = world()
    shown = {str(c.card): (c.runner, c.reach.value, c.due) for c in chain_views(advance(new_save(r), r, WORK_S // 2), r)}
    assert shown == {"jump_a": (ActionId("raid_a"), 2, 4), "jump_b": (ActionId("raid_b"), 3, 6)}
    s, lines = queued(r, WORK_S * 7)
    # a lands at fought 8 (due 4 - 0 = 4, reach 2), b at fought 9 (due 6 - 3 = 3, reach 3)
    assert _chained(s) == {"a": 2, "b": 3}
    s, lines = queued(r, 0)
    # a at fought 1 (due 3, reach 2), b at fought 2 (due 4, reach 3): each runs the reach its card shows
    assert _chained(s) == {"a": 2, "b": 3} and len([k for k in _keys(lines) if k.startswith("b_")]) == 3
