"""The static checks of the requirements, each a pass over the catalogue that names what is wrong. The compile runs them all."""
from collections.abc import Collection, Iterator, Mapping
from fractions import Fraction
from itertools import product

from ...engine.core.ids import StoreId
from ..cards import ByCrew, ByParty, Card
from ..catalogue import Catalogue
from ..conditions import ALWAYS, Atom, Condition, Fact, Name, Not, Value
from ..effects import CardTarget, CrewTarget, PersonTarget, PlaceTarget, StateTarget, StoreTarget
from ..evaluate import first, holds
from ..ids import KNOWN_OF, OPENING, PLAYER, ROW_OF, StateId
from ..records import Slot, StateKind
from ..sides import listed, parts
from . import checks_names
from .placed import placed
from .released import Row, kept, newcomers

RULED = {"iv-1 gap 49": "game:mark"}
"""EN14: what each gap ruled the game's to keep, and the state that keeps it."""
BESIDE = ("card", "store", "skill", "part")
PARTS = ("mix", "rules", "coming", "settings", "rule_mark")


def problems(made: Catalogue, released: Mapping[str, Row], joins: frozenset[str] = frozenset()) -> tuple[str, ...]:
    return (*checks_names.names(made), *checks_names.given(made), *checks_names.reached(made), *ruled(made), *counted(made), *hurt(made), *whole(made),
            *queued(made), *kept(made, released),
            *newcomers(made, released, joins), *worded(made), *stood(made), *besides(made), *told_apart(made), *after_scenes(made), *known_of(made), *row_of(made), *changes_what(made),
            *linked(made), *placed(made), *works(made), *holding_back(made), *light_only(made))


def works(made: Catalogue) -> Iterator[str]:
    """A crew's `works` are cards there are, and no card of its stretch or an earlier one is the crew's by its own `crew`."""
    order = {s.id: s.order for s in made.stretches}
    for crew in (c for c in made.crews if c.works):
        at = f"{crew.stretch}/{crew.crew}"
        yield from (f"{at}: works {card}, which isn't there" for card in crew.works if card not in made.cards)
        yield from (f"{at}: has works, and card {card.id} is its own" for card in made.cards.values()
                    if isinstance(card.doer, ByCrew) and card.doer.crew == CrewTarget(crew.crew) and order[card.stretch] <= order[crew.stretch])


def light_only(made: Catalogue) -> Iterator[str]:
    """From the first stretch with a card that `keeps_player_out`, nothing may read that such a scene has played, or a state it sets.
    That is: it comes again, and its party can take the player, for any time at any place, or it leaves them on the road."""
    order = {s.id: s.order for s in made.stretches}
    out = min((order[c.stretch] for c in made.cards.values() if c.keeps_player_out), default=len(order) + 1)
    beats = {b.id: b for b in made.beats.values() if b.light_only and order[b.stretch] >= out}
    if not beats:
        return
    sets = {state: b.id for b in beats.values() for group in (b.sets, *(line.sets for line in made.lines.get(b.id, ()))) for state in group}
    asked = {(atom.fact, atom.name) for when, _ in checks_names.conditions(made) for atom in checks_names.atoms(when)}
    for fact, name in sorted(asked, key=str):
        scene = sets.get(StateId(name)) if fact in (Fact.STATE, Fact.SET) else name if name in beats else None
        if scene is not None:
            yield f"{scene}: light_only, and something waits for {fact.value}:{name}"


def linked(made: Catalogue) -> Iterator[str]:
    """`link_words` are words of the row's own text, and go with the address they open (SC79)."""
    for row in made.screens:
        if row.kind == "ui-words" and {"link_words", "link"} & row.fields.keys():
            words, link = row.fields.get("link_words"), row.fields.get("link")
            if not (words and link and str(words) in str(row.fields["text"])):
                yield f"{row.id}: link_words and link go together, and link_words are words of its text"


