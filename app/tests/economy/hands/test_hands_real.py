"""The hands on the real sheets: one check of each thing that tests/economy/test_hands.py says of a small town."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

import ashfall_app
from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact, Name, Value
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, CrewId, EffectId, PersonId
from ashfall_app.economy.hands.pace import of_theirs, skill_pace
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.placing.on_crew import Crews, in_town
from ashfall_app.economy.placing.turns import resting
from ashfall_app.economy.limits.rooms import room_now
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import Played, begun, there, went
from tests.economy.towns import HUNG, facts_of, holding

FACTS: dict[Name, Value] = {(Fact.OPENED, "i-1"): True, (Fact.STAGE, "clay_hearth"): 1, (Fact.STAGE, "cook_pot"): 1,
                            (Fact.STATE, "season"): "still", **HUNG}
ORE = CardId("dig_ore")


def town(made: Catalogue, *parts: str) -> Loop:
    mix = Mix(MixId("own"), "own", tuple(CardShare(CardId(card), 5000) for card in parts))
    economy = replace(holding(roots=50, meat=50, damp_wood=5), mixes=(mix,), days={PLAYER: Day(mix.id)})
    return Loop(economy, made, facts_of(made, FACTS))


def test_nothing_reads_the_readers_number_of_hands() -> None:
    """EN52. The census only lists the fields the sheets may have."""
    root = Path(ashfall_app.__file__).parent
    read = {path: path.read_text(encoding="utf-8") for part in ("design", "economy", "story", "game") for path in (root / part).rglob("*.py")}
    assert len(read) > 50 and [path.name for path, text in read.items() if "hands_per_visit" in text] == ["census.py"]


def test_everybody_in_town_gives_their_whole_day_and_the_player_what_they_set(made: Catalogue) -> None:
    at = town(made, "cut_wood", "cook_pot").now()
    others = [who for who in in_town(at.town) if who != PLAYER]
    assert others and all(sum(n / skill_pace(at.town, who, made.cards[c]) for c, n in at.table.each[who].items()) == 1 for who in others)
    assert at.table.each[PLAYER] == {"cut_wood": Fraction(1, 2), "cook_pot": Fraction(1, 2)}


def test_the_cards_that_run_at_a_share_are_the_players_alone(made: Catalogue) -> None:
    """EN97."""
    alone = [card for card in made.cards.values() if card.at_share]
    assert len(alone) == 8 and all(getattr(card.doer, "come", None) == (PLAYER,) and card.hours_out is None for card in alone)


@pytest.mark.parametrize("full", [False, True])
def test_only_a_card_that_takes_something_lets_go_of_its_hands_at_a_full_store(made: Catalogue, full: bool) -> None:
    """format.md, "Standing cards" (ruling 382), for every line of the mix, each alone in a town where nothing is used."""
    lines = {c.id: replace(c, when=ALWAYS, doer=ByCrew(None)) for c in made.cards.values() if c.standing and not c.standing.by_itself}
    kept = dict[CardId, Fraction]()
    for card in lines.values():
        assert card.standing
        alone = replace(made, cards={card.id: card}, people={}, effects={}, questions={}, crews=())
        stores = {s: 36 for s, _ in card.standing.takes} | ({s: 36 for s, _ in card.standing.makes} if full else {})
        kept[card.id] = begun(holding(**stores), alone, hands={card.id: 1}).now().table.hands.get(card.id, Fraction(0))
    assert len(lines) > 25 and kept == {c.id: 0 if full and c.standing and c.standing.takes else 1 for c in lines.values()}


def test_the_claim_on_the_beds_works_them_at_a_full_store_too(made: Catalogue) -> None:
    """EN110, r_working and warm_beds: a round is one hour of work, and one that is done counts a stage."""
    beds, dig = CardId("warm_beds"), CardId("dig_clay")
    claim = made.effects[EffectId("i-6/r_working")]
    small = replace(made, cards={c: replace(made.cards[c], when=ALWAYS) for c in (beds, dig)}, people={}, questions={}, crews=(),
                    effects={claim.id: replace(claim, when=ALWAYS)})
    for share in (0, 5000):
        mix = Mix(MixId("own"), "own", (CardShare(beds, share), CardShare(dig, 10_000 - share)))
        loop = Played(replace(holding(pale_ash=36), mixes=(mix,), days={PLAYER: Day(mix.id)}), small, FACTS)
        assert went(loop, 0).now().table.each[PLAYER].get(beds) == (Fraction(1, 2) if share else Fraction(4, 24))
        assert there(went(loop, 24).economy, "pale_ash") == 36 and loop.economy.cards[beds].stage == (12 if share else 4)


@pytest.mark.parametrize("claim,hand_hours", [("i-5/r_stones", 4), ("i-6/r_working", 4)])
def test_a_claim_in_hours_takes_that_many_of_the_day_before_the_mix(made: Catalogue, claim: str, hand_hours: int) -> None:
    """95a, format.md "Rates": a day is 24 hand-hours, and what a claim leaves is what the mix shares out."""
    held = made.effects[EffectId(claim)]
    small = replace(made, cards={c: replace(made.cards[CardId(c)], when=ALWAYS) for c in (CardId("cut_wood"), CardId("dig_clay"))},
                    people={}, questions={}, crews=(), effects={held.id: replace(held, when=ALWAYS)})
    mix = Mix(MixId("own"), "own", (CardShare(CardId("cut_wood"), 5000), CardShare(CardId("dig_clay"), 5000)))
    loop = Played(replace(holding(), mixes=(mix,), days={PLAYER: Day(mix.id)}), small, FACTS)
    mine = loop.now().table.each[PLAYER]
    assert mine == {"cut_wood": Fraction(1, 2), "dig_clay": Fraction(1, 2) - Fraction(hand_hours, 24)}


def test_a_face_holds_two(made: Catalogue) -> None:
    """Of the two there can be, one is open and then both."""
    workers = (Worker(((PersonId("ann"), Fraction(5)),), ({ORE: Fraction(1)},)),)
    loop = town(made)
    for faces in (("first_face",), ("first_face", "sump")):
        stages = {CardId(face): CardState(stage=made.cards[CardId(face)].stages or 0) for face in faces}
        loop.economy = replace(loop.economy, cards=stages)
        assert room_now(loop.now().town, workers) == {ORE: 2 * len(faces)}


def test_more_or_less_of_an_hours_work_is_by_the_rates_number(made: Catalogue) -> None:
    """The whole town, the eight that nobody names by their part of all the hands, and a crew's people for seven days after its turn."""
    def hours(*on: str) -> Fraction:
        always = {EffectId(i): replace(made.effects[EffectId(i)], when=ALWAYS) for i in on}
        return sum(town(replace(made, effects={**made.effects, **always}), "cut_wood").now().table.hands.values(), Fraction(0))

    usual, hands = hours(), len(in_town(town(made).now().town))
    assert hours("iii-9/r_feast_slow") == usual * Fraction(9, 10)
    assert hours("ii-4/r_loft_rest") == usual * (1 + Fraction(1, 20) * min(1, Fraction(8, hands)))
    assert hours("ii-4/r_loft_rest", "ii-7/r_loft_floor") == usual

    home = ("wood", "stone", "forge", "scribes", "racks")
    named = {m.who.person for r in made.crews if r.crew in home for m in r.members if isinstance(m.who, PersonTarget)}
    here = {who: (Case(ALWAYS, True),) for who in named}
    turned = town(replace(made, people={**made.people, **here})).now().town
    before = [str(s.id) for s in made.stretches]
    opened = {**FACTS, **{(Fact.OPENED, s): True for s in before[:before.index("v-2") + 1]}}
    turned = replace(turned, facts=facts_of(turned.plan.catalogue, opened))

    def theirs(economy: Economy, given: Mapping[Name, Value]) -> dict[PersonId, Fraction]:
        return dict(of_theirs(replace(turned, economy=economy, facts=facts_of(turned.plan.catalogue, {**opened, **given}))))

    def of(*crews: str) -> dict[PersonId, Fraction]:
        return {who: Fraction(1, 10) for crew, people in Crews(turned).on.items() if crew in crews for who in people}

    assert len(of(*home)) > 4 and set(of(*home)) != set(in_town(turned))
    for stage, days, crews in ((1, 0, ("wood",)), (5, 6, home), (5, 7, ())):
        economy = replace(turned.economy, cards={**turned.economy.cards, CardId("crews_off"): CardState(stage=stage)})
        assert theirs(economy, {(Fact.STAGE, "crews_off"): stage, (Fact.DAYS, "crews_off"): days}) == of(*crews)
    # Where each crew's end is kept, its seven days are its own.
    kept = {"turn:crews_off:wood": 0, "turn:crews_off:stone": 86_400}
    economy = replace(turned.economy, time=7 * 86_400, tallies=kept, cards={**turned.economy.cards, CardId("crews_off"): CardState(stage=2)})
    assert theirs(economy, {(Fact.STAGE, "crews_off"): 2, (Fact.DAYS, "crews_off"): 7}) == of("stone")
    # A person's own, and a crew's that the crew is named by.
    less = {who: -Fraction(1, 4) for who in Crews(turned).on[CrewId("scribes")]}
    for name, by in (("ii-5/r_lettice_weak", {PersonId("lettice"): -Fraction(1, 10)}), ("v-1/r_grace_readers", less)):
        held = replace(turned.plan.catalogue.effects[EffectId(name)], when=ALWAYS)
        small = replace(turned.plan.catalogue, effects={held.id: held})
        assert dict(of_theirs(replace(turned, plan=plan_of(small), economy=replace(turned.economy)))) == by
    # After a visit, all of them at once, for seven days, and somebody in two of the crews once.
    for days, crews in ((0, home), (6, home), (7, ())):
        assert theirs(turned.economy, {(Fact.SEEN, "idle_day"): True, (Fact.DAYS, "idle_day"): days}) == of(*crews)


def test_the_day_given_to_several_crews_at_once_is_the_day_its_card_is_done(made: Catalogue) -> None:
    """No crew of theirs works it (SC72), and a change of the sheets' words mustn't end that unseen."""
    at = {**FACTS, **{(Fact.OPENED, s): True for s in ("i-4", "ii-1", "iii-5", "v-2")}, (Fact.STATE, "notch_way"): "stop", (Fact.DONE, "notch_day"): True,
          **{(Fact.STATE, f"{who}_is"): "town" for who in ("edith", "john", "walter")}}
    now = town(made).now().town
    on = Crews(replace(now, facts=facts_of(made, at))).on
    theirs = {who for crew in ("racks", "wood", "stone") for who in on.get(CrewId(crew), ())}
    assert theirs
    for days, off in ((0, theirs), (1, set[PersonId]())):
        assert resting(replace(now, facts=facts_of(made, {**at, (Fact.DAYS, "notch_day"): days}))) == off
