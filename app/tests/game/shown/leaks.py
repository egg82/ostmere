"""Whether a view holds anything that its save may not show. It reads the save's facts and the catalogue, and none of the code that
fills a view (ashfall_app/game/show): what may be shown is worked out here a second time, from the requirements."""
import re
from collections.abc import Iterable, Iterator, Mapping, Set
from dataclasses import dataclass, fields, is_dataclass, replace
from enum import Enum
from functools import lru_cache
from typing import TypeGuard

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.evaluate import first as chosen
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.sides import words
from ashfall_app.design.cards import Again, Sets, SetTo
from ashfall_app.design.conditions import Atom, Condition, Fact, Facts, Join, atoms_of
from ashfall_app.design.parts.levels import Measures
from ashfall_app.design.effects import CardTarget, On, StoreTarget
from ashfall_app.design.evaluate import reads
from ashfall_app.design.ids import OPENING, ROW_OF, EffectId, PersonId, PlaceId, StateId, person_slot
from ashfall_app.design.records import Line, Slot
from ashfall_app.design.sets import applied
from ashfall_app.economy.food import IN_THE_POT, MEALS
from ashfall_app.economy.hands.mixes import retired, share_to
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.loop import Loop
from ashfall_app.engine.core.ids import CardId, LineKey, OfferId, StoreId
from ashfall_app.game.known import Seam
from ashfall_app.game.page import Ended
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.town import picture, town_light
from ashfall_app.game.town.now import now_of
from ashfall_app.game.visits import facts_of
from ashfall_app.game.work import Named
from ashfall_app.story.state import Result, Said, Scene
from tests.game.shown.head.joined_names import joined_names

BLANK = re.compile(r"\\\{\w+\\\}")
"""A blank in an escaped line. What stands there in a view is a number of the game's own, so only the words around it are compared."""


def _has_words(text: str) -> bool:
    """It has a blank, and words around it. A line that is all blank would let anything through."""
    around, blanks = BLANK.subn("", re.escape(text))
    return bool(blanks and re.search(r"[^\W\d_]", around))


@dataclass(frozen=True)
class May:
    """What one save may show. While a scene is unread, only what was there before it: a card or question somebody has looked at."""

    cards: frozenset[str]
    questions: frozenset[str]
    stores: frozenset[str]
    people: frozenset[str]
    texts: frozenset[str]
    lines: frozenset[str]
    bill: frozenset[str]
    """Lines of the season's bill that have joined it and not left."""
    doing: Mapping[str, frozenset[str]]
    """Who may be in the town's list of people, each with the sentences that may stand in place of their name."""
    named: frozenset[str]
    """Stores that a card on screen makes or takes (SC80): their words may be said. The Stores page holds `stores` alone."""


def _card_stores(catalogue: Catalogue, card: CardId) -> Iterator[str]:
    """Every store that the card's records say it takes or makes."""
    record = catalogue.cards[card]
    yield from (s for case in record.inputs for s in case.value)
    yield from record.brings
    for s, _ in (*record.standing.takes, *record.standing.makes) if record.standing else ():
        yield s
    with_it = (e for e in catalogue.effects.values() if CardTarget(card) in e.each)
    yield from (t.store for e in (*(e for e, _ in record.pays), *with_it) for t in (*e.reaches, *e.within) if isinstance(t, StoreTarget))


