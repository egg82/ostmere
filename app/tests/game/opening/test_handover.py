"""The save that each recorded play ends with, handed over, and every record of i-1's handover.jsonl checked by its name."""
import json
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction
from functools import cache
from typing import Any

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.carried import carries
from ashfall_app.design.compile.checks_names import names
from ashfall_app.design.compile.source import Source, read
from ashfall_app.design.conditions import ALWAYS, Not
from ashfall_app.design.effects import SkillTarget
from ashfall_app.design.effect_sheets import known
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import PLAYER, BeatId, CrewId, EffectId, PersonId, StateId, StretchId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.design.targets import Targets
from ashfall_app.economy.hands.mixes import shares_of
from ashfall_app.economy.hands.people import in_town
from ashfall_app.economy.skills.tops import NEW, reach, speed
from ashfall_app.economy.state import CardShare, CardState, Day, Learned, Mix, MixRule, Otherwise, StoreLevel
from ashfall_app.economy.stores import amount_in, cap, put
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId, SkillId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import advance, new_save
from ashfall_app.game.calendar import DAY
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.state import Answered, Reply, Since
from tests.design.design_sheets import SHEETS
from tests.design.opening.opening_sheets import with_the_opening
from tests.game.opening import plays

SRC = Source({"stretch": [], "states": []}, Targets((), known({})))
SKILLS = {SkillId(s) for s in ("crafting", "building", "combat", "arcana")}
NEVER = Not(ALWAYS)
LUCY = PersonId("lucy")
CREW = CrewId("n1")
"""Hers alone, until the opening ends."""
ASKED = OfferId("o_cart_opening")
FIRST = 40_000
"""The first dawn: before the end of one play and after that of the others."""
PLAYS = tuple(plays.heads())
MAINS: dict[str, str] = {"scavenge": "scavenge_opening"}
BUILT = ("build_shelter", "build_woodstack", "build_lean_to", "build_larder", "build_smoke_rack", "give_stool", "set_snare")


@cache
def made() -> Catalogue:
    """The opening as far as its sheets go, with the two flags of the fifth sha, and cook_pot without the later cards that
    take its share."""
    found = {path: text for path, text in with_the_opening().items() if "/" not in path or path.split("/")[0] in ("i-0", "i-1")}
    play = [json.loads(line) for line in found["i-1/play.jsonl"].splitlines()]
    pot = {"retired_by", "share_to"}
    found["i-1/play.jsonl"] = "\n".join(json.dumps({k: v for k, v in r.items() if r["id"] != "cook_pot" or k not in pot}) for r in play)
    got, _ = compile_found(found)
    flags = {StateId(s): StateDef(StateId(s), StateKind.FLAG, (), None, None) for s in ("old_bed", "old_screen")}
    top = got.effects[EffectId("i-0/scavenging_top_2")]
    tops = {EffectId(f"later/{s}"): replace(top, id=EffectId(f"later/{s}"), of=s, reaches=(SkillTarget(s),), when=NEVER) for s in SKILLS}
    return replace(got, effects={**got.effects, **tops}, states={**got.states, **flags})


def main_card(name: str) -> CardId:
    return CardId(MAINS.get(name, name))


def there(save: Save, store: str) -> Fraction:
    return Fraction(amount_in(save.economy, StoreId(store)), QUANTITY_SCALE)


