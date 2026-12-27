"""The head of the page: the goal, the season, the player's own needs and the stores (SC44 to SC46)."""
import math
from collections.abc import Iterator, Mapping
from dataclasses import replace
from fractions import Fraction
from itertools import accumulate

from ....design.conditions import Atom, Condition, Fact
from ....design.effects import Do, Effect, On, StoreTarget
from ....design.evaluate import holds
from ....design.ids import EffectId, StateId, StretchId
from ....design.opening.needs import Need, NeedTold, Tone
from ....design.parts.levels import Level
from ....design.parts.tap import Lead
from ....design.parts.town_needs import FiresOut, NeedOn, StoreEmpty, WorkedOut
from ....design.records import Slot
from ....design.saying.words import digits
from ....economy.needs.cures import gives_burned
from ....economy.needs.town import at_pace, fires_out, handed, on as town_needs_on
from ....economy.skills.learning import SkillNow, skill_of, skills_now
from ....economy.skills.tops import NEW, reach, speed, steps
from ....economy.state import Learned
from ....economy.stores import amount_in
from ....engine.core.ids import CardId, LineKey, SkillId, StoreId
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ....story.lines import speaks
from ...told import Beside, CampView, EndView, FeltOutView, FeltView, LinkTo, Spoken, Voice
from ...screen import SkillView, StoreView
from ...views.choices import CardView
from ...work import queues_as
from ..desk import Desk
from ..kept import asked_skills
from .store import raid_said, store_view


def goal(d: Desk) -> tuple[str | None, Lead | None]:
    """The first that holds, from the latest stretch to have opened of those with any. None: none does. Past the end of the last open stretch it is
    the edge's own, unless that one asks for an answer (EN159)."""
    order = {s.id: s.order for s in d.catalogue.stretches if s.id in d.save.story.opened}
    wrote = [line for line in d.catalogue.lines.get(Slot.GOAL, ()) if line.stretch in order]
    latest = max((line.stretch for line in wrote), key=lambda s: order[s], default=None)
    said = next((line for line in wrote if line.stretch == latest and speaks(line, d.facts)), None)
    if _past_edge(d) is not None and (said is None or all(fact is not Fact.OPEN for fact, _ in said.when.reads)):
        return d.words.own["state:edge_goal"], None
    text = None if said is None else d.text(said) or None
    return text, said.leads if said and text else None


def _past_edge(d: Desk) -> StretchId | None:
    """The last open stretch, once its own `ends` has held. A save that opened a later one before the edge moved back isn't past it."""
    edge, story = d.catalogue.edge, d.real.story
    return edge if edge in story.ended and not story.opened & d.catalogue.beyond else None


def end(d: Desk) -> EndView | None:
    """The end screen (EN159): after the visit's scenes, once for each place the edge has stood."""
    edge, story = _past_edge(d), d.real.story
    if edge is None or edge in d.real.page.looked.ends or story.landed or any(s.lines for s in story.unshown):
        return None
    lines = tuple(Spoken(LineKey(name), d.words.own[f"state:{name}"], Voice.TELLING, None, None, None, False, None, ()) for name in ("edge_1", "edge_2"))
    return EndView(lines, d.words.own["button:edge_button"], d.words.own["heading:edge_title"], edge)


def felt(d: Desk) -> tuple[FeltView, ...]:
    """The opening's needs, and from the hand-over on the town's."""
    return tuple(_town_felt(d) if handed(d.at.town) else _felt(d))


def _town_felt(d: Desk) -> Iterator[FeltView]:
    for need, entry in town_needs_on(d.at.town):
        word = _ran_out(d, entry)
        yield FeltView(StateId(need.id), d.words.own[f"need:{need.id}"], d.words.own["need_cost:need_slows"].replace("{pct}", change(at_pace(entry.slows))),
                       Tone(need.id), None if word is None else FeltOutView(d.words.own[f"state:{word}"], None))


def _ran_out(d: Desk, entry: NeedOn) -> str | None:
    """The word for what has run out behind a town's need, while it is still out."""
    match entry.brought:
        case FiresOut(of=of):
            return "need_fire_out" if fires_out(d.at.table, of) else None
        case StoreEmpty(store):
            return None if amount_in(d.at.town.economy, store) else f"need_no_{store}"
        case WorkedOut():
            return None


def _felt(d: Desk) -> Iterator[FeltView]:
    for need in d.catalogue.needs:
        if (told := need.told) and d.facts.holds(told.opens) and d.facts.holds(Atom(Fact.STATE, told.state)):
            cost = d.words.own[f"need_cost:{told.state}"].replace("{pct}", change(told.times))
            yield FeltView(told.state, d.words.own[f"need:{told.state}"], cost, told.tone, _out(d, need, told))