def may(save: Save, catalogue: Catalogue) -> May:
    facts, held = facts_of(save, catalogue, Seam()), any(s.lines for s in save.story.unshown)
    looked = save.page.looked
    was = _was(save, catalogue)
    then = facts_of(was, catalogue, Seam())   # once: each reading of it below would measure the town again
    told, town = _told(save, held), Seam().town(save.economy, catalogue, facts)
    mixed = {p.card for m in save.economy.mixes for p in m.parts if isinstance(p, CardShare)}
    mixed |= {new for c in mixed   # the job that took the place of one of them (SC43), if it is open to the player now
              if (new := share_to(town, c)) and retired(town, c) and _card_on(save, catalogue, facts, new)}
    ended = {e.result.finish.card for e in save.page.last.ended if isinstance(e.result, Result)}
    cards = {c.id for c in catalogue.cards.values() if (_card_on(save, catalogue, facts, c.id) or held and c.id in looked.cards)
             and not (held and c.id not in looked.cards)}
    questions = {q for q, a in save.story.asked.items() if not (held and a.seen is None)}
    if not held:
        questions |= {q.id for q in catalogue.questions.values() if q.changes and facts.holds(q.until)
                      and (q.id in save.story.answered or save.story.states.get(StateId(q.id)) is not None)}
    stores = {*save.economy.stores, *(s for c in cards for case in catalogue.cards[CardId(c)].inputs for s in case.value)}
    stores |= {StoreId("roots") for c in cards if c in catalogue.priced_in_points}   # EN88: its price is made up in roots
    stores |= {MEALS for c in cards if (e := catalogue.effects.get(IN_THE_POT)) and CardTarget(c) in e.each and facts.holds(e.when)}   # 839: strips as meals
    bill = [b for b in catalogue.bill if facts.holds(b.joins) and not (b.leaves and facts.holds(b.leaves))]
    answers = [a for q in questions for a in (*catalogue.questions[OfferId(q)].answers, *catalogue.questions[OfferId(q)].changes)]
    costs = [e for a in answers for case in a.cost for e in case.value]
    stores |= {t.store for e in costs for t in e.reaches if isinstance(t, StoreTarget)} | {   # SC17: and what a job that an answer opens takes
        s for c in catalogue.cards.values() if any(c.id in a.queues or any(x.name in a.sets for x in atoms_of(c.when)) for a in answers) for case in c.inputs for s in case.value}
    if save.story.opened == frozenset({OPENING}):   # there a store opens by its own record, held or not
        stores |= {s for s, when in catalogue.opens.stores.items() if then.holds(when)}
    if any(e.on in (On.SHARE, On.HOURS) for e in costs):
        stores.add(StoreId("hours"))  # the word its button's hours of work are counted in
    stores |= {t.store for b in bill for i in b.price if (e := catalogue.effects.get(EffectId(i))) for t in e.reaches if isinstance(t, StoreTarget)}
    stores |= {t.store for b in bill for i in b.price if (q := catalogue.questions.get(OfferId(i))) for a in q.answers   # as the answer that stands said
               if applied(a.sets, lambda _: None).get(StateId(b.id)) == facts.value((Fact.STATE, b.id)) for case in a.cost for e in case.value for t in e.reaches if isinstance(t, StoreTarget)}
    moved = {s for x in save.story.unshown for s in x.moved}
    lines = {line.id: line for each in catalogue.lines.values() for line in each}
    speakers = {lines[s.line].who for s in told if s.line in lines}
    hurt = {h.person for e in save.page.last.ended for h in e.hurts}
    met = _met(save, catalogue, told, was, then)
    doing = _doing(save, catalogue, facts, then, cards, met - {"player"}, held)
    known = (*_known(catalogue, met, then), *_worked(catalogue, then))
    return May(frozenset(cards | mixed | ended), frozenset(questions), frozenset(stores | moved), frozenset({"player"} | speakers | hurt | met),
               frozenset({*_texts(save, catalogue, facts, cards | mixed | ended, questions, told, held, then if held else facts), *_store_needs(save, catalogue, cards | mixed | ended), *(x.text for x in known)}),
               frozenset({*(s.line for s in told), *(x.id for x in known)}), frozenset(b.id for b in bill), doing,
               frozenset(s for c in cards for s in _card_stores(catalogue, CardId(c))) & catalogue.named_stores)


def _known(catalogue: Catalogue, met: Set[str], then: Facts) -> list[Line]:
    """SC52: what is known of each person met, by the facts from before the scenes that nobody has read. Of each `seq` the first that holds."""
    out = dict[tuple[str, object], Line]()
    for x in (x for p in sorted(met) for x in catalogue.lines.get(person_slot(PersonId(p)), ()) if then.holds(x.when)):
        out.setdefault((str(x.where), x.seq), x)
    return list(out.values())