def after_scenes(made: Catalogue) -> Iterator[str]:
    """Only a card's stage or outcome brings scenes to play after, and what is said on one side of them has all its versions there."""
    for where, lines in made.lines.items():
        after = [line for line in lines if line.after_scene]
        yield from (f"{line.id}: after_scene, and it has sets, which would hold before it is read" for line in after if line.sets)
        card = next((where.partition(mark)[0] for mark in "@=" if not isinstance(where, Slot) and mark in where), None)
        if card not in made.cards:
            yield from (f"{line.id}: after_scene, and it is no line of a card's stage or outcome" for line in after)
        elif mixed := {line.seq for line in after} & {line.seq for line in lines if not line.after_scene}:
            yield f"{where}: after_scene on some versions and not on others, at seq {', '.join(str(seq) for seq in sorted(mixed))}"


def known_of(made: Catalogue) -> Iterator[str]:
    """What is known of a person is on the page of somebody there is, in the game's own voice (SC52)."""
    for where, lines in made.lines.items():
        if not isinstance(where, Slot) and where.startswith(KNOWN_OF):
            if where.removeprefix(KNOWN_OF) not in {*made.people} - {PLAYER}:
                yield f"{where}: nobody with a page has this id"
            yield from (f"{line.id}: what is known of a person is said by telling, and this by {line.who}" for line in lines if line.who != "telling")
            yield from (f"{line.id}: what is known of a person sets nothing" for line in lines if line.sets)


def changes_what(made: Catalogue) -> Iterator[str]:
    """What an answer's `on` names is there (SC85)."""
    pages = {s.id for s in made.screens if s.kind == "pages"}
    for q in made.questions.values():
        match q.on:
            case StoreTarget(store): there = store in made.stores
            case CardTarget(card): there = card in made.cards
            case PlaceTarget(place): there = place in pages
            case PersonTarget(person): there = person in made.people
            case None: continue
        if not there:
            yield f"{q.stretch}/{q.id}: `on` names {q.on}, which isn't there"


def row_of(made: Catalogue) -> Iterator[str]:
    """A closed row's line asks a question there is, in the game's own voice (SC20)."""
    for where, lines in made.lines.items():
        if not isinstance(where, Slot) and where.startswith(ROW_OF):
            if where.removeprefix(ROW_OF) not in made.questions:
                yield f"{where}: no question has this id"
            yield from (f"{line.id}: a closed row's line is said by telling, and this by {line.who}" for line in lines if line.who != "telling")
            yield from (f"{line.id}: a closed row's line sets nothing" for line in lines if line.sets)


def ruled(made: Catalogue) -> Iterator[str]:
    """EN14."""
    for gap, name in RULED.items():
        state = made.states.get(StateId(name))
        if state is None or not state.measured:
            yield f"{gap}: the game keeps {name}, and no state is there for it"


def stood(made: Catalogue) -> Iterator[str]:
    """`seats` names a row of its picture, and every backdrop but the town has one (ruling 565). A beat's list of them is
    two rows, each with room for half of its `who` (ruling 614). `heard` and `leaves_out` are of the `who`."""
    pictures = {s.id: s.fields.get("seats") for s in made.screens if s.kind == "pictures"}
    things = {s.id for s in made.screens if s.kind == "scene"}
    posed = {str(s.fields["pose"]) for s in made.screens if s.kind == "poses"}
    rows = {(s.fields["picture"], s.id): int(str(s.fields["holds"])) for s in made.screens if s.kind == "spots"}
    for name, spot in pictures.items():
        if spot is not None and (name, spot) not in rows:
            yield f"{name}: seats {spot}, which is no row of it"
    for beat in made.beats.values():
        told_in = tuple(dict.fromkeys(case.value for case in beat.backdrop))
        for person in beat.heard:
            if person not in beat.who:
                yield f"{beat.id}: heard {person}, who is not in its who"
        for person, when in beat.leaves_out:
            if person not in beat.who or when == ALWAYS:
                yield f"{beat.id}: leaves out {person}, who is not in its who, or never there"
        for who, (spot, pose) in beat.stands.items():
            known = posed if who in beat.who else {"day", "night"} if who in things else None
            for picture in told_in:
                if known is None or (picture, spot) not in rows or pose not in (None, *known):
                    yield f"{beat.id}: stands {who}: not of its who or a scene record, or no such row of {picture}, pose or side"
        across = isinstance(beat.seats, tuple)
        named = beat.seats if isinstance(beat.seats, tuple) else (beat.seats,) if beat.seats is not None else ()
        if across and (len(named) != 2 or len(set(named)) != 2):
            yield f"{beat.id}: a list of seats is two rows"
        for picture, spot in product(told_in, named):
            if (picture, spot) not in rows:
                yield f"{beat.id}: seats {spot}, which is no row of {picture}"
            elif across and rows[picture, spot] < (len(beat.who) + 1) // 2:
                yield f"{beat.id}: seats {spot}, which has no room for half of its who"
        yield from (f"{beat.id}: its backdrop {picture} has no seats" for picture in told_in
                    if picture != "town" and picture in pictures and not (beat.seats or pictures[picture]))


