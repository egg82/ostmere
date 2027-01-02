"""EN73 over a save nobody chose: whatever is set, stored and built, a line that can be picked is said, with no brace left in it and a
mark only where its number is owed or the save has nothing to count."""
import random
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Join, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.records import Blank, StateKind
from ashfall_app.design.saying.sums import READ, NoNumber
from ashfall_app.design.sum_language import Count, Ref, Say, nodes
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, PersonId, StateId
from ashfall_app.economy.saying.named import PAGES
from ashfall_app.economy.settling.counts import LAMPS_BEFORE
from ashfall_app.economy.state import CardShare, CardState, Day, Hurt, Mix, Trip
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers, owed
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.desk import kept
from ashfall_app.story.lines import BY_CARD, UNKNOWN, fill, versions, worth
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Season

PARTS = 2
"""One save says some 1,250 lines, and half of them at a time stay well under the ceiling on a slow runner (tests/time_gate.py)."""

GROWN: dict[StateId, Value] = {StateId("order_grown"): True, StateId("list_grown"): False}
"""As the scenes set them that begin and end `thin_still`."""


def rolled(made: Catalogue, seed: int) -> Save:
    rng, save = random.Random(seed), new_save(made, seed, 20 * 3600)
    states: dict[StateId, Value] = {s.id: rng.choice(s.values) if s.values else rng.random() < 0.5 for s in made.states.values()
              if not s.measured and s.rule is None and s.id not in GROWN and (s.values or s.kind is StateKind.FLAG)}
    pages = [(q.id, a.id, name) for q in made.questions.values() for a in q.answers for name in a.sets if name in PAGES]
    paid = random.Random(seed).choice(pages)   # always one, so that what is said of it is said here
    states[StateId(paid[0])] = paid[1]
    states |= {StateId(name): any(states.get(StateId(q)) == a for q, a, flag in pages if flag == name) for name in PAGES}   # only an answer sets one
    stores = {s: Segment(0, units(rng.randrange(0, 50)), 0, None) for s in sorted(made.stores)}
    cards = {c.id: CardState(stage=rng.randrange(0, c.stages + 1)) for c in made.cards.values() if c.stages}
    cards |= {CardId(name): CardState(stage=made.cards[CardId(name)].stages or 1) for name in ("sick_stones", "sick_lamps", "sick_bed")}
    states[StateId("anchor_at")] = {"ember": "forge", "lamp": "gallery", "quick": "beds"}[str(states[StateId("o_hand")])]   # the sick's thing can join its list
    states[StateId("thin_still")] = True
    states |= GROWN
    cards[CardId("smoke_walked")] = CardState(stage=1)   # once begun, somebody's meals go short, so the stock has a number of days
    cards[CardId("crack_1")] = CardState(stage=1, last_trip=Trip((PersonId("sybil"),), (), 0, 1, {}))   # crack_3's lines name who went
    states[StateId("lamps_gone")] = 2   # the cold road's card is only ever asked with a lamp dark
    cards[CardId("city_walk")] = CardState(stage=1, last_trip=Trip((PersonId("lewis"), PersonId("hugh")), (), 0, 1, {}))   # road_lamp counts who went
    states[StateId("o_entry")] = states[StateId("entry_is")]   # a later answer keeps no day
    states[StateId("lawrence_hand")], states[StateId("beds_more")] = "two", False   # neither a lost hand nor an extra bed is counted
    states |= {StateId("ward_way"): "unpick", StateId("ward_is"): "shut", StateId("o_haul"): "melter", StateId("at_watch"): True}   # the stone is worked,
    cards[CardId("lift_long")] = CardState(stage=0)
    mix = Mix(MixId("m_player"), "", (CardShare(CardId("lift_short"), 5_000),))   # at a share that is set
    end = save.economy.time + 9 * 86_400
    hurts = tuple(Hurt(PersonId(who), EffectId(f"ii-2/r_cant_{who}"), save.economy.time, end, end) for who in ("martin", "edith"))
    economy = replace(save.economy, stores=stores, cards=cards, hurts=hurts, mixes=(mix,), days={**save.economy.days, PLAYER: Day(mix.id)}, tallies={**save.economy.tallies, LAMPS_BEFORE: 6})
    season = replace(save.story.season, phase=Season.COUNTING, ends_dawn=save.calendar.days + rng.randrange(2, 10))
    now = since(save.calendar)
    save = replace(save, story=replace(save.story, season=season, seen={**save.story.seen, **{BeatId(beat): now for beat in ("wolves_1", "fog_turn", "working_stands", "news", "spare", "walk_in", "B35", "turn_still", "turn_drift", "turn_clear", "watch_ask", "entry_quiet", "birth_night")}},
                                       since={**save.story.since, **{f"post_{site}": now for site in ("road", "elk", "patch")}}))
    return replace(save, story=replace(save.story, states={**save.story.states, **states}, opened=frozenset(s.id for s in made.stretches)), economy=economy)


