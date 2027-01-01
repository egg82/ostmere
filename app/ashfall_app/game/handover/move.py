"""The save as a stretch that is carried ends (`Catalogue.carried`): one move, made once. What the table names is kept, under the
name it gives, and the rest of what the economy held is gone. Days count from here (ruling 449).

The opening's needs end here too (ruling 453): they are part of the economy that `_economy` begins afresh. The town's take their place, and everybody starts rested."""
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import replace
from functools import partial

from ...design.parts.carried import Carry, Keeps
from ...design.catalogue import Catalogue
from ...design.conditions import Facts
from ...design.ids import CrewId, PersonId, StateId
from ...economy.cards import state_of
from ...economy.hands.days import only, waits_of
from ...economy.hands.first_shares import ALL, fresh
from ...economy.needs.rules_over import goes_on_with
from ...economy.skills.tops import lift_of, reach
from ...economy.stages import price
from ...economy.state import CardShare, CardState, Day, Economy, Learned, Mix, MixRule, MixShare, OnStore, Part, QueuedMix, Rule, TapRule
from ...economy.steps import begin
from ...economy.stores import Town, amount_in, put
from ...engine.core.ids import CardId, MixId, OfferId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ...story.state import HANDED, Since, Story
from ..calendar import Calendar, Kept, next_turn
from ..drawn import Light
from ..save import Save
from ..town import story_light
from .rule_names import can_name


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


def names_heirs(save: Save, catalogue: Catalogue, town_of: Callable[[Save], Town]) -> Save:
    """A rule on a card that outlives the stretch names the card that has its share, from when the row says (ruling 1157). One on a job whose
    place another took names that one once it is open, if it does what the rule is there for (1183). A mix that counts as such a rule holds
    that one (1194)."""
    gives_way, alone = {*catalogue.can_give_way}, _run_alone(save.economy)
    jobs = [r.card for day in save.economy.days.values() for r in day.rules if isinstance(r, TapRule)] + [card for _, card in alone.values()]
    if gives_way.isdisjoint(jobs):
        return save
    town = town_of(save)
    days = {who: _named_anew(day, rules) for who, day in save.economy.days.items() if (rules := tuple(_named(town, r) for r in day.rules)) != day.rules}
    mixes = tuple(_holding(town, mix, *alone[mix.id]) if mix.id in alone else mix for mix in save.economy.mixes)
    if not days and mixes == save.economy.mixes:
        return save
    return replace(save, economy=replace(save.economy, mixes=mixes, days={**save.economy.days, **days}))


def _run_alone(economy: Economy) -> Mapping[MixId, tuple[MixRule, CardId]]:
    """Each unnamed mix of one job that nothing but one rule runs, with that rule and the job (1194)."""
    days = economy.days.values()
    rules = [r for day in days for r in day.rules if isinstance(r, MixRule)]
    uses = Counter([*(r.mix for r in rules), *(day.active for day in days), *(day.own for day in days),
                    *(entry.mix for entry in economy.orders.queue if isinstance(entry, QueuedMix)),
                    *(part.mix for mix in economy.mixes for part in mix.parts if isinstance(part, MixShare))])
    one = {m.id: m.parts[0].card for m in economy.mixes if not m.name and len(m.parts) == 1 and isinstance(m.parts[0], CardShare)}
    return {r.mix: (r, one[r.mix]) for r in rules if r.mix in one and uses[r.mix] == 1}


def _holding(town: Town, mix: Mix, rule: MixRule, job: CardId) -> Mix:
    """The mix, holding at the same share what 1183 has a rule on its job go on with. Where that does nothing for it, the job stays."""
    card = _goes_to(town, rule, job) or job
    return replace(mix, parts=tuple(replace(part, card=card) for part in mix.parts if isinstance(part, CardShare)))


def _named(town: Town, rule: Rule) -> Rule:
    if not isinstance(rule, TapRule):
        return rule
    made = town.plan.catalogue
    if rule.card in made.heirs and town.facts.holds(made.heirs[rule.card][0]):
        rule = replace(rule, card=made.heirs[rule.card][1])
    return replace(rule, card=_goes_to(town, rule, rule.card) or rule.card)


