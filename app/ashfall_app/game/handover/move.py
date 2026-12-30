"""The save as a stretch that is carried ends (`Catalogue.carried`): one move, made once. What the table names is kept, under the
name it gives, and the rest of what the economy held is gone. Days count from here (ruling 449).

The opening's needs end here too (ruling 453): they are part of the economy that `_economy` begins afresh. The town's take their place, and everybody starts rested."""
from collections.abc import Callable, Collection, Mapping
from dataclasses import replace
from functools import partial

from ...design.parts.carried import Carry, Keeps
from ...design.catalogue import Catalogue
from ...design.conditions import Facts
from ...design.ids import CrewId, PersonId, StateId
from ...economy.cards import state_of
from ...economy.hands.days import only, waits_of
from ...economy.hands.first_shares import ALL, fresh
from ...economy.skills.tops import lift_of, reach
from ...economy.stages import price
from ...economy.state import CardShare, CardState, Day, Economy, Learned, Mix, MixRule, MixShare, NeedIs, OnStore, Part, Rule, TapRule
from ...economy.steps import begin
from ...economy.stores import Town, amount_in, put
from ...engine.core.ids import CardId, MixId, OfferId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ...story.state import HANDED, Since, Story
from ..calendar import Calendar, Kept, next_turn
from ..drawn import Light
from ..rule_names import can_name
from ..save import Save
from ..town import story_light


def due(save: Save, catalogue: Catalogue) -> bool:
    return HANDED not in save.story.since and any(row.stretch in save.story.ended for row in catalogue.carried)


def unchosen(save: Save, catalogue: Catalogue) -> Mapping[StateId, str]:
    """The states that a choice is carried into and the save says nothing of, by the answer it holds."""
    out = dict[StateId, str]()
    for row in catalogue.carried:
        if row.keeps is Keeps.CHOICE and row.to and StateId(row.to) not in save.story.states and (given := save.story.answered.get(OfferId(row.id))):
            out[StateId(row.to)] = dict(row.values)[str(given.answer)]
    return out


def chosen_late(save: Save, catalogue: Catalogue) -> Save:
    """A save that was handed over before a choice was carried gets it now."""
    if HANDED not in save.story.since or not (missing := unchosen(save, catalogue)):
        return save
    return replace(save, story=replace(save.story, states={**save.story.states, **missing}))


def names_heirs(save: Save, catalogue: Catalogue, facts: Facts) -> Save:
    """A rule on a card that outlives the stretch names the card that has its share, from when the row says (ruling 1157)."""
    if HANDED not in save.story.since:
        return save
    to = {card: heir for card, (until, heir) in catalogue.heirs.items() if facts.holds(until)}
    days = {who: _named_anew(day, to) for who, day in save.economy.days.items() if any(isinstance(r, TapRule) and r.card in to for r in day.rules)}
    return replace(save, economy=replace(save.economy, days={**save.economy.days, **days})) if days else save


def _named_anew(day: Day, to: Mapping[CardId, CardId]) -> Day:
    """The same conditions, place and state. Of two on that card that now wait on the same, the first stays."""
    rules = tuple(replace(rule, card=to.get(rule.card, rule.card)) if isinstance(rule, TapRule) else rule for rule in day.rules)
    asks = [(rule.card, frozenset(waits_of(rule))) if isinstance(rule, TapRule) and rule.card in to.values() else None for rule in rules]
    return only(replace(day, rules=rules), [n for n, ask in enumerate(asks) if ask is None or ask not in asks[:n]])


def hand_over(save: Save, catalogue: Catalogue, town_of: Callable[[Save], Town]) -> Save:
    rows, old, was = catalogue.carried, save.economy, town_of(save)
    calendar, start = _counted_afresh(save.calendar, _light(catalogue, was.facts), save.economy.time)
    back = {row: _went_in(was, row) for row in rows if row.keeps is Keeps.BUILD}
    standing = {row for row in back if row.stands and _finished(was, row)}
    back = {row: dict[StoreId, int]() if row in standing else stores for row, stores in back.items()}
    left = {str(row.leaves): 1 for row, stores in back.items() if stores and row.leaves}
    kept = {StateId(row.id) for row in rows if row.keeps is Keeps.STATE}
    states = {s: v for s, v in save.story.states.items() if s in kept} | dict(unchosen(save, catalogue))
    economy = _economy(save, catalogue)
    economy = replace(economy, cards={**economy.cards, **{CardId(row.id): CardState(stage=state_of(was.economy, CardId(row.id)).stage) for row in standing}})
    save = replace(save, calendar=calendar, economy=replace(economy, tallies={**economy.tallies, **left}), story=_story(replace(save.story, states=states), start))
    for stores in back.values():
        for store, n in stores.items():
            now = put(amount_in(save.economy, store) + n, save.economy.time)   # once, so whole and past the room (856)
            save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, store: now}))
    # last, as what a rule can name is asked of the town as it is from here on: a job may wait on a store that has just been filled
    mixes, days = _hands(old, rows, _alone(catalogue), frozenset(StateId(need.id) for need in catalogue.town_needs), town_of(save))
    return replace(save, economy=replace(save.economy, mixes=mixes, days=days))