def _worked(catalogue: Catalogue, then: Facts) -> list[Line]:
    """SC52, the town's long work: of each row the first line that holds, the latest stretch's looked at first, by the facts
    from before the scenes that nobody has read."""
    order = {s.id: s.order for s in catalogue.stretches}
    rows = (sorted(catalogue.lines.get(f"long_work:{row}", ()), key=lambda x: -order[x.stretch]) for row in ("dead", "paper", "road", "record", "north"))
    return [held for lines in rows if (held := next((x for x in lines if then.holds(x.when)), None)) is not None]


def _doing(save: Save, catalogue: Catalogue, facts: Facts, then: Facts, cards: Set[str], met: Set[str], held: bool) -> dict[str, frozenset[str]]:
    """Ruling 522. Each person's own names, and only the cards on screen."""
    template = next((str(s.fields["text"]) for s in catalogue.screens if (s.kind, s.id) == ("ui-words", "state:doing")), "")
    jobs = [job for c in cards for job in _held(catalogue, facts, f"card:{c}", held)]
    jobs += [str(s.fields["text"]) for s in catalogue.screens if (s.kind, s.id) == ("ui-words", "state:idle")]   # on no card
    jobs += [str(s.fields["text"]) for s in catalogue.screens if (s.kind, s.id) == ("ui-words", "state:off_short")]   # or on a day off (SC72)
    jobs += [str(s.fields["text"]) for s in catalogue.screens if (s.kind, s.id) == ("ui-words", "state:at_work")]   # on nothing that may be named
    jobs += [str(s.fields["text"]) for s in catalogue.screens if s.kind == "ui-words" and s.id.startswith("claim:")]   # a claim's own word (702)
    jobs += [c.words for c in save.economy.claims if c.words]   # or the button of the answer that made it
    names = {p: {case.value for s in catalogue.screens if (s.kind, s.id) == ("people", p) and "name" in s.fields and then.holds(s.when)
                 for case in words(s.fields["name"])} or {p.capitalize()} for p in met}
    return {p: frozenset(template.replace("{person}", n).replace("{job}", job) for n in names[p] for job in jobs if template) for p in met}


def _was(save: Save, catalogue: Catalogue) -> Save:
    """What the unread scenes set is put back."""
    story, waiting = save.story, (*save.story.unshown, *save.story.landed)
    states, new = dict(story.states), {s.beat for s in waiting if s.first}
    for scene in reversed(waiting):
        states = {k: v for k, v in {**states, **scene.was}.items() if k not in scene.unset}
    seen = {b: at for b, at in story.seen.items() if b not in new}
    return replace(save, story=replace(story, states=states, seen=seen))


def _met(save: Save, catalogue: Catalogue, told: list[Said], was: Save, facts: KeptFacts) -> set[str]:
    """Rulings 521 and 549: the people of each scene that has been read, whoever has said a line, whoever asks a question that has been
    opened, and whom the town's picture draws or has been on screen drawing. What an unread scene set is put back first, so that nobody it brings is drawn."""
    story, waiting = save.story, (*save.story.unshown, *save.story.landed)
    seen = was.story.seen
    at = now_of(catalogue, was.story, Loop(save.economy, catalogue, facts).now())
    drawn = picture(catalogue, facts, PlaceId("town"), town_light(catalogue, facts, save.calendar, save.economy.time), at)
    late = [s for e in save.page.last.ended if _waits(save, e, waiting) for s in e.result.lines]
    held = {s.line for s in (*(s for x in waiting for s in x.lines), *late, *(save.page.last.talk if waiting else ()))}
    lines = story.said - held | {s.line for s in told}
    spoke = {x.who for each in catalogue.lines.values() for x in each if x.id in lines and x.text}
    asked = {p for q in save.page.looked.questions if q in catalogue.questions for p in catalogue.questions[q].who}
    return asked | {*(p for b in seen if b in catalogue.beats for p in catalogue.beats[b].who if p not in catalogue.beats[b].heard), *spoke, *save.page.looked.people,
            *(f.person for f in (drawn.figures if drawn else ()))}


def _waits(save: Save, ended: Ended, unread: tuple[Scene, ...]) -> bool:
    """A scene nobody has read happened before this job ended."""
    times = [save.page.happened[s.beat] for s in unread if s.beat in save.page.happened]
    return bool(times) and min(times) < ended.at