def _goes_to(town: Town, rule: Rule, job: CardId) -> CardId | None:
    """What a rule on `job` goes on with by 1183, once that is open. None: it stays as it is."""
    new = goes_on_with(town, rule, job)
    return new if new and town.facts.holds(town.plan.catalogue.cards[new].when) else None


def _named_anew(day: Day, rules: tuple[Rule, ...]) -> Day:
    """The same conditions, place and state. Of two on a card newly named that now wait on the same, the first stays."""
    new = {rule.card for rule, was in zip(rules, day.rules) if isinstance(rule, TapRule) and rule != was}
    asks = [(rule.card, frozenset(waits_of(rule))) if isinstance(rule, TapRule) and rule.card in new else None for rule in rules]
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
    mixes, days = _hands(old, rows, _alone(catalogue), town_of(save))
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


def _hands(old: Economy, rows: tuple[Carry, ...], alone: Mapping[PersonId | CrewId, PersonId], after: Town) -> tuple[tuple[Mix, ...], Mapping[PersonId | CrewId, Day]]:
    """Shares under their new names. A card that ends with the stretch keeps its row, and the others have its share (SC43). The day of a crew of one that ends is its person's, before one of
    their own. Whatever else a Day or Orders holds of the opening is cleared, as both are made afresh. `after`: the town once the rest of it has gone over."""
    to = {CardId(row.id): CardId(new) for row in rows if row.keeps is Keeps.SHARE and (new := row.to)}
    laid = _laid(rows)
    stores = {StoreId(row.id): StoreId(row.to or row.id) for row in rows if row.keeps in (Keeps.STORE, Keeps.COUNT)}
    mixes = {mix.id: replace(mix, parts=_parts(mix.parts, to)) for mix in old.mixes}
    days = {who: day for who, day in old.days.items() if who not in alone} | {alone[who]: day for who, day in old.days.items() if who in alone}
    out = dict[PersonId | CrewId, Day]()
    for who, day in days.items():
        rules = tuple(_goes_on(rule, to, laid, stores, mixes, partial(can_name, after, who)) for rule in day.rules)
        out[who] = Day(day.active, rules, day.on, made=day.made, and_on=day.and_on, given=day.given)
    return tuple(mixes.values()), out


def _goes_on(rule: Rule, to: Mapping[CardId, CardId], laid: Mapping[CardId, CardId], stores: Mapping[StoreId, StoreId], mixes: dict[MixId, Mix],
             named: Callable[[CardId], bool]) -> Rule:
    """The one place that says as what each of the player's rules outlives the opening. All do, in their places, and what has no new name
    keeps the one it had: needs/rules_over.py says which are over (1163). One that names a job names the job that follows
    (ruling 1155). Where that day's rules can't name it, the rule gets a mix of that job alone, but for background work, which is in no mix."""

    def renamed[W](when: W) -> W | OnStore:
        return replace(when, store=stores.get(when.store, when.store)) if isinstance(when, OnStore) else when
    when, also = renamed(rule.when), renamed(rule.and_when)
    if isinstance(rule, TapRule):
        if (card := laid.get(rule.card) or to.get(rule.card)) is None:
            return TapRule(renamed(rule.when), rule.card, also)
        return TapRule(renamed(rule.when), card, also) if rule.card in laid or named(card) else MixRule(when, _all_on(card, mixes), also)
    return MixRule(when, rule.mix, also)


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


def _finished(town: Town, row: Carry) -> bool:
    return state_of(town.economy, CardId(row.id)).stage == town.plan.catalogue.cards[CardId(row.id)].stages


def _went_in(town: Town, row: Carry) -> Mapping[StoreId, int]:
    """What finished stages, the one under way and the pile of the next took, of the stores that get it back."""
    card, state = town.plan.catalogue.cards[CardId(row.id)], state_of(town.economy, CardId(row.id))
    each = price(card, town.facts)
    taken = {store: int(each.get(store, 0) * QUANTITY_SCALE) * state.stage + state.pile.get(store, 0) + state.paid.get(store, 0) for store in row.back}
    return {store: n for store, n in taken.items() if n}