def _light(catalogue: Catalogue, facts: Facts) -> Light | None:
    """What the stretch that ends says of the light, by the facts as they are before the move."""
    ends = {row.stretch for row in catalogue.carried}
    return next((story_light(s, facts) for s in catalogue.stretches if s.id in ends), None)


def _counted_afresh(calendar: Calendar, light: Light | None, now: int) -> tuple[Calendar, Since]:
    """This day is day 0, and counts as looked in as soon as somebody has."""
    last = calendar.visited_days[-1]
    kept = Kept(light, next_turn(calendar, now)) if light else None
    return replace(calendar, days=0, visited_days=(last,), kept=kept), Since(0, 0 if last == calendar.dawns else 1)


def _story(story: Story, start: Since) -> Story:
    """Whatever happened before happened as the count starts. A line that was said keeps its day (story/results.py)."""
    return replace(
        story, seen=dict.fromkeys(story.seen, start), since=dict.fromkeys((*story.since, HANDED), start), stages=dict.fromkeys(story.stages, start),
        asked={q: replace(a, first=start, seen=a.seen and start) for q, a in story.asked.items()},
        answered={q: replace(a, at=start) for q, a in story.answered.items()},
        season=replace(story.season, turned=start, looked_in=0),
    )


def _economy(save: Save, catalogue: Catalogue) -> Economy:
    old, now, rows = save.economy, save.economy.time, catalogue.carried
    stores = {StoreId(to): put(amount_in(old, StoreId(row.id)), now) for row in rows if row.keeps is Keeps.STORE and (to := row.to)}
    stores |= {StoreId(row.id): put(int(row.amount * QUANTITY_SCALE), now) for row in rows if row.keeps is Keeps.COUNT and row.amount is not None}
    done = {CardId(row.id): state_of(old, CardId(row.id)).stage for row in rows if row.keeps is Keeps.CARD}
    alone = _alone(catalogue)
    return replace(
        begin(catalogue, save.calendar.first_dawn), time=now, dusk=old.dusk, stores=stores,
        placed={who: crew for who, crew in old.placed.items() if crew not in alone}, town_mixes=old.town_mixes, last_work=old.last_work, worths=old.worths,
        cards={card: CardState(stage=stage) for card, stage in done.items() if stage} | _under_way(old, rows),
        skills={skill: Learned(work=put(0, now), old=level) for skill, level in _levels(old, catalogue).items()},
    )


def _laid(rows: tuple[Carry, ...]) -> Mapping[CardId, CardId]:
    """The background work that goes on under another name."""
    return {CardId(row.id): CardId(row.to) for row in rows if row.keeps is Keeps.CARD and row.to}


def _under_way(old: Economy, rows: tuple[Carry, ...]) -> dict[CardId, CardState]:
    """A load under way goes on as the round it was, so it ends when its tile said (ruling 929)."""
    return {was: state for was in _laid(rows) if (state := state_of(old, was)).ends is not None}


def _levels(old: Economy, catalogue: Catalogue) -> Mapping[SkillId, int]:
    """The level held is the top, and one never touched is at 1."""
    untouched = {skill: 1 for effect in catalogue.effects.values() if (skill := lift_of(effect))}
    return untouched | {skill: reach(had, catalogue.effects).level for skill, had in old.skills.items()}


def _alone(catalogue: Catalogue) -> Mapping[PersonId | CrewId, PersonId]:
    """The crews of one that end with the stretch, and who each is."""
    ends = {row.stretch for row in catalogue.carried}
    return {c.crew: c.lead for c in catalogue.crews if c.stretch in ends and c.lead and len(c.members) == 1}