def before(play: str, **more: Any) -> Save:
    """What the `end` row describes, in the new save's terms, a moment before the opening ends."""
    end, at = plays.end(play), plays.end(play)["at"]
    save = advance(new_save(made(), 1, FIRST), made(), at).save
    stores = {StoreId(s): put(int(Fraction(n) * QUANTITY_SCALE), at) for s, (n, _) in end["stores"].items()}
    cards = {main_card(c): CardState(stage=n) for c, (n, most) in end["done"].items() if most is not None}
    held: dict[str, int] = end["levels"]
    skills = dict[SkillId, Learned]()
    for s, level in held.items():
        lifts = tuple(e for e in made().effects if e.startswith(f"i-0/{s}_top_"))[: level - 1]
        skills[SkillId(s)] = Learned(put(10 ** 9, at), lifts, old=level - len(lifts))
    mixes = {MixId(m): Mix(MixId(m), m, tuple(CardShare(main_card(c), n) for c, n in parts.items())) for m, parts in end["mixes"].items()}
    days: dict[Any, Day] = {PLAYER: Day(MixId(end["active"])), CREW: Day(None)}
    for order in end["orders"]:
        then: Any = order["then"]
        name: str = then if isinstance(then, str) else then["mix"]
        mixes.setdefault(MixId(name), Mix(MixId(name), "", (CardShare(main_card(name), 10_000),)))
        when = Otherwise() if order["when"] == "AfterTime" else StoreLevel(
            StoreId(order["subject"]["store"]), False, order["value"] * QUANTITY_SCALE, order["release"] * QUANTITY_SCALE)
        who = CREW if name.startswith("n1_") else PLAYER
        days[who] = replace(days[who], rules=(*days[who].rules, MixRule(when, MixId(name))))
    reply = next(h.partition("o_cart_")[2] for h in end["has"] if h.startswith("answer:o_cart_"))
    answered = {ASKED: Answered(AnswerId(reply), Reply.YES, Since(save.calendar.days, 1))}
    economy = replace(save.economy, stores=stores, cards=cards, skills=skills, mixes=tuple(mixes.values()), days=days)
    seen = {**save.story.seen, BeatId("t_hungry"): Since(0, 1)}
    story = replace(save.story, seen=seen, answered=answered, states={**save.story.states, StateId("hungry"): True, **more})
    return replace(save, economy=economy, story=story)


def over(save: Save) -> Save:
    story = replace(save.story, states={**save.story.states, StateId("cart_news"): True})
    return settled(replace(save, story=story), made(), Seam())


@cache
def pair(play: str) -> tuple[Save, Save]:
    was = before(play)
    return was, over(was)


def cap_of(save: Save, store: str) -> Fraction:
    town = Seam().town(save.economy, made(), facts_of(save, made(), Seam()))
    return Fraction(cap(town, StoreId(store)), QUANTITY_SCALE)


def shares(save: Save, mix: str) -> dict[str, int]:
    return {p.card: p.share_bp for m in save.economy.mixes if m.id == mix for p in m.parts if isinstance(p, CardShare)}


def stage(name: str) -> Callable[[str], None]:
    def check(play: str) -> None:
        done = plays.end(play)["done"].get(name, [0])[0]
        assert pair(play)[1].economy.cards.get(CardId(name), CardState()).stage == done
    return check


def moved(*names: tuple[str, str]) -> Callable[[str], None]:
    def check(play: str) -> None:
        was, now = pair(play)
        for old, new in names:
            back = there(now, new) - there(was, old)
            wants = REFUND[play].get(new, 0)
            assert back == min(wants, max(0, 36 - there(was, old))), new
            assert cap_of(now, new) >= 36, new
    return check


def refund(play: str) -> dict[str, int]:
    done = plays.end(play)["done"]
    costs = {c: first(made().cards[CardId(c)].inputs, lambda _: True) or {} for c in ("raised_bed", "screen_fire")}
    return {s: sum(int(costs[c].get(StoreId(s), 0)) * done.get(c, [0])[0] for c in costs) for s in ("damp_wood", "stones")}


REFUND = {play: refund(play) for play in PLAYS}


def absent(*names: str) -> Callable[[str], None]:
    """Nothing of it is left: no store, card, share or state, and no card or rate of it that still acts."""
    def check(play: str) -> None:
        was, now = pair(play)
        facts = facts_of(now, made(), Seam())
        assert any(CardId(n) in made().cards or StoreId(n) in was.economy.stores or StateId(n) in was.story.states for n in names)
        for name in names:
            assert StoreId(name) not in now.economy.stores and CardId(name) not in now.economy.cards and StateId(name) not in now.story.states
            assert all(name not in shares(now, m.id) for m in now.economy.mixes)
            assert CardId(name) not in made().cards or not facts.holds(made().cards[CardId(name)].when)
    return check


