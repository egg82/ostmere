"""The head of the page: the goal, the season, the player's own needs and the stores (SC44 to SC46)."""
import math
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import replace
from fractions import Fraction
from itertools import accumulate

from ....design.conditions import Atom, Condition, Fact
from ....design.effects import CardTarget, Cause, Do, Effect, On, PersonTarget, StoreTarget
from ....design.evaluate import holds
from ....design.ids import EffectId, StateId, StretchId
from ....design.parts.levels import Level
from ....design.records import Slot
from ....design.saying.words import digits
from ....economy.limits.held import gone_out
from ....economy.nights.raids import coming
from ....economy.settling.spans import reaches
from ....economy.skills.learning import SkillNow, skill_of, skills_now
from ....economy.skills.tops import NEW, reach, speed, steps
from ....economy.state import Learned
from ....economy.stores import NO_CAP, STRIPS
from ....engine.core.ids import CardId, LineKey, SkillId, StoreId
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ....story.lines import speaks
from ...blanks import season_left
from ...told import CampView, EndView, FeltView, SeasonView, Spoken, Voice
from ...screen import SkillView, StoreView
from ...views.choices import CardView
from ..desk import Desk
from ..kept import asked_skills


def goal(d: Desk) -> str | None:
    """The first that holds, from the latest stretch to have opened of those with any. None: none does. Past the end of the last open stretch it is
    the edge's own, unless that one asks for an answer (EN159)."""
    order = {s.id: s.order for s in d.catalogue.stretches if s.id in d.save.story.opened}
    wrote = [line for line in d.catalogue.lines.get(Slot.GOAL, ()) if line.stretch in order]
    latest = max((line.stretch for line in wrote), key=lambda s: order[s], default=None)
    said = next((line for line in wrote if line.stretch == latest and speaks(line, d.facts)), None)
    if _past_edge(d) is not None and (said is None or all(fact is not Fact.OPEN for fact, _ in said.when.reads)):
        return d.words.own["state:edge_goal"]
    return None if said is None else d.text(said) or None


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


def season(d: Desk) -> SeasonView | None:
    if not any(d.facts.holds(s.when) for s in d.words.season_card):
        return None
    now = d.facts.value((Fact.STATE, "season"))
    left = None if d.held else season_left(d.save)
    return SeasonView(d.words.own.get(f"season:{now}"), (), None, left)


def felt(d: Desk) -> tuple[FeltView, ...]:
    return tuple(_felt(d))


def _felt(d: Desk) -> Iterator[FeltView]:
    for told in (need.told for need in d.catalogue.needs):
        if told and d.facts.holds(told.opens) and d.facts.holds(Atom(Fact.STATE, told.state)):
            cost = d.words.own[f"need_cost:{told.state}"].replace("{pct}", change(told.times))
            yield FeltView(told.state, d.words.own[f"need:{told.state}"], cost, told.tone)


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
    return tuple(replace(_store(d, store), camp=store == camp, raid=_raid(d, store)) for store in d.stores)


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
    seen = _store(d, store)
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


def _added_up(named: tuple[tuple[str | None, int], ...], whole: int) -> tuple[tuple[str | None, int], ...]:
    """What rounding leaves of the rate goes on the largest row, so that they add up to it."""
    rest = whole - sum(by for _, by in named)
    if not named:
        return named
    at = max(range(len(named)), key=lambda n: abs(named[n][1]))
    return tuple((source, by + rest if n == at else by) for n, (source, by) in enumerate(named))


def _cause(d: Desk, source: str) -> str:
    """What a rate is shown as, so that the rates of one cause are one row. None for a person the player hasn't met, or a card
    they haven't seen."""
    effect = d.catalogue.effects.get(EffectId(source))
    named = effect.shown_as if effect else None
    match named:
        case Cause(word):
            return word if d.cause(word) else ""
        case PersonTarget(person):
            return person if person in d.met else ""
        case CardTarget(card=card):
            seen = any(c.id == card for c in d.cards) or d.facts.holds(Atom(Fact.DONE, card))
            return card if seen and d.texts(f"card:{card}") else ""
        case None:
            return ""