def _hands(old: Economy, rows: tuple[Carry, ...], alone: Mapping[PersonId | CrewId, PersonId],
           needs: Collection[StateId], after: Town) -> tuple[tuple[Mix, ...], Mapping[PersonId | CrewId, Day]]:
    """Shares under their new names. A card that ends with the stretch keeps its row, and the others have its share (SC43). The day of a crew of one that ends is its person's, before one of
    their own. Whatever else a Day or Orders holds of the opening is cleared, as both are made afresh. `after`: the town once the rest of it has gone over."""
    to = {CardId(row.id): CardId(new) for row in rows if row.keeps is Keeps.SHARE and (new := row.to)}
    laid = _laid(rows)
    stores = {StoreId(row.id): StoreId(row.to or row.id) for row in rows if row.keeps in (Keeps.STORE, Keeps.COUNT)}
    mixes = {mix.id: replace(mix, parts=_parts(mix.parts, to)) for mix in old.mixes}
    works = {mix for mix in mixes if _works(tuple(mixes.values()), frozenset(to.values()), mix, ())}
    days = {who: day for who, day in old.days.items() if who not in alone} | {alone[who]: day for who, day in old.days.items() if who in alone}
    out = dict[PersonId | CrewId, Day]()
    for who, day in days.items():
        kept = [(n, new) for n, rule in enumerate(day.rules) if (new := _goes_on(rule, to, laid, stores, needs, works, mixes, partial(can_name, after, who)))]
        had = only(day, [n for n, _ in kept])
        out[who] = Day(day.active, tuple(new for _, new in kept), had.on, made=had.made, and_on=had.and_on, given=day.given)
    return tuple(mixes.values()), out


def _goes_on(rule: Rule, to: Mapping[CardId, CardId], laid: Mapping[CardId, CardId], stores: Mapping[StoreId, StoreId], needs: Collection[StateId],
             works: Collection[MixId], mixes: dict[MixId, Mix], named: Callable[[CardId], bool]) -> Rule | None:
    """The one place that says which of the player's rules outlive the opening, and as what. A rule goes with the last of its mix's cards
    (ruling 452), or with the card it taps, with either store it reads, or with a need it waits on that the town doesn't have. One that names a job names the job that follows
    (ruling 1155). Where that day's rules can't name it, the rule gets a mix of that job alone, but for background work, which is in no mix."""
    if any(isinstance(when, NeedIs) and when.state not in needs or isinstance(when, OnStore) and when.store not in stores for when in waits_of(rule)):
        return None

    def renamed[W](when: W) -> W | OnStore:
        return replace(when, store=stores[when.store]) if isinstance(when, OnStore) else when
    when, also = renamed(rule.when), renamed(rule.and_when)
    if isinstance(rule, TapRule):
        if (card := laid.get(rule.card) or to.get(rule.card)) is None:
            return None
        return TapRule(renamed(rule.when), card, also) if rule.card in laid or named(card) else MixRule(when, _all_on(card, mixes), also)
    return MixRule(when, rule.mix, also) if rule.mix in works else None


def _all_on(card: CardId, mixes: dict[MixId, Mix]) -> MixId:
    """The first mix that is the card alone, made if there is none."""
    parts = (CardShare(card, ALL),)
    ident = next((mix.id for mix in mixes.values() if mix.parts == parts), None) or fresh(mixes, card)
    mixes.setdefault(ident, Mix(ident, "", parts))
    return ident


def _parts(parts: tuple[Part, ...], to: Mapping[CardId, CardId]) -> tuple[Part, ...]:
    """Two cards that become one stand where the first did, with both shares."""
    out = dict[CardId | MixId, Part]()
    for part in parts:
        if isinstance(part, MixShare):
            out[part.mix] = part
        else:
            card = to.get(part.card, part.card)
            had = out.get(card)
            out[card] = CardShare(card, part.share_bp + (had.share_bp if had else 0))
    return tuple(out.values())


def _works(mixes: tuple[Mix, ...], goes_on: Collection[CardId], mix: MixId, inside: tuple[MixId, ...]) -> bool:
    parts = next((m.parts for m in mixes if m.id == mix), ())
    return any(p.card in goes_on if isinstance(p, CardShare) else p.mix not in inside and _works(mixes, goes_on, p.mix, (*inside, mix)) for p in parts)


def _finished(town: Town, row: Carry) -> bool:
    return state_of(town.economy, CardId(row.id)).stage == town.plan.catalogue.cards[CardId(row.id)].stages


def _went_in(town: Town, row: Carry) -> Mapping[StoreId, int]:
    """What finished stages, the one under way and the pile of the next took, of the stores that get it back."""
    card, state = town.plan.catalogue.cards[CardId(row.id)], state_of(town.economy, CardId(row.id))
    each = price(card, town.facts)
    taken = {store: int(each.get(store, 0) * QUANTITY_SCALE) * state.stage + state.pile.get(store, 0) + state.paid.get(store, 0) for store in row.back}
    return {store: n for store, n in taken.items() if n}
