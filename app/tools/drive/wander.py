"""What the random player changes beside its answers and jobs: who is where, mixes, rules and Next. Each choice is from what the
view offers at that moment, how often each is tried is `Policy.often`, and the picks are drawn from the seed and the time."""
from __future__ import annotations

import random
from dataclasses import replace
from typing import TYPE_CHECKING

from ashfall_app.design.ids import PLAYER, CrewId, PersonId
from ashfall_app.economy.state import AmountMark, CardShare, MixRule, OnStore, QueuedTap, ShareMark, TapRule
from ashfall_app.engine.core.ids import MixId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game import actions as a
from ashfall_app.game.screen import CardView, View
from ashfall_app.game.work import DayKind, DayView, ScreenKind

from .see import rows

if TYPE_CHECKING:
    from .visit import Visit


def send_party(visit: Visit) -> None:
    """One party that the board has no refusal for: those it opens with, and somebody else it would let along."""
    rng = random.Random(f"{visit.policy.seed}:{visit.now}:party")
    cards = [x for x in visit.town.view().cards if x.most and not x.out and x.back_at is None and not x.unmet_need]
    if not cards:
        return
    card = rng.choice(cards)
    board = visit.town.party(card.card, card.usual)
    if isinstance(board, a.Refusal):
        return
    able = [p for p, why in board.others if not isinstance(why, a.Refusal)]
    people = (*card.usual, *rng.sample(able, min(1, len(able))))[:card.most]
    board = visit.town.party(card.card, people)
    if people and not isinstance(board, a.Refusal) and board.refusal is None:
        visit.act(a.Send(card.card, people), offer=True)


def wander(visit: Visit) -> bool:
    """Returns whether the player then tends the town as the other one does."""
    rng = random.Random(f"{visit.policy.seed}:{visit.now}:wander")
    often = visit.policy.often
    for name, change in CHANGES.items():
        if rng.random() < often[name]:
            change(visit, rng)
    return rng.random() < often["tend"]


def _has(view: View, *screens: ScreenKind) -> bool:
    return any(s.screen in screens for s in view.screens)


def _move(visit: Visit, rng: random.Random) -> None:
    movers = [p for p in visit.town.view().people if p.goes_to]
    if not movers:
        return
    person = rng.choice(movers)
    to = [g for g in person.goes_to if person.group is None or str(g) != person.group.who]
    if to:
        visit.act(a.PlacePeople((person.person,), rng.choice(to)), offer=True)


def _town_mix(visit: Visit, rng: random.Random) -> None:
    """A new town mix, a new name for one, or one deleted."""
    view = visit.town.view()
    towns = [CrewId(d.who) for d in view.days if d.kind is DayKind.TOWN_MIX]
    if not towns:
        return
    movers = [p.person for p in view.people if p.goes_to]
    way = rng.choice(("new", "name", "delete"))
    if way == "new" and movers:
        visit.act(a.NewTownMix(rng.choice(movers), _new_id(visit, "t"), ()))
    elif way == "name":
        visit.act(a.NameTownMix(rng.choice(towns), f"n{rng.randrange(100)}"))
    elif way == "delete" and len(towns) > 1:
        visit.act(a.DeleteTownMix(rng.choice(towns[1:])))


def _takes(view: View, day: DayView) -> list[CardView]:
    """The jobs that a mix of this day can take, as CardView.crews_job and DayView.may_add say."""
    if day.who == PLAYER:
        return [x for x in view.cards if x.mixable and x.theirs is None]
    return [x for x in view.cards
            if x.mixable and (x.card in day.may_add or day.kind is DayKind.TOWN_MIX and not x.crews_job and x.theirs is None)]


def _new_id(visit: Visit, head: str) -> MixId:
    have = {str(x.id) for x in visit.town.view().mixes}
    return MixId(next(x for n in range(len(have) + 1) if (x := f"{head}{n}") not in have))