def besides(made: Catalogue) -> Iterator[str]:
    """What a note stands beside is one thing, and it is there (SC53)."""
    skills = {s.id.removeprefix("skill:") for s in made.screens if s.kind == "ui-words" and s.id.startswith("skill:")}
    there: Mapping[str, Collection[str]] = {"card": made.cards, "store": made.stores, "skill": skills, "part": PARTS}
    for record in made.screens:
        if record.kind != "screen" or "beside" not in record.fields:
            continue
        given = parts(record.fields["beside"])
        name = f"{record.stretch}/{record.id.rpartition('/')[2]}"
        if len(given) != 1 or not set(given) <= set(BESIDE):
            yield f"{name}: beside is not exactly one of card, store, skill and part"
            continue
        (kind, named), = given.items()
        if named not in there[kind]:
            yield f"{name}: beside names {kind} {named}, which isn't there"


def told_apart(made: Catalogue) -> Iterator[str]:
    """`tells` names every value of its setting and every line of its record, once each (format.md)."""
    for record in made.screens:
        if record.kind != "screen" or "tells" not in record.fields:
            continue
        tells, lines = parts(record.fields["tells"]), listed(record.fields.get("lines", ()))
        states = {name.partition("=")[0] for name in tells}
        values = [f"{state}={value}" for state in states for value in (made.states[StateId(state)].values if StateId(state) in made.states else ())]
        if len(states) != 1 or sorted(tells) != sorted(values) or sorted(map(str, tells.values())) != sorted(map(str, lines)):
            yield f"{record.stretch}/{record.id.rpartition('/')[2]}: tells doesn't name every value of one setting and every line, once each"


def counted(made: Catalogue) -> Iterator[str]:
    """What a name counts its days from is there: the state, each value of it that has a card, the card and its stage (480)."""
    for name, since in made.counted_from.items():
        state = made.states.get(since.state)
        if state is None:
            yield f"{name}: counts from {since.state}, and no state is there for it"
        for value, ident in since.cards.items():
            card = made.cards.get(ident)
            if state is not None and value not in state.values:
                yield f"{name}: counts from {since.state}={value}, which it never is"
            if card is None:
                yield f"{name}: counts from {ident}, and no card is there for it"
            elif not 1 <= since.stage <= (card.stages or 1):
                yield f"{name}: counts from stage {since.stage} of {ident}, which has {card.stages or 1}"


def hurt(made: Catalogue) -> Iterator[str]:
    """A hurt is of a person, or of the choice that names one, and never of a flag (429)."""
    for rate in made.hurts:
        if any(isinstance(t, StateTarget) and made.states[t.state].kind is StateKind.FLAG for t in rate.reaches):
            yield f"{rate.id}: a hurt is of a person, not of a flag"


def queued(made: Catalogue) -> Iterator[str]:
    """The opening's hold the player's own cards (463), and a later answer's a party that it leaves nobody to pick for (SC81)."""
    for q in made.questions.values():
        for a in (*q.answers, *q.changes):
            for name in a.queues:
                card = made.cards.get(name)
                if q.stretch != OPENING:
                    if card is None or card.stretch == OPENING or card.stages is None or not _names_all(card):
                        yield f"{q.stretch}/{q.id}: {a.id} queues {name}, which is no card with stages whose whole party is settled without a pick or the player"
                    continue
                mine = card is not None and isinstance(card.doer, ByCrew) and card.doer.crew == PersonTarget(PLAYER)
                if card is None or card.stretch != OPENING or card.stages is None or not mine:
                    yield f"{q.stretch}/{q.id}: {a.id} queues {name}, which is no card with stages for the player's hands in the opening"