def _told(save: Save, held: bool) -> list[Said]:
    """Every line that this visit says, and the Book: the journal and the notes. After an unread scene nothing of the visit's talk."""
    last, scene = save.page.last, next((s for s in save.story.unshown if s.lines), None)
    ended = [s for e in last.ended if not _waits(save, e, save.story.unshown) for s in e.result.lines]
    first = min((s.dawn for x in save.story.unshown for s in x.lines), default=save.calendar.days + 1)
    book = [s for s in (*save.story.journal, *(n.said for n in save.page.notes)) if s.dawn < first]
    top = (save.page.top_line,) if save.page.top_line else ()
    return [*(scene.lines if scene else ()), *last.coming_home, *ended, *top, *save.page.stood, *(() if held else last.talk), *book]


def _done(save: Save, catalogue: Catalogue, card: CardId) -> bool:
    record, state = catalogue.cards[card], save.economy.cards.get(card)
    return record.stages is not None and record.between is None and state is not None and state.stage >= record.stages


def _card_on(save: Save, catalogue: Catalogue, facts: Facts, card: CardId) -> bool:
    record, state = catalogue.cards[card], save.economy.cards.get(card)
    return not _done(save, catalogue, card) and (facts.holds(record.when) or state is not None and state.trip is not None)


def _texts(save: Save, catalogue: Catalogue, facts: Facts, cards: Set[str], questions: Set[str], told: list[Said], held: bool, then: Facts) -> Iterator[str]:
    """Each line as it is written, its blanks in it."""
    yield from (next(c.value for c in m.shows if facts.holds(c.when)) for m in catalogue.maps if facts.holds(m.when))
    yield from (s.text for s in told)
    spoken = {s.line for s in told}   # what is tapped before one of them goes on
    yield from (x.tap.name for each in catalogue.lines.values() for x in each if x.id in spoken and x.tap and x.tap.name)
    yield from (f"Day {s.dawn + 2}" for s in told)   # the title of its page in the Book
    yield from (m.name for m in save.economy.mixes)
    town = Seam().town(save.economy, catalogue, facts)
    yield from joined_names(save.economy.mixes, lambda c: {x for job in {c, share_to(town, c) if retired(town, c) else None} if job in cards
                                                           for x in _held(catalogue, facts, f"card:{job}", held)}, "idle")
    for s in catalogue.screens:
        if s.kind == "ui-words":
            yield from (str(s.fields[k]) for k in ("text", "plural", "link_words", "link") if k in s.fields)
        elif s.kind in ("people", "pages") and "name" in s.fields and (held or facts.holds(s.when)):
            cases = words(s.fields["name"])   # one name, or a list read first match first
            now = chosen(cases, facts.holds)
            yield from (case.value for case in cases) if held else (now,) if now else ()
    for s in catalogue.screens:
        if s.kind == "pages" and (held or facts.holds(s.when)):   # how it is reached and what it became (SC32, SC33)
            for cases in (words(s.fields[k]) for k in ("reached", "became") if s.fields.get(k)):
                now = chosen(cases, facts.holds)
                yield from (case.value for case in cases) if held else (now,) if now else ()
    playing = next((x for x in save.story.unshown if x.lines), None)   # its picture's own words, for where it is told
    for s in catalogue.screens:
        if playing and s.kind == "pictures" and s.id in {case.value for case in catalogue.beats[playing.beat].backdrop} and "name" in s.fields:
            yield str(s.fields["name"])
    for card in cards:
        yield from _held(catalogue, facts, f"card:{card}", held)
        for fact, step in {name for when in catalogue.cards[CardId(card)].needs.values() for name in reads(when)}:
            if fact is Fact.DONE:   # what the card waits for is named as the old game has it, on screen or not
                yield from (f"{name} ×{{n}} · have {{have}}" for name in _held(catalogue, facts, f"card:{step}", held))
    for card in catalogue.cards.values():
        if _done(save, catalogue, card.id) and (not card.passes or card.again is Again.TAP):   # the Book's list of what the player finished (587)
            yield from _held(catalogue, facts, f"card:{card.id}", held)
    if "season" in catalogue.states:   # what the season changes, on its card in the head (SC45)
        yield from _held(catalogue, facts, f"card:season_{facts.value((Fact.STATE, 'season'))}", held)
    for q in questions:
        yield from _held(catalogue, facts, f"card:{q}", held)
        asked = catalogue.questions[OfferId(q)]
        yield from _answers(catalogue, facts, asked.id, held)
    for q in catalogue.questions:   # SC20: a closed row's line, of a question answered or settled and not asked now
        if q not in save.story.asked and (q in save.story.answered or save.story.states.get(StateId(q)) is not None):
            yield from _held(catalogue, facts, f"{ROW_OF}{q}", held)
    opened = {s.id: s.order for s in catalogue.stretches if s.id in save.story.opened}
    goals = [x for x in catalogue.lines.get(Slot.GOAL, ()) if x.stretch in opened]
    newest = max((opened[x.stretch] for x in goals), default=0)
    first = next((x for x in goals if opened[x.stretch] == newest and facts.holds(x.when) and facts.holds(x.hush)), None)
    asked = {str(q) for q, on in save.story.asked.items() if on.seen is None} if held else set[str]()
    changed = _by_scenes(save, catalogue) | asked if held else asked
    before = next((x for x in goals if opened[x.stretch] == newest and then.holds(x.when) and then.holds(x.hush)), None)   # it stood before the scenes too
    yield from (x.text for x in goals if (x is first or held) and not (x is first and _reads(catalogue, x.when) & (asked if x is before else changed)))