def never_touched(*names: str) -> Callable[[str], None]:
    def check(play: str) -> None:
        now = pair(play)[1]
        assert all(there(now, n) == 0 for n in names)
        assert all(reach(now.economy.skills.get(SkillId(n), NEW), made().effects).level == 1 for n in names if SkillId(n) in SKILLS)
        assert all(there(now, n) == 0 for n in names)
    return check


def is_same_share(old: tuple[str, ...], new: str) -> Callable[[str], None]:
    def check(play: str) -> None:
        was, now = pair(play)
        assert was.economy.mixes
        for mix in was.economy.mixes:
            had = shares(was, mix.id)
            assert shares(now, mix.id).get(new, 0) == sum(had.get(c, 0) for c in old), mix.id
    return check


def acts(name: str) -> Callable[[str], None]:
    def check(play: str) -> None:
        was, now = pair(play)
        effect = made().effects[EffectId(name)]
        hearth = replace(now, economy=replace(now.economy, cards={**now.economy.cards, CardId("cook_pot"): CardState(stage=1)}))
        old = name.startswith("i-0/")
        assert facts_of(now, made(), Seam()).holds(effect.when) == (not old or name == "i-0/need_eating")
        assert not old or not facts_of(hearth, made(), Seam()).holds(effect.when)
        assert was.economy.time == now.economy.time
    return check


def fire(play: str) -> None:
    """The one rate until the hand-over, the other from it."""
    was, now = (facts_of(save, made(), Seam()) for save in pair(play))
    old, new = (made().effects[EffectId(name)].when for name in ("i-0/need_fire", "i-1/r_camp_fire"))
    assert (was.holds(old), was.holds(new), now.holds(old), now.holds(new)) == (True, False, False, True)


def news(play: str) -> None:
    was, now = pair(play)
    assert now.story.states[StateId("cart_news")] is True
    assert StretchId("i-1") in now.story.opened - was.story.opened


def walked(play: str) -> None:
    now = pair(play)[1]
    assert set(now.story.answered) == {ASKED} and now.story.answered[ASKED].answer == plays.end(play)["has"][
        next(n for n, h in enumerate(plays.end(play)["has"]) if h.startswith("answer:"))].partition("o_cart_")[2]


def season(play: str) -> None:
    assert facts_of(pair(play)[1], made(), Seam()).holds(SRC.when("season=still"))


def here(who: PersonId) -> Callable[[str], None]:
    def check(play: str) -> None:
        now = pair(play)[1]
        assert now.economy.days[who].active == pair(play)[0].economy.days[CREW if who == LUCY else who].active
        assert who == PLAYER or who in in_town(Seam().town(now.economy, made(), facts_of(now, made(), Seam())))
    return check


def always_on(play: str) -> None:
    now = facts_of(pair(play)[1], made(), Seam())
    assert now.holds(made().cards[CardId("drying_wall")].when)


def drawn(play: str) -> None:
    facts = facts_of(pair(play)[1], made(), Seam())
    assert [facts.holds(s.when) for s in made().screens if s.id == "warm_stone" and s.kind == "scene"] == [True]


def levels(play: str) -> None:
    now, held = pair(play)[1].economy, plays.end(play)["levels"]
    assert {s: (reach(k, made().effects).level, reach(k, made().effects).top) for s, k in now.skills.items() if s in held} == {s: (n, n) for s, n in held.items()}


def as_the_sheets_say(play: str) -> None:
    now = pair(play)[1].economy
    assert now.skills and {speed(had, made().effects) for had in now.skills.values()} == {1}


def rules(play: str) -> None:
    """A rule goes on for a card that does, and Lucy's are on her row."""
    was, now = pair(play)
    ends = {"lay_to_dry", "Rest", "n1_walk_ridge"}
    assert set(now.economy.days) == {PLAYER, LUCY}
    for who, under in ((PLAYER, PLAYER), (LUCY, CREW)):
        had = [r.mix for r in was.economy.days[under].rules]
        assert [r.mix for r in now.economy.days[who].rules] == [m for m in had if m not in ends]
        assert now.economy.days[who].active == was.economy.days[under].active


def hers(play: str) -> None:
    was, now = pair(play)
    names = {"n1_cut": "cut_wood", "n1_forage": "dig_roots", "n1_scavenge": "scavenge"}
    had = [names[r.mix] for r in was.economy.days[CREW].rules if r.mix in names]
    assert len(had) == 2 and [shares(now, r.mix) for r in now.economy.days[LUCY].rules] == [{card: 10_000} for card in had]