def _names_all(card: Card) -> bool:
    """Whoever the card leaves out, never more could go than it must have, and as many do by themselves."""
    doer = card.doer
    if not isinstance(doer, ByParty) or card.at_share or card.at_dawn or PLAYER in (*doer.come, *doer.if_empty) or any(m.who == PersonTarget(PLAYER) for m in doer.along):
        return False
    named = [m for m in doer.leaves_out if isinstance(m.who, PersonTarget)]
    full = False
    for held in _ways({a for when in (*(m.when for m in named), *(c.when for c in doer.slots)) for a in checks_names.atoms(when)}):
        out = {m.who.person for m in named if isinstance(m.who, PersonTarget) and _true(m.when, held)}
        could, goes = {*doer.come, *doer.if_empty} - out, {*doer.if_empty} - out
        if first(doer.slots, lambda when: _true(when, held)) != doer.least or len(could) > doer.least:
            return False
        full = full or len(goes) == doer.least
    return full


def whole(made: Catalogue) -> Iterator[str]:
    """EN36: what a card's stages take of a store comes to a whole amount, stage by stage, whatever else holds. Hours, places
    and carts (`comes_by: claim`) are no store, and a part of one is a part of a day."""
    claims = {s.id.removeprefix("item:") for s in made.screens if s.kind == "ui-words" and s.fields.get("comes_by") == "claim"}
    for card in made.cards.values():
        for item in sorted({i for c in card.inputs for i, n in c.value.items() if n.denominator != 1 and i not in claims}):
            totals = {sum(stage.get(item, 0) for stage in run) for run in _runs(card)}
            yield from (f"{card.stretch}/{card.id}: its stages take {t} {item} in all" for t in sorted(totals) if t % 1)


def _runs(card: Card) -> Iterator[list[Mapping[StoreId, Fraction]]]:
    """Each stage's inputs, for every way the other things they read can stand."""
    mine: Name = (Fact.STAGE, card.id)
    leaves = {a for c in card.inputs for a in checks_names.atoms(c.when) if (a.fact, a.name) != mine}
    for held in _ways(leaves):
        yield [_stage(card, n, held) for n in range(card.stages or 1)]


def _ways(atoms: Collection[Atom]) -> Iterator[Mapping[Atom, bool]]:
    """Every way these can stand."""
    listed = sorted(atoms, key=repr)
    return (dict(zip(listed, ways, strict=True)) for ways in product((True, False), repeat=len(listed)))


def _stage(card: Card, done: int, held: Mapping[Atom, bool]) -> Mapping[StoreId, Fraction]:
    return first(card.inputs, lambda when: _true(when, held, done)) or {}


def _true(when: Condition, held: Mapping[Atom, bool], done: int = 0) -> bool:
    """With so many stages done, which is all that isn't in `held`."""
    if isinstance(when, Atom):
        return held[when] if when in held else holds(when, lambda _: done)
    if isinstance(when, Not):
        return not _true(when.part, held, done)
    return (all if when.every else any)(_true(p, held, done) for p in when.parts)


def worded(made: Catalogue) -> Iterator[str]:
    """EN154."""
    words = {s.id for s in made.screens if s.kind == "ui-words"}
    for card in made.cards.values():
        for setting in card.settings:
            for value in dict.fromkeys(v for c in setting.values for v in c.value):
                if not _words(setting.state, value, words, made):
                    yield f"{card.stretch}/{card.id}: no words for {setting.state}={value}"


def holding_back(made: Catalogue) -> Iterator[str]:
    """A flag's `waits` are cards there are, and `waits_word` a word there is."""
    words = {s.id for s in made.screens if s.kind == "ui-words"}
    for state in made.states.values():
        yield from (f"{state.stretch}/{state.id}: waits on {card}, which is no card" for card in state.waits if card not in made.cards)
        if state.waits and f"state:{state.waits_word}" not in words:
            yield f"{state.stretch}/{state.id}: no words for why its jobs wait"


def _words(state: str, value: Value, words: set[str], made: Catalogue) -> bool:
    said = str(value).lower() if isinstance(value, bool) else str(value)
    rows = (f"value:{state}={said}", f"value:{state.rpartition('_')[0]}={said}", f"value:*={said}")
    return (any(row in words for row in rows) or said in made.people or f"skill:{said}" in words
            or isinstance(value, int) and not isinstance(value, bool))