def _store_needs(save: Save, catalogue: Catalogue, cards: Set[str]) -> Iterator[str]:
    """The line for a store that a card's next stage is short of, had or not (SC80)."""
    words = {s.id: s.fields for s in catalogue.screens if s.kind == "ui-words" and "text" in s.fields}
    for card in cards:
        state = save.economy.cards.get(CardId(card))
        needs = catalogue.cards[CardId(card)].needs.get((state.stage if state else 0) + 1)
        for part in needs.parts if isinstance(needs, Join) and needs.every else (needs,):
            record = catalogue.states.get(StateId(part.name)) if isinstance(part, Atom) and part.fact is Fact.STATE else None
            level = record.level if record else None
            if level and level.measures is Measures.STORE and level.of in catalogue.named_stores:
                asks, item = str(words["wait:store"]["text"]).replace("{n}", str(int(level.level))), words[f"item:{level.of}"]
                yield from (asks.replace("{store}", str(item[k])) + str(words["wait:have"]["text"]) for k in ("text", "plural") if k in item)


def _by_scenes(save: Save, catalogue: Catalogue) -> set[str]:
    """What the unread scenes changed. A goal that is first now and reads any of it, or of the questions that wait behind them, may be new."""
    scenes = {s.beat for s in save.story.unshown}
    lines = [x.sets for b in scenes for x in catalogue.lines.get(str(b), ())]
    return {str(b) for b in scenes} | {str(k) for sets in (*(catalogue.beats[b].sets for b in scenes), *lines) for k in sets}


def _reads(catalogue: Catalogue, when: Condition) -> set[str]:
    """Every name in it, and in the rules of the states it names."""
    out, todo = set[str](), [n for _, n in reads(when)]
    while todo:
        name = todo.pop()
        if name not in out:
            out.add(name)
            todo += [n for case in catalogue.rules.get(name, ()) for _, n in reads(case.when)]
    return out


def _held(catalogue: Catalogue, facts: Facts, where: str, held: bool) -> Iterator[str]:
    yield from (x.text for x in catalogue.lines.get(where, ()) if held or facts.holds(x.when))


def _answers(catalogue: Catalogue, facts: Facts, name: OfferId, held: bool) -> Iterator[str]:
    q = catalogue.questions[name]
    keys = {*([q.told] if q.told else []), *([q.holds] if q.holds else [])}
    for a in (*q.answers, *q.changes):
        greyed = next((c.value for c in a.greys if facts.holds(c.when)), None)
        stands = _stands(facts, a.sets) or a in q.changes and any(b.id == a.id and _stands(facts, b.sets) for b in q.answers)
        if held or facts.holds(a.when) or greyed or stands:
            keys |= {*a.card, *([greyed] if greyed and not facts.holds(a.when) else [])}
    yield from (text for k in keys for text in _versions(catalogue, facts, k, held))


