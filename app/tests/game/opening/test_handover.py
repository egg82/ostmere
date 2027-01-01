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
from ashfall_app.design.conditions import ALWAYS, Fact, Not
from ashfall_app.design.effects import SkillTarget
from ashfall_app.design.effect_sheets import known
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import PLAYER, BeatId, CrewId, EffectId, PersonId, StateId, StretchId
from ashfall_app.design.targets import Targets
from ashfall_app.economy.hands.mixes import shares_of
from ashfall_app.economy.hands.people import Folk
from ashfall_app.economy.placing.on_crew import in_town
from ashfall_app.economy.skills.tops import NEW, reach, speed
from ashfall_app.economy.state import AmountMark, CardShare, CardState, Day, Learned, Mix, MixRule, NeedIs, OnStore, Otherwise, QueuedTap, SeasonIs, ShareMark, TapRule
from ashfall_app.economy.stores import amount_in, cap, put
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId, SkillId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import advance, look, new_save, view, visit
from ashfall_app.game.calendar import DAY
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.views.book import BookPart
from ashfall_app.story.state import Answered, Reply, Since
from tests.design.design_sheets import SHEETS
from tests.design.opening.opening_sheets import NEW_NAMES, first_two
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
BUILT = ("build_shelter", "build_woodstack", "build_lean_to", "build_larder", "build_smoke_rack", "build_fireback", "make_stool", "give_stool", "set_snare")


@cache
def made() -> Catalogue:
    """The opening as far as its sheets go, and cook_pot without the later cards that
    take its share."""
    found = first_two()
    play = [json.loads(line) for line in found["i-1/play.jsonl"].splitlines()]
    pot = {"retired_by", "share_to"}
    found["i-1/play.jsonl"] = "\n".join(json.dumps({k: v for k, v in r.items() if r["id"] != "cook_pot" or k not in pot}) for r in play)
    got, _ = compile_found(found)
    top = got.effects[EffectId("i-0/scavenging_top_2")]
    tops = {EffectId(f"later/{s}"): replace(top, id=EffectId(f"later/{s}"), of=s, reaches=(SkillTarget(s),), when=NEVER) for s in SKILLS}
    return replace(got, effects={**got.effects, **tops})


def main_card(name: str) -> CardId:
    return CardId(NEW_NAMES.get(name, name))


def at_most(store: str, level: int, until: int) -> OnStore:
    return OnStore(StoreId(store), False, AmountMark(level * QUANTITY_SCALE), AmountMark(until * QUANTITY_SCALE))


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
        when = Otherwise() if order["when"] == "AfterTime" else at_most(order["subject"]["store"], order["value"], order["release"])
        who = CREW if name.startswith("n1_") else PLAYER
        if isinstance(then, str) and isinstance(when, OnStore):
            rule = TapRule(when, main_card(name))
        else:
            mixes.setdefault(MixId(name), Mix(MixId(name), "", (CardShare(main_card(name), 10_000),)))
            rule = MixRule(when, MixId(name))
        days[who] = replace(days[who], rules=(*days[who].rules, rule))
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


def moved(*names: tuple[str, str], room: int = 72) -> Callable[[str], None]:
    def check(play: str) -> None:
        was, now = pair(play)
        for old, new in names:
            back = there(now, new) - there(was, old)
            wants = REFUND[play].get(new, 0)
            assert back == wants, new
            assert cap_of(now, new) >= room, new
    return check


def refund(play: str) -> dict[str, int]:
    done = plays.end(play)["done"]
    costs = {c: first(made().cards[CardId(c)].inputs, lambda _: True) or {} for c in ("raised_bed", "screen_fire")}
    return {s: sum(int(costs[c].get(StoreId(s), 0)) * done.get(c, [0])[0] for c in costs if not stands(play, c)) for s in ("damp_wood", "stones")}


def stands(play: str, card: str) -> bool:
    """A finished bed stays up, and gives nothing back."""
    count, most = plays.end(play)["done"].get(card, (0, None))
    return card == "raised_bed" and count == most


REFUND = {play: refund(play) for play in PLAYS}