CHECKS: dict[str, Callable[[str], None]] = {
    "cart_news": news, "who walked to the ridge": walked, "season": season, "heap": lambda play: _is(there(pair(play)[1], "heap"), 264),
    "lucy": here(LUCY), "player": here(PLAYER),
    "her shelter": stage("build_shelter"), "woodstack": stage("build_woodstack"), "lean-to": stage("build_lean_to"),
    "larder": stage("build_larder"), "smoking rack": stage("build_smoke_rack"), "drying wall": always_on,
    "the player's stool": stage("give_stool"), "warm stone": drawn, "snares": stage("set_snare"),
    "damp_wood, dry_wood, stones, roots": moved(*((s, s) for s in ("damp_wood", "dry_wood", "stones", "roots"))),
    "smoked_strips": moved(("smoked", "smoked_strips")), "meat": moved(("catch", "meat")),
    "clay, pelts, poles, stakes, pale_ash, fat": never_touched("clay", "pelts", "poles", "stakes", "pale_ash", "fat"),
    "scavenging, woodcutting, foraging, cooking": levels,
    "crafting, building, combat, arcana": never_touched("crafting", "building", "combat", "arcana"),
    "gathering speed": as_the_sheets_say, "what the fire burns": fire,
    "what people eat": acts("i-0/need_eating"), "mix and standing orders": rules,
    "cold, hungry and tired": absent("hungry", "warmth", "fullness", "energy"), "night clocks": absent("evening", "night", "evening_2", "night_2"),
    "woodcutting, gather_wood": is_same_share(("gather_wood", "woodcutting", "n1_cut", "n1_gather"), "cut_wood"),
    "scavenge": is_same_share(("scavenge_opening", "n1_scavenge"), "scavenge"), "forage": is_same_share(("forage", "n1_forage"), "dig_roots"),
    "lay_to_dry": absent("lay_to_dry"), "the standing snares, set_snare": is_same_share((), "walk_snares"),
    "cook_roots, n1_eating": is_same_share(("cook_roots",), "cook_roots"),
    "smoke_catch, smoke_roots": absent("smoke_catch", "smoke_roots", "smoked"), "Lucy's n1_ cards": hers,
    "rest, weave_wattle, every one-off": absent("rest", "weave_wattle", "stand_up", "ring_it", "wattle", "nails", "flint", "wire", "camp"),
}


def _is(got: object, wants: object) -> None:
    assert got == wants


def test_every_record_has_its_check() -> None:
    names = [json.loads(line)["name"] for line in (SHEETS / "i-1" / "handover.jsonl").read_text().splitlines()]
    assert len(names) == 36 and names == list(CHECKS)


@pytest.mark.parametrize("play", PLAYS)
@pytest.mark.parametrize("name", CHECKS)
def test_record(play: str, name: str) -> None:
    CHECKS[name](play)


@pytest.mark.parametrize("play", PLAYS)
def test_what_the_two_builds_took_is_told_and_nothing_else_is_kept(play: str) -> None:
    was, now = pair(play)
    begun = {f for f, c in (("old_bed", "raised_bed"), ("old_screen", "screen_fire")) if c in plays.end(play)["done"]}
    assert set(now.story.states) - {"cart_news"} == begun
    assert set(now.economy.stores) == {"heap", "damp_wood", "dry_wood", "stones", "roots", "smoked_strips", "meat"}
    assert set(now.economy.cards) <= {CardId(c) for c in BUILT}
    assert decode(encode(now)) == now
    assert settled(now, made(), Seam()) == now
    assert was.economy.time == now.economy.time


def test_days_count_from_the_hand_over() -> None:
    """Play 5 ends after a real dawn, and that one counts for nothing."""
    was, now = pair("woodstack_first")
    assert (was.calendar.dawns, was.calendar.days) == (1, 1)
    assert (now.calendar.dawns, now.calendar.days) == (1, 0)
    assert now.story.since["start"] == now.story.answered[ASKED].at == Since(0, 1), "nobody has looked in since that dawn"
    later = advance(now, made(), FIRST + DAY).save
    assert later.calendar.days == 1