def _out(d: Desk, need: Need, told: NeedTold) -> FeltOutView | None:
    """Said while the rate that fills the need is paused on its store, with how much of it starts it again and the way to the first job that gives some of it."""
    text = d.words.own.get(f"need_out:{told.state}")
    fill = need.fill
    if text is None or fill is None or fill.rate is None:
        return None
    paused = next((p for p in d.at.town.economy.pauses if str(p.runner) == str(fill.rate)), None)
    if paused is None:
        return None
    rate = d.catalogue.effects[fill.rate]
    card = next((c.id for c in d.cards if queues_as(c, d.facts) and gives_burned(c, rate, d.facts.holds)), None)
    return FeltOutView(text.replace("{n}", str(math.ceil(Fraction(paused.resume_at, QUANTITY_SCALE)))), None if card is None else Beside(LinkTo.CARD, card))


def change(times: Fraction) -> str:
    """As main writes it: cut to hundredths of a percent, without zeros at the end."""
    return f"{math.trunc((times - 1) * 10000) / 100:+.2f}".rstrip("0").rstrip(".") + "%"


def skills(d: Desk, cards: tuple[CardView, ...]) -> tuple[SkillView, ...]:
    """In the opening each shows by its own record there (SC3); later by its `screen` record, or with none, from the first card on
    screen that trains it or asks for a level of it, and on from then when that card is done."""
    trains: dict[SkillId, list[CardId]] = {}
    for card in d.cards:
        if not card.lesson and (skill := skill_of(card, d.facts)):
            trains.setdefault(skill, []).append(card.id)
    asked = {skill for card in cards for skill in (*asked_skills(d, card.card), *((SkillId(card.unmet_link.id),) if card.unmet_link else ()))}
    done = (d.catalogue.cards[card] for card, state in d.save.economy.cards.items() if state.stage and card in d.catalogue.cards)
    trained = {skill for card in done if not card.lesson and (skill := skill_of(card, d.facts))}
    records = {s.id: s.when for s in d.catalogue.screens if s.kind == "screen"}

    def shows(skill: SkillId) -> bool:
        if d.first_day:
            opens = d.catalogue.opens.skills.get(skill)
            return opens is not None and d.facts.holds(opens)
        when = records.get(f"skill_{skill}")
        return skill in {*trains, *asked, *trained} if when is None else d.facts.holds(when)

    every = dict.fromkeys((*d.catalogue.opens.skills, *sorted({*trains, *asked, *trained, *d.save.economy.skills})))
    shown = [skill for skill in every if shows(skill) and d.words.own.get(f"skill:{skill}")]
    economy = d.at.town.economy
    seen = replace(economy, skills={s: had for s, had in economy.skills.items() if s in shown})
    now = {s.skill: s for s in skills_now(replace(d.at.town, economy=seen), d.at.table.each)}
    return tuple(_skill(d, skill, now.get(skill), tuple(trains.get(skill, ()))) for skill in shown)


def _skill(d: Desk, skill: SkillId, now: SkillNow | None, cards: tuple[CardId, ...]) -> SkillView:
    learned, effects, at = d.save.economy.skills.get(skill, NEW), d.catalogue.effects, d.save.economy.time
    stands = reach(learned, effects)
    there = learned.work.start_value * RATE_SCALE + learned.part
    if stands.next is None:
        return SkillView(skill, stands.level, stands.top, Segment(at, there, 0, None), there, None, d.words.own.get("state:skill_top"), cards)
    to = stands.next * RATE_SCALE
    rate = math.floor(now.pace * RATE_SCALE) if now else 0
    reached = replace(learned, work=replace(learned.work, start_value=stands.next))
    more = speed(reached, effects) / speed(learned, effects) - 1
    faster = d.words.own.get("state:skill_faster") if more > 0 else None
    # the level before began at the most work that still gives one level less
    since = _began(learned, effects, stands.level) * RATE_SCALE
    return SkillView(skill, stands.level, stands.top, Segment(at, there, rate, to if rate else None), since, to,
                     faster and faster.replace("{n}", str(stands.level + 1)).replace("{p}", str(round(more * 100))), cards)


def _began(learned: Learned, effects: Mapping[EffectId, Effect], level: int) -> int:
    """Hand-seconds in all at which this level came, 0 for the one the player began with."""
    marks = accumulate(n for lift in learned.lifts for n in steps(effects[lift]))
    return ([0, *marks])[level - learned.old]