def absent(*names: str) -> Callable[[str], None]:
    """Nothing of it is left but its row in a mix that had it (SC43): no store, card or state, no hands on it, and no card or rate of it that still acts."""
    def check(play: str) -> None:
        was, now = pair(play)
        facts = facts_of(now, made(), Seam())
        assert any(CardId(n) in made().cards or StoreId(n) in was.economy.stores or StateId(n) in was.story.states for n in names)
        for name in names:
            assert StoreId(name) not in now.economy.stores and CardId(name) not in now.economy.cards and StateId(name) not in now.story.states
            assert all(name not in plan for plan in Folk(Seam().town(now.economy, made(), facts)).day_of(PLAYER))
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
    answer = now.story.answered[ASKED].answer
    assert answer and now.story.states[StateId("ridge_by")] == {"go": "you", "she_goes": "lucy"}[answer]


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


GOES_ON = {"lay_to_dry": "drying_wall", "forage": "dig_roots", "n1_cut": "cut_wood", "n1_forage": "dig_roots", "n1_scavenge": "scavenge"}
"""The cards that the plays' standing orders name and that go on."""


def orders(play: str, hers: bool) -> list[dict[str, Any]]:
    """Those of the play that go on, in order."""
    return [o for o in plays.end(play)["orders"] if isinstance(o["then"], str) and o["then"] in GOES_ON and o["then"].startswith("n1_") is hers]


def runs_all(save: Save, who: PersonId) -> list[str]:
    """The job of each rule: the one it names, or the one card of its mix."""
    out = list[str]()
    for rule in save.economy.days[who].rules:
        if isinstance(rule, TapRule):
            out.append(str(rule.card))
            continue
        assert isinstance(rule, MixRule)
        ((card, share),) = shares(save, rule.mix).items()
        assert share == 10_000
        out.append(card)
    return out


def rules(play: str) -> None:
    """The mix that was chosen stays chosen, and a crew of one's is its person's."""
    was, now = pair(play)
    assert set(now.economy.days) == {PLAYER, LUCY}
    for who, under in ((PLAYER, PLAYER), (LUCY, CREW)):
        assert now.economy.days[who].active == was.economy.days[under].active


def hers(play: str) -> None:
    wants = [GOES_ON[o["then"]] for o in orders(play, True)]
    assert len(wants) == 2 and runs_all(pair(play)[1], LUCY) == wants


def on_a_card(play: str) -> None:
    """Record 39 with rulings 452 and 1155."""
    was, now = pair(play)
    assert any(isinstance(r, TapRule) for r in was.economy.days[PLAYER].rules) and any(isinstance(r, TapRule) for r in was.economy.days[CREW].rules)
    for who, of_hers in ((PLAYER, False), (LUCY, True)):
        wants = [Otherwise() if o["when"] == "AfterTime" else at_most(o["subject"]["store"], o["value"], o["release"]) for o in orders(play, of_hers)]
        assert wants and [r.when for r in now.economy.days[who].rules] == wants
        assert runs_all(now, who) == [GOES_ON[o["then"]] for o in orders(play, of_hers)]
        assert [isinstance(r, MixRule) for r in now.economy.days[who].rules] == [isinstance(when, Otherwise) for when in wants]


def flag(save: Save, name: str) -> object:
    return facts_of(save, made(), Seam()).value((Fact.STATE, name))


def taken_apart(play: str) -> None:
    was, now = pair(play)
    assert (flag(was, "old_screen"), flag(now, "old_screen")) == (False, "screen_fire" in plays.end(play)["done"])
    assert CardId("screen_fire") not in now.economy.cards
    moved(("damp_wood", "damp_wood"), ("stones", "stones"))(play)


def left_standing(play: str) -> None:
    done = plays.end(play)["done"].get("raised_bed", [0])[0]
    assert pair(play)[1].economy.cards.get(CardId("raised_bed"), CardState()).stage == (done if stands(play, "raised_bed") else 0)
    moved(("damp_wood", "damp_wood"), ("stones", "stones"))(play)


def ended(play: str) -> None:
    held = plays.end(play)["stores"]
    assert {"wattle", "nails", "camp"} <= {s for s, (n, _) in held.items() if Fraction(n)}
    never_touched("wattle", "nails", "flint", "wire", "tinder_fungus", "camp")(play)
    absent("wattle", "nails", "flint", "wire", "tinder_fungus", "camp")(play)


