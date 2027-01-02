"""The words for why somebody, or a whole party, can't go, and for what a card of the opening waits for."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from ...design.cards import Card
from ...design.conditions import Atom, Condition, Fact, Join, Op
from ...design.ids import PLAYER, StateId
from ...design.parts.levels import Level, Measures
from ...economy.cardlife.parties import Cant, party_now
from ...economy.cardlife.parties import Why as PartyWhy
from ...economy.cardlife.hurts import in_bed
from ...economy.cards import state_of
from ...economy.needs.cures import gives
from ...economy.placing.party_waits import lacking
from ...economy.skills.tops import NEW, reach
from ...economy.stages import goes_again
from ...economy.stores import Town, amount_in
from ...engine.core.ids import CardId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..actions import Refusal, Why
from ..told import DownView, HurtView, Link, LinkTo
from ..views.choices import Asked
from ..work import Named
from .desk import Desk
from .picked import WHY, keeps
from .said import called

CANT = "cant_now"
"""The page's word for a `why` that the sheets have no word of its own for."""
OWN = {Why.LEFT_OUT: "cant_go_this", Why.GONE: "not_in_town", Why.DOG_ALONE: "dog_alone", Why.BAR_FULL: "grey_bar_full"}
"""Ruling 426."""


def kept_words(d: Desk, refusals: Iterable[Refusal], short_of: int | None = None) -> Mapping[tuple[Named, str], str]:
    """`short_of` is how many more a party needs. None: nobody has counted."""
    out = dict[tuple[Named, str], str]()
    for r in refusals:
        if r.line is None and r.why is not Why.SHORT:
            out[Named.KEEPS, r.why.value] = _word(d, r.why, short_of)
        if r.unfelt is not None:
            out[Named.FELT, r.unfelt] = d.words.own.get(f"need:{r.unfelt}", "")
        if r.card is not None:
            out |= {(Named.NEED, f"{r.card}/{i}"): said for i, said in enumerate(w.words for w in waited_on(d, r.card))}
        for person, by in r.people:
            out[Named.PERSON, person] = called(d, person, d.facts)
            if by != r.why.value:
                out[Named.KEEPS, by] = next(iter(d.texts(f"card:{by}")), "") or _word(d, _why(by), None)
        out |= _hurt_open(d, r)
    return out


def run_waits(d: Desk, card: Card) -> tuple[str | None, tuple[Refusal, ...], tuple[HurtView, ...]]:
    """What a run that goes by itself says of its party while it can't leave (EN89): how many places stand empty, for somebody
    lost for good is not named; who can't go; and the days of those of them who are hurt."""
    state = state_of(d.save.economy, card.id)
    if not goes_again(state, card) or state.trip or state.next_party is None:
        return None, (), ()
    party = party_now(d.at.town, card)
    cant = tuple(c for c in party.missing if c.person in d.met)
    short = party.least - len(party.people)
    more = d.words.page["need_more_people"].replace("{n}", str(short)) if short > 0 else None
    return more, tuple(Refusal(WHY[c.why], people=((c.person, keeps(c)),)) for c in cant), hurts_of(d.at.town, cant)


def party_waits(d: Desk, card: Card) -> tuple[tuple[Refusal, ...], tuple[HurtView, ...]]:
    """Who a job that the player sends people on can't leave without now (1130), and the days of those who are hurt."""
    cant = tuple(c for c in lacking(d.at.town, card) if c.person == PLAYER or c.person in d.met)
    return tuple(Refusal(WHY[c.why], people=((c.person, keeps(c)),)) for c in cant), hurts_of(d.at.town, cant)


def hurts_of(town: Town, cant: Iterable[Cant]) -> tuple[HurtView, ...]:
    """Somebody the story put to bed has no days of their own, so nobody can say for how long."""
    kept = {c.person for c in cant if c.why is PartyWhy.HURT}
    return tuple(HurtView(h.person, h.bed_until, h.work_until) for h in town.economy.hurts if h.person in kept)


def down(d: Desk) -> tuple[DownView, ...]:
    """Everybody the player knows who is off their feet, the player with them: what the page says of them wherever it says what
    somebody is doing now."""
    until = {h.person: h.bed_until for h in d.save.economy.hurts if not h.up}
    return tuple(DownView(who, until.get(who)) for who in sorted(in_bed(d.at.town)) if who == PLAYER or who in d.met)


def halves(d: Desk, refusals: Iterable[Refusal]) -> Mapping[CardId, tuple[Asked, ...]]:
    """The need lines of `kept_words`, each apart, in the same order."""
    return {r.card: tuple(w.asked for w in waited_on(d, r.card)) for r in refusals if r.card is not None}


def _hurt_open(d: Desk, r: Refusal) -> Mapping[tuple[Named, str], str]:
    """Somebody down by what a state says has no record that counts their days, so no end is known."""
    counted = {h.person for h in d.save.economy.hurts}
    if not any(by == Why.HURT.value and person not in counted for person, by in r.people):
        return {}
    return {(Named.KEEPS, Why.HURT.value): d.words.own.get("state:hurt_open", "")}


def _why(by: str) -> Why:
    return next((why for why in OWN if why.value == by), Why.BUSY)


def _word(d: Desk, why: Why, short_of: int | None) -> str:
    page = d.words.page
    if why is Why.PARTY_SIZE and short_of is not None:
        return page.get("need_more_people", "").replace("{n}", str(short_of)) if short_of > 0 else page.get("party_full", "")
    if why is Why.BAR_FULL and f"state:{OWN[why]}" not in d.words.own:
        why = Why.LEFT_OUT   # the sheets have no word for it yet, and this one is true of it
    return d.words.own.get(f"state:{OWN.get(why, CANT)}", page.get(CANT, ""))


