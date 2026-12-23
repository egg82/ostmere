"""What a card of the opening says it waits for, and that a need brings the player no store."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import ByCrew, Standing
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import On, PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, BeatId
from ashfall_app.design.opening.needs import Need
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import Move, Screen
from ashfall_app.economy.state import Learned
from ashfall_app.engine.core.ids import CardId, SkillId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.work import Matters
from ashfall_app.story.state import Since
from tests.economy.small import rate
from tests.game.shown.test_view_small import SHED, WOOD, begun, book
from tests.story import small
from tests.story.small import TWO_ID

SKILL = SkillId("scavenging")


def test_a_need_is_no_store_to_the_player() -> None:
    made = book()
    needing = replace(made, needs=(Need(WOOD),))
    assert WOOD in {s.store for s in view(begun(made), made).stores}
    assert WOOD not in {s.store for s in view(begun(needing), needing).stores}


def found(need: bool, levels: tuple[int, ...] = (2,), also: bool = True, maker: str = "") -> Catalogue:
    """A shed short of wood, as its price or as a need, and a scene for each of `levels` that gives some."""
    made = book()
    shed = replace(made.cards[SHED], stretch=OPENING, doer=ByCrew(PersonTarget(PLAYER)))
    if need:
        shed = replace(shed, inputs=(), needs={1: small.flag("wood_1")})
    states = [replace(small.state("wood_1"), level=Level(Measures.STORE, "wood", False, Fraction(1), None), measured=True)]
    beats = dict(made.beats)
    for n in levels:
        states.append(replace(small.state(f"at_{n}"), level=Level(Measures.SKILL, "scavenging", False, Fraction(n), None), measured=True))
        when = small.both(small.flag(f"at_{n}"), ALWAYS if also else small.flag("met"))
        beats[BeatId(f"find_{n}")] = replace(small.beat(f"find_{n}", when), moves=(Move(ALWAYS, WOOD, Fraction(1), False),))
    cards = {**made.cards, SHED: shed}
    if maker:
        saw = replace(small.card("saw"), when=small.flag("met"))
        by_hand = {"brings": replace(saw, brings={WOOD: Fraction(1)}), "pays": replace(saw, pays=((rate("sawn", On.STORE, "wood", 1), None),))}
        standing = replace(saw, standing=Standing(((WOOD, Fraction(1)),), (), None, None, None))
        cards[CardId("saw")] = replace(standing, stretch=TWO_ID) if maker == "later" else by_hand.get(maker, standing)
    words = (("wait:skill", "{skill} level {n}"), ("wait:store", "{store} {n}"), ("wait:have", ", have {have}"), ("skill:scavenging", "Scavenging"),
             ("item:wood", "wood"))
    screens = (*made.screens, *(Screen("ui-words", key, ALWAYS, {"kind": key.split(":")[0], "text": text}) for key, text in words))
    return replace(made, cards=cards, beats=beats, screens=screens, states={**made.states, **{s.id: s for s in states}})


def saved(made: Catalogue, skill: bool = True, seen: tuple[str, ...] = ()) -> Save:
    save = begun(made)
    skills = {SKILL: Learned()} if skill else {}
    story = replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 1) for b in seen}})
    return replace(save, story=story, economy=replace(save.economy, skills=skills, stores={WOOD: Segment(0, 0, 0)}))


def shed_says(made: Catalogue, save: Save) -> tuple[str | None, Matters]:
    card = next(c for c in view(save, made).cards if c.card == SHED)
    return card.unmet_need, card.matters


@pytest.mark.parametrize("need", [True, False], ids=["need", "price"])
def test_a_card_short_of_what_is_found_says_the_level_the_next_comes_with(need: bool) -> None:
    made = found(need, levels=(9, 2))
    said, matters = shed_says(made, saved(made))
    assert said is not None and said.startswith("Scavenging level 2, have ")
    assert matters is Matters.NEED
    said, _ = shed_says(made, saved(made, seen=("find_2",)))
    assert said is not None and said.startswith("Scavenging level 9, have ")


def test_work_of_a_stretch_still_to_come_is_no_way_to_it() -> None:
    made = found(True, maker="later")
    said, _ = shed_says(made, saved(made))
    assert said is not None and "level" in said


@pytest.mark.parametrize(("case", "skill", "seen"), [
    (found(True), False, ()),
    (found(True), True, ("find_2",)),
    (found(True, also=False), True, ()),
    (found(True, maker="stands"), True, ()),
    (found(True, maker="brings"), True, ()),
    (found(True, maker="pays"), True, ()),
], ids=["skill_not_opened", "scene_played", "waits_for_more", "work_makes_it", "work_brings_it", "work_pays_it"])
def test_no_level_is_said(case: Catalogue, skill: bool, seen: tuple[str, ...]) -> None:
    said, _ = shed_says(case, saved(case, skill, seen))
    assert said is None or "level" not in said