def looked_in(save: Save, dawns: int = 0) -> Save:
    """A visit a minute later, or after so many dawns, with all of it read."""
    now = save.calendar.last_seen + 60 if not dawns else FIRST + (save.calendar.dawns + dawns - 1) * DAY + 60
    moved = advance(save, made(), now).save
    got = visit(moved, made(), now, True).save
    return replace(got, story=replace(got.story, unshown=()))


def pages(save: Save) -> list[tuple[str, str, bool]]:
    return [(p.page, p.title, p.new) for part in view(save, made()).book if part.part is BookPart.JOURNAL for p in part.pages]


def day_number(play: str) -> None:
    """Record 40. A dawn in the opening counts for nothing, and a page keeps its title, its id and its mark over the move."""
    was = before(play)
    read = {b.id: Since(0, 1) for b in made().beats.values() if b.stretch == "i-0" and b.id != "t_h1"}
    was = looked_in(replace(was, story=replace(was.story, seen={**was.story.seen, **read})))
    assert was.story.journal and [title for _, title, _ in pages(was)] == ["Day 1"]
    was = look(was, made(), was.economy.time, Look(read=frozenset(p for p, _, _ in pages(was))), frozenset())
    now = over(was)
    assert pages(now) == pages(was) and not pages(now)[0][2]
    now = looked_in(now)
    assert [(title, new) for _, title, new in pages(now)] == [("Day 1", False)]   # Day 2 wrote only notes, which have a page of their own
    now = looked_in(replace(now, story=replace(now.story, seen={**now.story.seen, BeatId("K1"): Since(0, 1)})), 1)
    assert [(title, new) for _, title, new in pages(now)] == [("Day 1", False), ("Day 3", True)] and len({p for p, _, _ in pages(now)}) == 2


CHECKS: dict[str, Callable[[str], None]] = {
    "cart_news": news, "who walked to the ridge": walked, "season": season, "heap": lambda play: _is(there(pair(play)[1], "heap"), 264),
    "lucy": here(LUCY), "player": here(PLAYER),
    "her shelter": stage("build_shelter"), "woodstack": stage("build_woodstack"), "lean-to": stage("build_lean_to"),
    "larder": stage("build_larder"), "smoking rack": stage("build_smoke_rack"), "drying wall": always_on,
    "the player's stool": stage("give_stool"), "warm stone": drawn, "snares": stage("set_snare"),
    "damp_wood, dry_wood, stones, roots": moved(*((s, s) for s in ("damp_wood", "dry_wood", "stones", "roots"))),
    "smoked_strips": moved(("smoked", "smoked_strips"), room=36), "meat": moved(("catch", "meat"), room=36),
    "clay, pelts, poles, pale_ash, fat": never_touched("clay", "pelts", "poles", "pale_ash", "fat"),
    "scavenging, woodcutting, foraging, cooking": levels,
    "crafting, building, combat, arcana": never_touched("crafting", "building", "combat", "arcana"),
    "gathering speed": as_the_sheets_say, "what the fire burns": fire,
    "what people eat": acts("i-0/need_eating"), "mix and standing orders": rules,
    "cold, hungry and tired": absent("hungry", "warmth", "fullness", "energy"), "night clocks": absent("evening", "night", "evening_2", "night_2"),
    "woodcutting, gather_wood": is_same_share(("gather_wood", "woodcutting", "n1_cut", "n1_gather"), "cut_wood"),
    "scavenge": is_same_share(("scavenge_opening", "n1_scavenge"), "scavenge"), "forage": is_same_share(("forage", "n1_forage"), "dig_roots"),
    "lay_to_dry": absent("lay_to_dry"), "the standing snares, set_snare": is_same_share((), "walk_snares"),
    "cook_roots": is_same_share(("cook_roots",), "cook_roots"),
    "smoke_catch, smoke_roots": absent("smoke_catch", "smoke_roots", "smoked"), "Lucy's n1_ cards": hers,
    "weave_wattle, every one-off": absent("weave_wattle", "stand_up", "ring_it", "wattle", "nails", "flint", "wire", "camp"), "rest": is_same_share(("rest",), "rest_town"),
    "raised_bed": left_standing, "screen_fire": taken_apart, "wattle, nails, flint, wire, tinder_fungus, the camp's level": ended,
    "a rule on a card": on_a_card, "the day's number": day_number,
}