def test_the_day_of_a_crew_of_one_goes_to_its_person_before_their_own() -> None:
    was = before("base")
    hers, own = was.economy.days[CREW], Day(MixId("Main"))
    for days in ({LUCY: own, CREW: hers}, {CREW: hers, LUCY: own}):
        economy = replace(was.economy, days={PLAYER: was.economy.days[PLAYER], **days}, placed={LUCY: CREW})
        now = over(replace(was, economy=economy)).economy
        assert set(now.days) == {PLAYER, LUCY} and not now.placed
        assert now.days[LUCY] == pair("base")[1].economy.days[LUCY] and now.days[LUCY].rules and now.days[LUCY].active is None


def test_a_pile_goes_back_as_far_as_there_is_room() -> None:
    was = before("base")
    cards = {**was.economy.cards, CardId("screen_fire"): CardState(pile={StoreId("stones"): 90 * QUANTITY_SCALE})}
    now = over(replace(was, economy=replace(was.economy, cards=cards)))
    assert there(now, "stones") == cap_of(now, "stones") == 36


def test_a_save_that_begins_at_the_next_stretch() -> None:
    now = over(new_save(made(), 1, FIRST))
    assert there(now, "heap") == 264 and not now.economy.cards and {had.old for had in now.economy.skills.values()} == {1}
    assert set(now.story.states) == {"cart_news"}
    assert StretchId("i-1") in now.story.opened


def test_two_cards_that_become_one_bring_both_shares_and_cook_roots_keeps_its_own() -> None:
    was = before("base")
    parts = tuple(CardShare(CardId(c), n) for c, n in (("gather_wood", 2_000), ("cook_roots", 1_000), ("woodcutting", 3_000)))
    now = over(replace(was, economy=replace(was.economy, mixes=(*was.economy.mixes, Mix(MixId("two"), "two", parts)))))
    assert shares(now, "two") == {"cut_wood": 5_000, "cook_roots": 1_000}


def test_the_pot_takes_the_share_of_cook_roots_once_it_stands() -> None:
    """The two go on until then, and what they wait for is a later stretch's (cook_roots, n1_eating)."""
    was = before("base")
    now = over(replace(was, economy=replace(was.economy, mixes=(Mix(MixId("both"), "both", (
        CardShare(CardId("cook_roots"), 2_500), CardShare(CardId("woodcutting"), 7_500))),))))
    mix = MixId("both")
    for stage, card in ((0, "cook_roots"), (1, "cook_pot")):
        economy = replace(now.economy, cards={**now.economy.cards, CardId("cook_pot"): CardState(stage=stage)})
        town = Seam().town(economy, made(), facts_of(replace(now, economy=economy), made(), Seam()))
        assert shares_of(town, mix)[CardId(card)] == Fraction(1, 4) and len(shares_of(town, mix)) == 2


def test_only_a_carried_until_may_read_a_later_stretch_and_it_must_be_there() -> None:
    assert [p for p in names(made()) if "cook_pot" in p] == []
    (row,) = (r for r in made().carried if r.id == "need_eating")
    other = replace(made(), carried=tuple(r for r in made().carried if r is not row))
    assert [p for p in names(other) if "cook_pot" in p] == ["i-0/need_eating: reads stage:cook_pot, which a later stretch has"]
    lost = replace(made(), carried=(*made().carried, replace(row, id="cook_roots", until=SRC.when("stage:nothing>=1"))))
    assert "i-0/carried/cook_roots: reads stage:nothing, which isn't there" in list(names(lost))


def test_the_compiler_refuses_a_row_that_names_nothing() -> None:
    found = {"i-0/stretch.json": '{"id": "i-0", "opens": "always", "ends": "always"}', "i-0/carried.jsonl": '{"keeps": "card", "id": "nobody"}\n'}
    src = Source(read(found) | {"states": []}, Targets((), known({})))
    assert carries(src, {"state": (), "store": (), "card": (), "rate": ()}) == ()
    assert src.problems == ["i-0/nobody: carries what isn't there: 'nobody'"]