def excused(made: Catalogue, blank: Blank, facts: KeptFacts) -> bool:
    """Its number is owed by a later item, or it asks what a save with no history has no answer to."""
    for node in (n for case in blank.sum if case.value in made.sums for n in nodes(made.sums[case.value].body)):
        match node:
            case Say() | Count() if facts.value((Fact.STATE, node.state)) is None:
                return True
            case Ref() if owed(node) is not None or node.text in BY_CARD:
                return True
            case Ref() if node.kind in READ and facts.value((READ[node.kind], node.parts[0])) is None:
                return True
            case _:
                pass
    return False


def faults(made: Catalogue, part: int) -> tuple[int, list[str]]:
    save = rolled(made, 0)
    work = Working(save.story, made, facts_of(save, made, Seam()), since(save.calendar), numbers(save, made, Seam()))
    work.numbers = kept(work.numbers, work.facts)
    mine = tuple(made.lines)[part::PARTS]
    spoken, found = 0, list[str]()
    for line in (each for where in mine for each in versions(made, where, work.facts) if each.blanks):
        spoken += 1
        said = fill(work, line)
        if "{" in said:
            found.append(f"{line.id}: a brace")
        if UNKNOWN not in said:
            continue
        for blank in line.blanks.values():
            try:
                worth(work, line, blank, {}, (), "")
            except NoNumber as no:
                if not excused(made, blank, work.facts):
                    found.append(f"{line.id}: {no}")
    return spoken, found


@pytest.mark.parametrize("part", range(PARTS))
def test_en73_every_line_a_random_save_can_pick_is_said(made: Catalogue, part: int) -> None:
    spoken, found = faults(made, part)
    assert spoken > 300 and found == []


def no_heir_cooks(made: Catalogue) -> Catalogue:
    """No pot that takes the first one's place can be cooked at, so that a town whose pot was given away has meals that go down."""
    never = Join(every=False, parts=())
    pots = {pot: replace(made.cards[pot], when=never) for pot in map(CardId, ("pot_smoke", "pot_stew", "pot_fat"))}
    return replace(made, cards={**made.cards, **pots})


@pytest.mark.parametrize("seed", (0, 1))
def test_a_store_that_holds_has_its_own_words_and_a_number_in_them(made: Catalogue, seed: int) -> None:
    """Rulings 456 and 467, on the real records: what is picked goes by whether the town's meals go down over a whole day."""
    said, hold = dict[str, str](), "valley_night.9.hold"
    made = no_heir_cooks(made)
    for pot in (False, True):
        save = rolled(made, seed)
        cards = {**save.economy.cards, CardId("cook_pot"): CardState(stage=int(pot))}
        save = replace(save, economy=replace(save.economy, cards=cards))
        work = Working(save.story, made, facts_of(save, made, Seam()), since(save.calendar), numbers(save, made, Seam()))
        line, = (x for x in versions(made, "valley_night", work.facts) if x.id.startswith("valley_night.9"))
        said[line.id] = fill(work, line)
        assert (line.id == hold) is bool(work.facts.value((Fact.STATE, "stores_hold")))
    assert hold in said and len(said) == 2 and UNKNOWN not in said[hold]