def _is(got: object, wants: object) -> None:
    assert got == wants


def test_every_record_has_its_check() -> None:
    names = [json.loads(line)["name"] for line in (SHEETS / "i-1" / "handover.jsonl").read_text().splitlines()]
    assert len(names) == 42 and names == list(CHECKS)


@pytest.mark.parametrize("play", PLAYS)
@pytest.mark.parametrize("name", CHECKS)
def test_record(play: str, name: str) -> None:
    CHECKS[name](play)


@pytest.mark.parametrize("play", PLAYS)
def test_what_the_two_builds_took_is_told_and_nothing_else_is_kept(play: str) -> None:
    was, now = pair(play)
    assert set(now.story.states) == {"cart_news", "ridge_by"}
    assert set(now.economy.stores) == {"heap", "damp_wood", "dry_wood", "stones", "roots", "smoked_strips", "meat"}
    assert set(now.economy.cards) <= {CardId(c) for c in (*BUILT, "make_room", "raised_bed")}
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


@pytest.mark.parametrize("play", PLAYS)
def test_there_is_room_for_72_from_the_hand_over_on(play: str) -> None:
    """863: the opening's caps stay to the piece."""
    was, now = pair(play)
    for store in ("damp_wood", "dry_wood", "stones", "roots"):
        assert cap_of(was, store) < 72 == cap_of(now, store), store


def test_what_is_handed_back_goes_in_whole_past_the_room() -> None:
    was = before("base")
    stores = {**was.economy.stores, StoreId("stones"): put(36 * QUANTITY_SCALE, was.economy.time)}
    screen = was.economy.cards.get(CardId("screen_fire"), CardState())
    cards = {**was.economy.cards, CardId("screen_fire"): replace(screen, pile={StoreId("stones"): 90 * QUANTITY_SCALE})}
    now = over(replace(was, economy=replace(was.economy, stores=stores, cards=cards)))
    assert cap_of(now, "stones") == 72 and there(now, "stones") == 36 + 90 + REFUND["base"]["stones"]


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


def test_a_mix_with_cook_roots_stops_once_the_pot_hangs() -> None:
    """It goes on until then, and what it waits for is a later stretch's (SC43). A rule on it names the pot from then on, on anybody's day (1157)."""
    was = before("base")
    now = over(replace(was, economy=replace(was.economy, mixes=(Mix(MixId("both"), "both", (
        CardShare(CardId("cook_roots"), 2_500), CardShare(CardId("woodcutting"), 7_500))),))))
    mix = MixId("both")
    going = {"cook_roots": Fraction(1, 4), "cut_wood": Fraction(3, 4)}
    for stage, shares in ((0, going), (1, {})):
        economy = replace(now.economy, cards={**now.economy.cards, CardId("hang_pot"): CardState(stage=stage)})
        town = Seam().town(economy, made(), facts_of(replace(now, economy=economy), made(), Seam()))
        assert shares_of(town, mix) == shares
    roast, pot, hungry = CardId("cook_roots"), CardId("cook_pot"), NeedIs(StateId("hungry"))
    low, few, wood = at_most("roots", 5, 9), at_most("roots", 2, 4), TapRule(at_most("roots", 5, 9), CardId("cut_wood"))
    day = Day(None, (wood, TapRule(low, roast, hungry), TapRule(few, roast), TapRule(few, pot), wood), on=(1, 4), and_on=(1,), made=(1, 3, 4))
    ruled = replace(now, economy=replace(now.economy, days={PLAYER: day, LUCY: day}))
    assert settled(ruled, made(), Seam()).economy.days == ruled.economy.days
    hung = replace(ruled, economy=replace(ruled.economy, cards={**ruled.economy.cards, CardId("hang_pot"): CardState(stage=1)}))
    named = Day(None, (wood, TapRule(low, pot, hungry), TapRule(few, pot), wood), on=(1, 3), and_on=(1,), made=(1, 3))
    assert settled(hung, made(), Seam()).economy.days == {PLAYER: named, LUCY: named}