def _shares(cards: list[CardView]) -> tuple[CardShare, ...]:
    return tuple(CardShare(x.card, 10_000 // len(cards)) for x in cards)


def _write_mix(visit: Visit, rng: random.Random) -> None:
    view = visit.town.view()
    if not _has(view, ScreenKind.MIXES, ScreenKind.RULES, ScreenKind.TOWN):
        return
    day = rng.choice(view.days)
    cards = _takes(view, day)
    if not cards:
        return
    mix = _new_id(visit, "w")
    parts = _shares(rng.sample(cards, min(len(cards), rng.randint(1, 3))))
    if visit.act(a.SaveMix(mix, parts, str(mix)), offer=True):
        who = PLAYER if day.who == PLAYER else CrewId(day.who)
        visit.act(a.RunMix(who, mix), offer=True)


def _edit_mix(visit: Visit, rng: random.Random) -> None:
    view = visit.town.view()
    if not view.mixes:
        return
    mix = rng.choice(view.mixes)
    user = next((d for d in view.days if d.active == mix.id), view.days[0])
    have = list(mix.parts)
    spare = [x for x in _takes(view, user) if all(getattr(p, "card", None) != x.card for p in have)]
    if have and (not spare or rng.random() < 0.5):
        del have[rng.randrange(len(have))]
    elif spare:
        have.append(CardShare(rng.choice(spare).card, 1))
    else:
        return
    parts = tuple(replace(p, share_bp=10_000 // len(have)) for p in have)
    visit.act(a.SaveMix(mix.id, parts, None))


def _delete_mix(visit: Visit, rng: random.Random) -> None:
    mixes = visit.town.view().mixes
    if mixes:
        visit.act(a.DeleteMix(rng.choice(mixes).id), offer=True)


def _take_off_mix(visit: Visit, rng: random.Random) -> None:
    on = [d for d in visit.town.view().days if d.kind is DayKind.PERSON and d.who != PLAYER and d.active is not None]
    if on:
        visit.act(a.RunMix(PersonId(rng.choice(on).who), None), offer=True)


def _who(day: DayView) -> PersonId | CrewId:
    return PersonId(day.who) if day.kind is DayKind.PERSON else CrewId(day.who)


def _write_rule(visit: Visit, rng: random.Random) -> None:
    view = visit.town.view()
    if not _has(view, ScreenKind.RULES):
        return
    day = rng.choice(view.days)
    stores = [x for x in view.stores if x.rated and not x.find]
    cards = _takes(view, day)
    if not stores or not cards:
        return
    store, card = rng.choice(stores), rng.choice(cards)
    until = ShareMark(10_000) if store.cap else AmountMark(2 * QUANTITY_SCALE)
    when = OnStore(store.store, False, AmountMark(QUANTITY_SCALE), until)
    if day.who == PLAYER and card.queue_as is not None:
        rule = TapRule(when, card.card)
    else:
        mix = _new_id(visit, "r")
        if not visit.act(a.SaveMix(mix, _shares([card]), str(mix)), offer=True):
            return
        rule = MixRule(when, mix)
    kept = next(d.rules for d in visit.town.view().days if d.who == day.who)
    at = rng.randint(0, len(kept))
    visit.act(a.SetRules(_who(day), (*kept[:at], rule, *kept[at:])))


def _change_rule(visit: Visit, rng: random.Random) -> None:
    """Two rules change places, or one lets go at another mark."""
    ruled = [d for d in visit.town.view().days if d.rules]
    if not ruled:
        return
    day = rng.choice(ruled)
    have = list(day.rules)
    i, j = rng.randrange(len(have)), rng.randrange(len(have))
    rule = have[i]
    if i != j:
        have[i], have[j] = have[j], have[i]
    elif isinstance(rule.when, OnStore) and isinstance(rule.when.until, ShareMark):
        have[i] = replace(rule, when=replace(rule.when, until=ShareMark(rng.choice((2_500, 5_000, 7_500, 10_000)))))
    else:
        return
    visit.act(a.SetRules(_who(day), tuple(have)))


def _drop_rule(visit: Visit, rng: random.Random) -> None:
    ruled = [d for d in visit.town.view().days if d.rules]
    if ruled:
        day = rng.choice(ruled)
        i = rng.randrange(len(day.rules))
        visit.act(a.SetRules(_who(day), (*day.rules[:i], *day.rules[i + 1:])), offer=True)


def _reorder_next(visit: Visit, rng: random.Random) -> None:
    have = list(rows(visit.town.view()))
    if len(have) > 1:
        rng.shuffle(have)
        visit.act(a.SetQueue(tuple(have)), offer=True)


def _take_off_next(visit: Visit, rng: random.Random) -> None:
    have = rows(visit.town.view())
    jobs = [i for i, e in enumerate(have) if isinstance(e, QueuedTap) or hasattr(e, "card")]
    if jobs:
        i = rng.choice(jobs)
        visit.act(a.SetQueue((*have[:i], *have[i + 1:])), offer=True)


CHANGES = {"move": _move, "town_mix": _town_mix, "write_mix": _write_mix, "edit_mix": _edit_mix, "delete_mix": _delete_mix,
           "take_off_mix": _take_off_mix, "write_rule": _write_rule, "change_rule": _change_rule, "drop_rule": _drop_rule,
           "reorder_next": _reorder_next, "take_off_next": _take_off_next}