@dataclass(frozen=True)
class Waited:
    """A need's line and its halves, and the skill where what it asks for is a level of one."""
    words: str
    asked: Asked
    skill: SkillId | None = None

    def link(self) -> Link | None:
        return None if self.skill is None else Link(LinkTo.SKILL, self.skill, self.words)


def asked_skills(d: Desk, card: CardId) -> frozenset[SkillId]:
    """The skills the card's next stage asks a level of, met or not."""
    needs = d.catalogue.cards[card].needs.get(state_of(d.save.economy, card).stage + 1)
    return frozenset(SkillId(level.of) for part in need_parts(needs) if (level := _asks_level(d, part)) and level.measures is Measures.SKILL)


def waited_on(d: Desk, card: CardId) -> tuple[Waited, ...]:
    """A line for each need of the next stage that isn't met and has words, as main's card draws them: stores and clocks, then
    skills, then steps. A store is named had or not (SC80)."""
    needs = d.catalogue.cards[card].needs.get(state_of(d.save.economy, card).stage + 1)
    lacking = sorted((part for part in need_parts(needs) if not d.facts.holds(part)), key=lambda part: _drawn(d, part))
    return tuple(said for part in lacking if (said := need_line(d, part)))


def need_parts(needs: Condition | None) -> tuple[Condition, ...]:
    if needs is None:
        return ()
    return needs.parts if isinstance(needs, Join) and needs.every else (needs,)


def _drawn(d: Desk, part: Condition) -> int:
    if not isinstance(part, Atom):
        return 0
    if part.fact is Fact.DONE:
        return 2
    state = d.catalogue.states.get(StateId(part.name)) if part.fact is Fact.STATE else None
    return int(state is not None and state.level is not None and state.level.measures is Measures.SKILL)


def _asks_level(d: Desk, part: Condition) -> Level | None:
    """The level that this part asks to be reached."""
    state = d.catalogue.states.get(StateId(part.name)) if isinstance(part, Atom) and part.fact is Fact.STATE else None
    level = state.level if state else None
    return None if level is None or level.at_most else level


def need_line(d: Desk, part: Condition) -> Waited | None:
    level = _asks_level(d, part)
    if level and level.measures is Measures.SKILL:
        return _skill(d, level)
    if level and level.measures is Measures.STORE and (found := found_at(d, (StoreId(level.of),))):
        return found
    return _said(d, part)


def _said(d: Desk, part: Condition) -> Waited | None:
    if not isinstance(part, Atom):
        return None
    if part.fact is Fact.DONE:
        name = CardId(part.name)
        there, stages = state_of(d.save.economy, name).stage, d.catalogue.cards[name].stages
        return _worded(d, "card", next(iter(d.texts(f"card:{name}")), None), stages, there)
    if part.fact is Fact.STAGE and part.op is Op.AT_LEAST and part.against == d.catalogue.cards[CardId(part.name)].stages:
        return _worded(d, "clock", d.words.own.get(f"clock_end:{part.name}"))
    level = _asks_level(d, part)
    if level is None:
        return None
    if level.measures is Measures.STORE and StoreId(level.of) in d.catalogue.named_stores:
        there = amount_in(d.save.economy, StoreId(level.of)) // QUANTITY_SCALE
        return _worded(d, "store", d.words.own.get(f"item:{level.of}"), int(level.level), there)
    return None


def found_at(d: Desk, short: Iterable[StoreId]) -> Waited | None:
    """The level that the next of the first of these comes with: the lowest that a scene not yet played waits for, of a skill
    the player has opened, with all else it waits for holding. None where a card of a stretch that has opened makes the store,
    on screen yet or not."""
    for store in short:
        if any(card.stretch in d.save.story.opened and gives(card, store, d.facts.holds) for card in d.catalogue.cards.values()):
            continue
        waited = [level for beat in d.catalogue.beats.values()
                  if beat.id not in d.save.story.seen and any(m.store == store and not m.takes and d.facts.holds(m.when) for m in beat.moves)
                  and (level := _level_waited(d, beat.when))]
        if waited:
            return _skill(d, min(waited, key=lambda level: (level.level, level.of)))
    return None


def _level_waited(d: Desk, when: Condition) -> Level | None:
    """The skill level that is all `when` still lacks."""
    lacking = [part for part in need_parts(when) if not d.facts.holds(part)]
    if len(lacking) != 1 or not isinstance(part := lacking[0], Atom) or part.fact is not Fact.STATE:
        return None
    state = d.catalogue.states.get(StateId(part.name))
    level = state.level if state else None
    if level is None or level.at_most or level.measures is not Measures.SKILL or SkillId(level.of) not in d.save.economy.skills:
        return None
    return level


def _skill(d: Desk, level: Level) -> Waited | None:
    skill = SkillId(level.of)
    there = reach(d.save.economy.skills.get(skill, NEW), d.catalogue.effects).level
    said = _worded(d, "skill", d.words.own.get(f"skill:{skill}"), int(level.level), there)
    return None if said is None else replace(said, skill=skill)


def _worded(d: Desk, kind: str, name: str | None, n: int | None = None, have: int | None = None) -> Waited | None:
    words = d.words.own.get(f"wait:{kind}")
    if words is None or name is None:
        return None
    asks = words.replace("{when}" if kind == "clock" else f"{{{kind}}}", name).replace("{n}", str(n))
    said = asks if have is None else asks + d.words.own.get("wait:have", "").replace("{have}", str(have))
    return Waited(said, Asked(asks, have))