def test_a_job_that_ends_with_the_opening_keeps_its_row_and_the_others_have_its_share() -> None:
    was, mix = before("base"), MixId("own")
    parts = (("woodcutting", 3_000), ("forage", 1_000), ("scavenge", 2_000), ("lay_to_dry", 4_000))
    now = over(replace(was, economy=replace(was.economy, mixes=(Mix(mix, "own", tuple(CardShare(CardId(c), n) for c, n in parts)),), days={PLAYER: Day(mix)})))
    shown = view(now, made())
    assert [(p.card, p.share_bp) for p in shown.mixes[0].parts if isinstance(p, CardShare)] == [
        ("cut_wood", 3_000), ("dig_roots", 1_000), ("scavenge", 2_000), ("lay_to_dry", 4_000)]
    assert shown.finished_parts == {"lay_to_dry"} and not shown.greyed_mixes
    (plan,) = Folk(Seam().town(now.economy, made(), facts_of(now, made(), Seam()))).day_of(PLAYER)
    assert plan == {"cut_wood": Fraction(1, 2), "dig_roots": Fraction(1, 6), "scavenge": Fraction(1, 3)}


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


@pytest.mark.parametrize(("begun", "line"), [
    (("raised_bed", "screen_fire"), "screen_apart.screen"), (("raised_bed",), None), (("screen_fire",), "screen_apart.screen"), ((), None)])
def test_what_was_taken_apart_is_told_in_the_words_for_it(begun: tuple[str, ...], line: str | None) -> None:
    """A stage of the one and a pile of the other are enough. The line is said by the first visit, and by no later one."""
    was = before("base")
    some = {"raised_bed": CardState(stage=1), "screen_fire": CardState(pile={StoreId("stones"): 1})}
    cards = {c: s for c, s in was.economy.cards.items() if c not in some} | {CardId(c): some[c] for c in begun}
    now = over(replace(was, economy=replace(was.economy, cards=cards)))
    assert decode(encode(now)) == now
    for _ in range(2):
        now = visit(now, made(), now.calendar.last_seen + 60, True).save
        assert [n.said.line for n in now.page.notes if n.said.line.startswith("screen_apart")] == ([line] if line else [])


def with_rules(*rules: MixRule | TapRule, on: tuple[int, ...] = (), mixes: tuple[Mix, ...] = ()) -> Save:
    was = before("base")
    day = Day(None, rules, on, CardId("rest"))
    orders = replace(was.economy.orders, queue=(QueuedTap(CardId("rest"), began=2),))
    return replace(was, economy=replace(was.economy, mixes=mixes, days={PLAYER: day}, orders=orders))


def test_the_tap_and_the_queue_under_way_end_and_a_rule_that_goes_on_stays_on() -> None:
    taps = [TapRule(at_most("roots", 5, 9), CardId(c)) for c in ("lay_to_dry", "forage", "rest", "woodcutting")]
    now = over(with_rules(*taps, on=(0, 1, 3))).economy
    assert now.orders.queue == () and now.days[PLAYER].tap is None
    assert runs_all(over(with_rules(*taps)), PLAYER) == ["drying_wall", "dig_roots", "rest_town", "cut_wood"] and now.days[PLAYER].on == (0, 1, 3)
    assert over(with_rules(*taps, on=(0, 3))).economy.days[PLAYER].on == (0, 3)


def test_a_rule_that_names_a_job_names_the_one_that_follows_and_only_where_it_cant_has_a_mix_of_it_alone() -> None:
    """The heap is only there from the hand-over on. On anybody's day but the player's no rule names cook_roots, which is no standing job.
    A mix with less than all of the card isn't it, and an id that is taken is left alone."""
    def mix(name: str, share: int) -> Mix:
        return Mix(MixId(name), "Mine", (CardShare(CardId("cook_roots"), share),))
    names = {"woodcutting": "cut_wood", "gather_wood": "cut_wood", "scavenge_opening": "scavenge", "forage": "dig_roots", "rest": "rest_town", "cook_roots": "cook_roots"}
    taps = tuple(TapRule(at_most("damp_wood", 5, 9), CardId(c)) for c in names)
    for has, takes in (((mix("some", 9_000), mix("all", 10_000)), "all"), ((mix("cook_roots.1", 9_000),), "cook_roots.2")):
        was = with_rules(*taps, mixes=has)
        now = over(replace(was, economy=replace(was.economy, days={**was.economy.days, CREW: Day(None, taps)}))).economy
        assert now.days[PLAYER].rules == tuple(TapRule(taps[0].when, CardId(new)) for new in names.values())
        assert now.days[LUCY].rules == (*now.days[PLAYER].rules[:-1], MixRule(taps[0].when, MixId(takes)))
        assert now.mixes == (has if takes == "all" else (*has, Mix(MixId(takes), "", (CardShare(CardId("cook_roots"), 10_000),))))


