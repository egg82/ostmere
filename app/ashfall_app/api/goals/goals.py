"""View.goals: what the open story beats wait on, read off the engine's pending triggers and the content's goals
(rules/goals.py; contract/goals/goals.txt, "Goals")."""
from collections.abc import Mapping

from ... import engine as e
from ...rules.goals import GoalDef
from .. import convert
from . import goal_models as g

_STOPPED = -1
"""Stands for a stopped clock in `clocks`, sorting before every time."""


def goals(save: e.Save, rules: e.Rules, v: e.View, defs: Mapping[str, GoalDef]) -> list[g.Goal]:
    """Every store, card and skill an open story beat waits on that is in play, at its lowest target, in content order;
    a require on an unlock waits on what the earliest trigger giving it waits on. Then one clock: the first stopped one
    (the player can start it: a standing action that moves its store is unlocked, and that store is still, or a store
    that keeps it moving is dry) ahead of any running
    clock, else the soonest with a time, with the unlocked stores that keep each clock landing then moving (for a
    stopped clock, only the dry ones: the wait line names its first feed as the store it ran out of).
    Open: unfired, with each require held or given by an unfired trigger (engine pending)."""
    pend = {str(p.trigger): p for p in e.pending(save, rules, defs.keys())}
    givers = _givers(rules, pend)
    in_play = {str(c.card) for c in v.cards} | {str(u.id) for u in v.unlocked if u.kind is e.UnlockKind.STORE}
    skills = {str(b.skill) for b in v.skills}
    shown = {str(u.id) for u in v.unlocked if u.kind is e.UnlockKind.STORE}
    work: dict[tuple[str, str | None], GoalDef] = {}
    clocks: list[tuple[int, GoalDef]] = []
    for t in rules.triggers:
        p = pend.get(t.id)
        if p is None:
            continue
        for d, at, held in _parts(t, p, givers, defs):
            if d.kind == "clock":
                clocks += [(at, d)] if at is not None else [(_STOPPED, d)] if stopped(save, rules, v, d, held) else []
            elif _shown(d, in_play, skills):
                held = work.get((d.kind, d.subject))
                work[(d.kind, d.subject)] = d if held is None or d.target < held.target else held
    out = [_goal(save, rules, d) for d in work.values()]
    if not clocks:
        return out
    at = min(x[0] for x in clocks)
    fed = dict.fromkeys(s for t, d in clocks if t == at for s in d.fed_by
                        if s in shown and (at != _STOPPED or _dry(save, rules, s)))
    counted = next((d for t, d in clocks if t == at and d.count is not None), None)
    return out + [g.Goal(kind=g.GoalKind.CLOCK, store=None if counted is None else counted.count, card=None, skill=None,
                         target=0 if counted is None else counted.target,
                         value=None if counted is None else _segment(save, rules, str(counted.count)),
                         at=None if at == _STOPPED else at, feeds=list(fed), stopped=at == _STOPPED)]


def _segment(save: e.Save, rules: e.Rules, store: str) -> g.Segment:
    return convert.segment(e.segment(save, rules, e.StoreId(store)))


def stopped(save: e.Save, rules: e.Rules, v: e.View, d: GoalDef, held: bool) -> bool:
    """A clock with no time is stopped, not unstarted, when a standing action moving its store is unlocked (`v`) and a
    store that keeps it moving is dry, or nothing but that store stands in its way (`held`). With every mover locked it
    waits on the story."""
    unlocked = any(str(b.action) in d.movers for b in v.standing)
    return unlocked and ((d.on_store and held) or any(_dry(save, rules, s) for s in d.fed_by))


def _dry(save: e.Save, rules: e.Rules, store: str) -> bool:
    return e.segment(save, rules, e.StoreId(store)).start_value == 0


def _parts(t: e.TriggerDef, p: e.Pending, givers: Mapping[e.Unlock, list[e.Pending]],
           defs: Mapping[str, GoalDef]) -> list[tuple[GoalDef, int | None, bool]]:
    """The beat's own condition, and for a require on an unlock it lacks, what the earliest open trigger giving that
    unlock waits on (one step: the giver's own condition)."""
    own = defs.get(t.id)
    out: list[tuple[GoalDef, int | None, bool]] = [] if own is None else [(own, p.at, p.held)]
    if p.held:
        return out
    for c in t.requires:
        if not isinstance(c, e.AtLeast) or not isinstance(c.subject, e.Unlocked):
            continue
        given = givers.get(c.subject.unlock)
        if given:
            q = min(given, key=lambda x: x.at if x.at is not None else 2**62)
            d = defs.get(q.trigger)
            out += [] if d is None else [(d, q.at, q.held)]
    return out


def _givers(rules: e.Rules, pend: Mapping[str, e.Pending]) -> dict[e.Unlock, list[e.Pending]]:
    """Each unlock to the open triggers giving it, in `pend`'s order (min keeps the first of equal times)."""
    out: dict[e.Unlock, list[e.Pending]] = {}
    for t in rules.triggers:
        if (p := pend.get(t.id)) is not None:
            for u in t.outcome.unlocks:
                out.setdefault(u, []).append(p)
    return out


def _shown(d: GoalDef, in_play: set[str], skills: set[str]) -> bool:
    """`in_play`: the cards in play and the unlocked stores."""
    if d.kind == "card":
        return d.subject in in_play
    if d.kind == "level":
        return d.subject in skills
    return d.subject in in_play or bool(in_play.intersection(d.makers))


def _goal(save: e.Save, rules: e.Rules, d: GoalDef) -> g.Goal:
    if d.kind == "store" and d.subject is not None:
        seg = convert.segment(e.segment(save, rules, e.StoreId(d.subject)))
        return g.Goal(kind=g.GoalKind.STORE, store=d.subject, card=None, skill=None, target=d.target, value=seg, at=None,
                      feeds=[], stopped=False)
    if d.kind == "fight" and d.tally is not None:
        seg = convert.segment(e.segment(save, rules, e.StoreId(d.tally)))
        return g.Goal(kind=g.GoalKind.FIGHT, store=d.tally, card=d.subject, skill=None, target=d.target, value=seg, at=None,
                      feeds=[], stopped=False)
    if d.kind == "level":
        return g.Goal(kind=g.GoalKind.LEVEL, store=None, card=None, skill=d.subject, target=d.target, value=None, at=None,
                      feeds=[], stopped=False)
    return g.Goal(kind=g.GoalKind.CARD, store=None, card=d.subject, skill=None, target=d.target, value=None, at=None,
                  feeds=[], stopped=False)