def _by_row(d: Desk, shown: set[CardId], rates: Iterable[tuple[str, Fraction]]) -> dict[str | None, Fraction]:
    """A card on screen is its own row, another source its cause's, and None is what has no name for the player."""
    of: dict[str | None, Fraction] = {}
    for source, by in rates:
        row = str(source) if source in shown else _cause(d, str(source)) or None
        of[row] = of.get(row, Fraction(0)) + by
    return of


def _wants(d: Desk, store: StoreId, shown: set[CardId]) -> tuple[tuple[str | None, int], ...]:
    """Of an empty store that somebody goes short of, what each taker would take of it."""
    takes = [line for line in d.at.table.lines if line.store == store and line.want < 0]
    if all(line.gets <= line.want for line in takes):
        return ()
    of = _by_row(d, shown, ((line.source, line.want) for line in takes))
    return tuple((row, math.floor(by * RATE_SCALE)) for row, by in of.items())


def _store(d: Desk, store: StoreId) -> StoreView:
    economy, shown = d.save.economy, {c.id for c in d.cards}
    lines = [line for line in d.at.table.lines if line.store == store and line.gets]
    of = _by_row(d, shown, ((line.source, line.gets) for line in lines))
    rest = math.floor(of.pop(None, Fraction(0)) * RATE_SCALE)
    named = (*((source, math.floor(by * RATE_SCALE)) for source, by in of.items()), *(((None, rest),) if rest else ()))
    makes = tuple(card.id for card in d.cards if card.standing and any(s == store for s, _ in card.standing.makes))
    seg, new, rated = economy.stores.get(store), store not in d.real.page.looked.stores, store not in d.words.claims
    if seg is None:
        return StoreView(store, None, None, None, (), makes, (), None, None, new, rated=rated)
    if not rated:
        return StoreView(store, None, Segment(economy.time, seg.start_value, 0, None), _limit(d, store), (), makes, (), None, None, new,
                         rated=rated)
    rate, cap = d.at.table.rates.get(store, Fraction(0)), _limit(d, store)
    whole, there = math.floor(rate * RATE_SCALE), seg.start_value
    named = _added_up(named, whole)
    fills = None if cap is None or cap <= there or rate <= 0 else reaches(rate, economy.time, cap - there)
    empties = None if rate >= 0 or there == 0 else reaches(rate, economy.time, -there)
    limit = None if not whole else max(cap, there) if whole > 0 and cap is not None else 0 if whole < 0 else None
    return StoreView(store, None, Segment(economy.time, there, whole, limit), cap, named, makes, (),
                     fills, empties, new, went_out=_out(d, store),
                     untimed=store in d.untimed, wants=_wants(d, store, shown) if not there else ())


def _limit(d: Desk, store: StoreId) -> int | None:
    """The engine holds a store with no limit to NO_CAP, and the page is told it has none."""
    cap = d.at.caps.get(store)
    return None if cap == NO_CAP else cap


def _raid(d: Desk, store: StoreId) -> str | None:
    """Only once a raid has been told (600.1). Nothing while tonight's would take none of the strips: the words have a number to
    give, and none of it would read as raids that cost nothing."""
    if store != STRIPS or not d.save.story.raid_turns or (found := coming(d.at.town)) is None:
        return None
    nights, lost = found
    if not (n := lost.get(store, 0) // QUANTITY_SCALE):
        return None
    words = d.words.own.get("state:wolves_every")
    return None if words is None else words.replace("{d}", digits(nights)).replace("{n}", str(n))


def _out(d: Desk, store: StoreId) -> tuple[str, ...]:
    """What wants some of an empty store and gets none of it, by its rate's `out_as`."""
    rates = (d.catalogue.effects[EffectId(name)] for name in gone_out(d.at.town, d.at.table, store))
    return tuple(d.words.own[f"state:{rate.out_as}"] for rate in rates if rate.out_as)