def test_a_rule_reads_its_store_by_the_new_name_and_goes_with_a_store_that_ends() -> None:
    """A store that is gone would read as empty, and hold the rule on for good."""
    all_of = Mix(MixId("all"), "Mine", (CardShare(CardId("forage"), 10_000),))
    stores, (was, share) = ("catch", "energy", "smoked", "roots"), [OnStore(StoreId(s), False, ShareMark(2500), ShareMark(7500)) for s in ("catch", "meat")]
    for taps in (False, True):
        rules = (TapRule(when, CardId("forage")) if taps else MixRule(when, all_of.id) for when in (*(at_most(s, 5, 9) for s in stores), was))
        now = over(with_rules(*rules, mixes=(all_of,))).economy
        assert [r.when for r in now.days[PLAYER].rules] == [*(at_most(s, 5, 9) for s in ("meat", "smoked_strips", "roots")), share]


def test_each_of_two_things_a_rule_waits_on_goes_over_by_itself_and_either_takes_the_rule() -> None:
    """The latches of the one after them go with it to its new place."""
    all_of, ended, season = Mix(MixId("all"), "Mine", (CardShare(CardId("forage"), 10_000),)), at_most("energy", 1, 4), SeasonIs("wet")
    both, tap = MixRule(at_most("catch", 5, 9), all_of.id, at_most("smoked", 1, 4)), TapRule(season, CardId("forage"), at_most("roots", 5, 9))
    gone = (replace(both, and_when=ended), replace(both, when=ended), replace(both, and_when=at_most("heap_of_old", 5, 9)))
    was = with_rules(*gone, both, tap, on=(0, 3), mixes=(all_of,))
    days = {who: replace(day, and_on=(1, 3, 4)) for who, day in was.economy.days.items()}
    now = over(replace(was, economy=replace(was.economy, days=days))).economy.days[PLAYER]
    assert now.rules == (MixRule(at_most("meat", 5, 9), all_of.id, at_most("smoked_strips", 1, 4)), TapRule(season, CardId("dig_roots"), at_most("roots", 5, 9)))
    assert (now.on, now.and_on) == ((0,), (0, 1))


def test_a_rule_on_a_need_goes_on() -> None:
    all_of, tired = Mix(MixId("all"), "Mine", (CardShare(CardId("forage"), 10_000),)), NeedIs(StateId("tired"))
    was = with_rules(TapRule(tired, CardId("rest")), MixRule(tired, all_of.id), mixes=(all_of,))
    now = over(was).economy
    assert now.days[PLAYER].rules == (TapRule(tired, CardId("rest_town")), MixRule(tired, all_of.id)) and shares(over(was), "all") == {"dig_roots": 10_000}


@pytest.mark.parametrize("night", [False, True])
def test_the_second_day_begins_once_the_night_has_been_seen_and_not_by_a_dawn(night: bool) -> None:
    """Rulings 449 and 420. The scene that ends the first day is of that day, and all that is said after it is of the next."""
    was = new_save(made(), 1, FIRST)
    cards = {CardId(c): CardState(stage=1) for c in ("strike_fire", *(("night",) if night else ()))}
    was = replace(was, economy=replace(was.economy, cards=cards), calendar=replace(was.calendar, days=1))
    said = visit(was, made(), 60, True).save
    scenes = {s.beat: {x.dawn for x in s.lines} for s in said.story.unshown}
    assert scenes.get(BeatId("t_h1")) == ({-1} if night else None)
    assert {x.dawn for x in said.story.journal} == {0 if night else -1}
    now = over(said).story
    assert (now.journal, now.unshown) == (said.story.journal, said.story.unshown)