def _stands(facts: Facts, sets: Sets) -> bool:
    """How things are now is on the page even where it can't be picked again."""
    plain = {k: to.value for k, to in sets.items() if isinstance(to, SetTo)}
    return bool(plain) and all(facts.value((Fact.STATE, k)) == v for k, v in plain.items())


def _versions(catalogue: Catalogue, facts: Facts, key: LineKey, held: bool) -> list[str]:
    """A record names a line's first version (389): what may be shown is the first at that place and seq whose `when` holds."""
    there = next(([y for y in each if y.seq == x.seq] for each in catalogue.lines.values() for x in each if x.id == key), list[Line]())
    if held:
        return [x.text for x in there]
    return [x.text for x in there if facts.holds(x.when) and facts.holds(x.hush)][:1]


@lru_cache(maxsize=None)
def _blanked(text: str) -> re.Pattern[str]:
    """The text with anything in its blanks. The sheets' own, so each is made once in a run."""
    return re.compile(BLANK.sub(".+", re.escape(text)))


def leaks(got: View, save: Save, catalogue: Catalogue) -> list[str]:
    """Each thing in the view that `may` doesn't have, as where it is and its id."""
    ok = may(save, catalogue)
    kinds: dict[Named, frozenset[str]] = {Named.CARD: ok.cards, Named.STORE: ok.stores | ok.named, Named.PERSON: ok.people}
    texts = {" ".join(t.split()) for t in ok.texts} | {""} | {p.capitalize() for p in ok.people}
    filled = re.compile("|".join(BLANK.sub(".+", re.escape(t)) for t in texts if _has_words(t)) or "(?!)")
    out = [f"name {k.value} {i}" for k, i in got.names if i not in kinds.get(k, {i})]
    out += [f"person {p.person}" for p in got.people if p.person not in ok.doing]
    out += [f"doing of {p.person}" for p in got.people if p.doing is not None
            and not any(t == p.doing or "{" in t and p.doing.startswith(t[:t.index("{")]) and _blanked(t).fullmatch(p.doing) for t in ok.doing.get(p.person, ()))]
    out += [f"card {c.card}" for c in got.cards if c.card not in ok.cards]
    out += [f"question {q.question}" for q in got.questions if q.question not in ok.questions]
    out += [f"asker of {q.question}: {p}" for q in got.questions for p in q.asks if p not in ok.people]
    out += [f"store {s.store}" for s in got.stores if s.store not in ok.stores]
    out += [f"store of {q.question}: {s}" for q in got.questions for a in q.answers for s, _, _ in (*a.cost, *(a.starts.cost if a.starts else ())) if s not in catalogue.stores]
    for where, value in _strings(replace(got, people=tuple(replace(p, doing=None) for p in got.people))):   # `doing` is held above, to its own person
        if where.rsplit(".", 1)[-1] in TEXTS and (said := " ".join(value.split())) not in texts and not filled.fullmatch(said):
            out.append(f"text at {where}")
        if where.endswith(".line") and value not in (ok.bill if where == "view.bill.rows.line" else ok.lines | set(got.words)):
            out.append(f"line {where} {value}")
    return out


TEXTS = {"text", "goal", "lines", "told", "holds", "words", "name", "names", "town", "next", "changes", "sections", "waits", "doing",
         "kept", "reached", "became", "past", "counts", "title", "count", "gone", "shows", "row_line", "in_full"}
"""Fields of a view that hold words. Any other string in it is an id, which `names` has to hold as well."""


def _is_map(x: object) -> TypeGuard[Mapping[object, object]]:
    return isinstance(x, Mapping)


def _is_row(x: object) -> TypeGuard[Iterable[object]]:
    return isinstance(x, tuple | list)


def _strings(x: object, where: str = "view") -> Iterator[tuple[str, str]]:
    if isinstance(x, Enum) or x is None:
        return
    if isinstance(x, str):
        yield where, x
    elif is_dataclass(x) and not isinstance(x, type):
        for f in fields(x):
            yield from _strings(getattr(x, f.name), f"{where}.{f.name}")
    elif _is_map(x):
        for v in x.values():
            yield from _strings(v, where)
    elif _is_row(x):
        for v in x:
            yield from _strings(v, where)

