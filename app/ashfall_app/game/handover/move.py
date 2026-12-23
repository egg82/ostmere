"""The save as a stretch that is carried ends (`Catalogue.carried`): one move, made once. What the table names is kept, under the
name it gives, and the rest of what the economy held is gone. Days count from here (ruling 449).

The needs end here too (ruling 453): they are part of the economy that `_economy` begins afresh."""
from collections.abc import Callable, Collection, Mapping
from dataclasses import replace

from ...design.parts.carried import Carry, Keeps
from ...design.catalogue import Catalogue
from ...design.conditions import Value
from ...design.ids import CrewId, PersonId, StateId
from ...economy.cards import state_of
from ...economy.skills.tops import lift_of, reach
from ...economy.stages import price
from ...economy.state import CardShare, CardState, Day, Economy, Learned, Mix, MixRule, MixShare, Part
from ...economy.steps import begin
from ...economy.stores import Town, amount_in, cap, put
from ...engine.core.ids import CardId, MixId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ...story.state import Since, Story
from ..calendar import Calendar
from ..save import Save

HANDED = "handover"
"""Its stamp in Story.since: it has been made."""


def due(save: Save, catalogue: Catalogue) -> bool:
    return HANDED not in save.story.since and any(row.stretch in save.story.ended for row in catalogue.carried)


def hand_over(save: Save, catalogue: Catalogue, town_of: Callable[[Save], Town]) -> Save:
    rows, was = catalogue.carried, town_of(save)
    calendar, start = _counted_afresh(save.calendar)
    back = {row: _went_in(was, row) for row in rows if row.keeps is Keeps.BUILD}
    left: dict[StateId, Value] = {row.leaves: True for row, stores in back.items() if stores and row.leaves and row.leaves in catalogue.states}
    kept = {StateId(row.id) for row in rows if row.keeps is Keeps.STATE}
    states = {s: v for s, v in save.story.states.items() if s in kept} | left
    save = replace(save, calendar=calendar, economy=_economy(save, catalogue), story=_story(replace(save.story, states=states), start))
    for stores in back.values():
        for store, n in stores.items():
            there = amount_in(save.economy, store)
            now = there + max(0, min(n, cap(town_of(save), store) - there))
            save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, store: put(now, save.economy.time)}))
    return save


def _counted_afresh(calendar: Calendar) -> tuple[Calendar, Since]:
    """This day is day 0, and counts as looked in as soon as somebody has."""
    last = calendar.visited_days[-1]
    return replace(calendar, days=0, visited_days=(last,)), Since(0, 0 if last == calendar.dawns else 1)


def _story(story: Story, start: Since) -> Story:
    """Whatever happened before happened as the count starts."""
    return replace(
        story, seen=dict.fromkeys(story.seen, start), since=dict.fromkeys((*story.since, HANDED), start),
        asked={q: replace(a, first=start, seen=a.seen and start) for q, a in story.asked.items()},
        answered={q: replace(a, at=start) for q, a in story.answered.items()},
        season=replace(story.season, turned=start, looked_in=0),
        journal=tuple(replace(said, dawn=0) for said in story.journal),
    )


def _economy(save: Save, catalogue: Catalogue) -> Economy:
    old, now, rows = save.economy, save.economy.time, catalogue.carried
    stores = {StoreId(to): put(amount_in(old, StoreId(row.id)), now) for row in rows if row.keeps is Keeps.STORE and (to := row.to)}
    stores |= {StoreId(row.id): put(int(row.amount * QUANTITY_SCALE), now) for row in rows if row.keeps is Keeps.COUNT and row.amount is not None}
    done = {CardId(row.id): state_of(old, CardId(row.id)).stage for row in rows if row.keeps is Keeps.CARD}
    alone = _alone(catalogue)
    mixes, days = _hands(old, rows, alone)
    return replace(
        begin(catalogue, save.calendar.first_dawn), time=now, dusk=old.dusk, stores=stores, mixes=mixes, days=days,
        placed={who: crew for who, crew in old.placed.items() if crew not in alone}, last_work=old.last_work,
        cards={card: CardState(stage=stage) for card, stage in done.items() if stage},
        skills={skill: Learned(work=put(0, now), old=level) for skill, level in _levels(old, catalogue).items()},
    )


def _levels(old: Economy, catalogue: Catalogue) -> Mapping[SkillId, int]:
    """The level held is the top, and one never touched is at 1."""
    untouched = {skill: 1 for effect in catalogue.effects.values() if (skill := lift_of(effect))}
    return untouched | {skill: reach(had, catalogue.effects).level for skill, had in old.skills.items()}


def _alone(catalogue: Catalogue) -> Mapping[PersonId | CrewId, PersonId]:
    """The crews of one that end with the stretch, and who each is."""
    ends = {row.stretch for row in catalogue.carried}
    return {c.crew: c.lead for c in catalogue.crews if c.stretch in ends and c.lead and len(c.members) == 1}


def _hands(old: Economy, rows: tuple[Carry, ...],
           alone: Mapping[PersonId | CrewId, PersonId]) -> tuple[tuple[Mix, ...], Mapping[PersonId | CrewId, Day]]:
    """Shares under their new names, and idle where a card has none. A rule goes with the last of its mix's cards (ruling 452).
    The day of a crew of one that ends is its person's, before one of their own."""
    to = {CardId(row.id): CardId(new) for row in rows if row.keeps is Keeps.SHARE and (new := row.to)}
    mixes = tuple(replace(mix, parts=_parts(mix.parts, to)) for mix in old.mixes)
    empty = {mix.id for mix in mixes if not _works(mixes, mix.id, ())}
    days = dict[PersonId | CrewId, Day]()
    for who, day in old.days.items():
        if who in days:
            continue
        kept = [n for n, rule in enumerate(day.rules) if _goes_on(rule, empty)]
        days[alone.get(who, who)] = Day(day.active, tuple(day.rules[n] for n in kept), tuple(new for new, n in enumerate(kept) if n in day.on))
    return mixes, days


def _goes_on(rule: MixRule, empty: Collection[MixId]) -> bool:
    """The one place that says which of the player's rules outlive the opening. A rule that taps a card belongs here once there are any
    (ruling 462). Whatever else a Day or Orders holds of the opening is cleared, as both are made afresh."""
    return rule.mix not in empty


def _parts(parts: tuple[Part, ...], to: Mapping[CardId, CardId]) -> tuple[Part, ...]:
    """Two cards that become one stand where the first did, with both shares."""
    out = dict[CardId | MixId, Part]()
    for part in parts:
        if isinstance(part, MixShare):
            out[part.mix] = part
        elif part.card in to:
            card, had = to[part.card], out.get(to[part.card])
            out[card] = CardShare(card, part.share_bp + (had.share_bp if had else 0))
    return tuple(out.values())


def _works(mixes: tuple[Mix, ...], mix: MixId, inside: tuple[MixId, ...]) -> bool:
    parts = next((m.parts for m in mixes if m.id == mix), ())
    return any(isinstance(p, CardShare) or (p.mix not in inside and _works(mixes, p.mix, (*inside, mix))) for p in parts)


def _went_in(town: Town, row: Carry) -> Mapping[StoreId, int]:
    """What finished stages, the one under way and the pile of the next took, of the stores that get it back."""
    card, state = town.plan.catalogue.cards[CardId(row.id)], state_of(town.economy, CardId(row.id))
    each = price(card, town.facts)
    taken = {store: int(each.get(store, 0) * QUANTITY_SCALE) * state.stage + state.pile.get(store, 0) + state.paid.get(store, 0) for store in row.back}
    return {store: n for store, n in taken.items() if n}