def stores(d: Desk) -> tuple[StoreView, ...]:
    camp = _camp_store(d)
    return tuple(replace(store_view(d, store), camp=store == camp, raid=raid_said(d, store),
                         rounded_up=store in d.catalogue.rounded_up, find=store in d.catalogue.finds) for store in d.stores)


PAYS = "camp_pays:"


def _camp_levels(d: Desk) -> tuple[tuple[StateId, Level], ...]:
    """The levels that have words for what they bring, lowest first."""
    found = (StateId(word.removeprefix(PAYS)) for word in d.words.own if word.startswith(PAYS))
    return tuple(sorted(((state, d.catalogue.levels[state]) for state in found), key=lambda x: x[1].level))


def _camp_store(d: Desk) -> StoreId | None:
    return next((StoreId(level.of) for _, level in _camp_levels(d)), None)


def camp(d: Desk) -> CampView | None:
    """None until the camp's store is on screen and its first level is reached."""
    levels, store = _camp_levels(d), _camp_store(d)
    if store is None or store not in d.stores:
        return None
    reached = sum(d.facts.holds(Atom(Fact.STATE, state)) for state, _ in levels)
    seen = store_view(d, store)
    if not reached or seen.now is None:
        return None
    said = d.words.own
    title = f"{said[f'item:{store}']} {said['camp:camp_reached'].replace('{n}', str(reached))}"
    since = int(levels[reached - 1][1].level * QUANTITY_SCALE)
    if reached == len(levels):
        return CampView(title, seen.now, since, None, None, None, None)
    state, level = levels[reached]
    number, to = str(reached + 1), int(level.level * QUANTITY_SCALE)

    def told(word: str, **blanks: str) -> str:
        out = said[f"camp:{word}"].replace("{level}", number)
        for name, by in blanks.items():
            out = out.replace("{" + name + "}", by)
        return out

    pays = _pays(d, state, said[f"{PAYS}{state}"])
    coming = told("camp_next", pays=pays) if pays else told("camp_unnamed")
    if seen.cap is None or seen.cap >= to:
        return CampView(title, seen.now, since, to, coming, None, None)
    lift = _lifting(d, store)
    waits = told("camp_lifted", card=lift) if lift else told("camp_held")
    return CampView(title, seen.now, since, to, coming, seen.cap, waits)


def _lifting(d: Desk, store: StoreId) -> str | None:
    """The name of the card on screen that next raises the store's cap by being done."""
    shown = {c.id for c in d.cards}
    for effect in d.catalogue.effects.values():
        if effect.on is On.CAP and effect.op is Do.ADD and StoreTarget(store) in effect.reaches and not d.facts.holds(effect.when):
            done = sorted((CardId(name) for fact, name in effect.when.reads if fact is Fact.DONE), key=str)
            if card := next((c for c in done if c in shown), None):
                return next(iter(d.texts(f"card:{card}")), None)
    return None


def _pays(d: Desk, state: StateId, words: str) -> str | None:
    """A level's words with the figures of the records that hang on it. None while they name what isn't on screen, or a
    figure has no record."""
    read = (Fact.STATE, state)

    def with_it(when: Condition) -> bool:
        return holds(when, lambda name: True if name == read else d.facts.value(name))

    caps = [e for e in d.catalogue.effects.values() if e.on is On.CAP and e.op is Do.TIMES and read in e.when.reads]
    paid = next(((c, pay) for c in d.catalogue.cards.values() for pay, _ in c.pays if read in pay.when.reads), None)
    figures: dict[str, str] = {}
    if caps:
        stores = [t.store for e in caps for t in e.reaches if isinstance(t, StoreTarget)]
        times, was = caps[0].amount, d.at.caps.get(stores[0])
        if any(s not in d.stores for s in stores) or not isinstance(times, Fraction) or was is None:
            return None
        figures = {"{pct}": change(times), "{from}": str(was // QUANTITY_SCALE), "{to}": str(int(was * times) // QUANTITY_SCALE)}
    elif paid:
        card, one = paid
        if not d.facts.holds(card.when):
            return None
        alike = [(pay.amount, pay.when) for pay, _ in card.pays if pay.reaches == one.reaches and isinstance(pay.amount, Fraction)]
        figures = {"{from}": digits(sum((by for by, when in alike if d.facts.holds(when)), Fraction(0))),
                   "{to}": digits(sum((by for by, when in alike if with_it(when)), Fraction(0)))}
    for mark, figure in figures.items():
        words = words.replace(mark, figure)
    return None if "{" in words else words
