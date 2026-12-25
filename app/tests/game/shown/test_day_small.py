"""The bar of the player's day (SC42) and the name of a mix the game made (rulings 394 and 395), each on one small save."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.day.days import CardPart
from ashfall_app.design.cards import Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId, StateId
from ashfall_app.design.records import Answer
from ashfall_app.economy.state import CardShare, CardState, Day, Mix, MixShare, Part
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, MixId, OfferId
from ashfall_app.game.actions import GiveAnswer
from ashfall_app.game.answers import Given, give
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.state import Asked, Since
from tests.economy.small import line, rate
from tests.story import small
from tests.game.shown.test_view_small import begun, book, word

SHED, LATE = CardId("shed"), CardId("late")


def claim(name: str, percent: Fraction | int, within: CardId | None = None) -> Effect:
    asks = rate(name, On.SHARE, "x", percent, Per.DAY, Do.TAKE, within=(CardTarget(within),) if within else (), unit="percent")
    return replace(asks, reaches=(PersonTarget(PLAYER),))


def claiming(*claims: Effect) -> Catalogue:
    made = book()
    return replace(made, effects={**made.effects, **{EffectId(c.id): c for c in claims}})


def having(made: Catalogue, *mixes: tuple[Part, ...], names: tuple[str, ...] = ("",)) -> Save:
    save = begun(made)
    rows = tuple(Mix(MixId(f"m{n}"), name, parts) for n, (name, parts) in enumerate(zip(names, mixes, strict=True)))
    return replace(save, economy=replace(save.economy, mixes=rows))


def test_claims_over_the_day_are_all_on_the_bar_and_the_last_fails():
    made = claiming(claim("a", 60, SHED), claim("b", 25), claim("c", 30))
    got = view(begun(made), made).day
    assert [(c.source, c.share_bp, c.fails) for c in got.claims] == [("a", 6000, False), ("b", 2500, False), ("c", 3000, True)]


def test_claims_that_come_to_the_whole_are_the_whole_on_the_bar():
    made = claiming(*(claim(n, Fraction(100, 3)) for n in "abc"))
    got = view(begun(made), made).day
    assert sum(c.share_bp for c in got.claims) == 10_000 and not any(c.fails for c in got.claims)


def test_a_claim_has_the_name_of_its_card_on_screen_and_no_name_without_one():
    made = claiming(claim("a", 10, SHED), claim("b", 10), claim("c", 10, LATE))
    wire = wire_view(view(begun(made), made)).bar
    assert [(c.source, c.name) for c in wire.claims] == [("a", "name_shed"), ("b", None), ("c", None)], "late isn't on screen yet"


def test_a_rate_that_has_a_claim_word_goes_by_it_whether_or_not_its_card_is_on_screen():
    """Ruling 455."""
    made = claiming(replace(claim("a", 10, SHED), claim_as="claim_x"), replace(claim("b", 10), claim_as="claim_x"))
    made = replace(made, screens=(*made.screens, word("claim", "claim_x")))
    wire = wire_view(view(begun(made), made)).bar
    assert [(c.source, c.name) for c in wire.claims] == [("a", "the claim_x"), ("b", "the claim_x")]


def test_what_an_answer_takes_goes_by_its_button_as_it_read_when_it_was_given():
    """Ruling 455: the first id in the answer's `card`, in the version that held then."""
    dig = Effect(EffectId("o_ash/dig"), On.HOURS, "hand_hours", Do.TAKE, Fraction(3), Per.ONCE, None, (PersonTarget(PLAYER),), unit="hand_hours")
    made = book()
    ash, met = OfferId("o_ash"), StateId("met")
    then = small.line("btn_yes_then", "card:o_ash", 3, small.flag("met"))
    lines = (then, *made.lines["card:o_ash"])
    yes = Answer(AnswerId("yes"), (LineKey("btn_yes_then"), LineKey("why_no")), ALWAYS, (), (Case(ALWAYS, (dig,)),), (), {})
    question = replace(made.questions[ash], answers=(yes,))
    made = replace(made, lines={**made.lines, "card:o_ash": lines}, questions={ash: question})

    def having_met(save: Save, holds: bool) -> Save:
        return replace(save, story=replace(save.story, states={**save.story.states, met: holds}))

    asked = having_met(begun(made), True)
    asked = replace(asked, story=replace(asked.story, asked={ash: Asked(Since(0, 1))}))
    got = give(asked, made, GiveAnswer(ash, AnswerId("yes")), Seam())
    assert isinstance(got, Given)
    later = having_met(decode(encode(got.save)), False)
    assert [(c.source, c.name) for c in wire_view(view(later, made)).bar.claims] == [("o_ash/dig", "btn_yes_then")]


@pytest.mark.parametrize(("mixes", "names", "called"), [
    (((CardShare(SHED, 1700),),), ("",), "name_shed"),
    (((MixShare(MixId("m1"), 5000),), (CardShare(SHED, 5000),)), ("", "Days"), "name_shed"),
    (((),), ("",), "the idle"),
    (((CardShare(SHED, 1700),),), ("Mine",), "Mine"),
])
def test_a_mix_the_game_made_goes_by_its_first_card(mixes: tuple[tuple[Part, ...], ...], names: tuple[str, ...], called: str):
    made = book()
    made = replace(made, screens=(*made.screens, word("state", "idle")))
    assert wire_view(view(having(made, *mixes, names=names), made)).mixes[0].name == called


def test_a_part_of_a_mix_is_named_and_says_whether_its_job_is_over():
    made = book()
    done, gone, waits = CardId("shed"), CardId("late"), CardId("walk")
    cards = dict(made.cards)
    cards[done] = replace(cards[done], stages=1, standing=None)
    cards[gone] = replace(cards[gone], standing=Standing((), (), None, ALWAYS, None))
    made = replace(made, cards=cards)
    save = having(made, (CardShare(done, 3000), CardShare(gone, 3000), CardShare(waits, 3000)))
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, done: CardState(stage=1)}))
    [mix] = wire_view(view(save, made)).mixes
    assert [(p.card, p.name, p.finished) for p in mix.parts if isinstance(p, CardPart)] == [("shed", "name_shed", True), ("late", "name_late", True), ("walk", "name_walk", False)]


DONE, WALK = CardId("shed"), CardId("walk")


def idling(*effects: Effect, over: tuple[CardId, ...], shares: tuple[tuple[CardId, int], ...]) -> tuple[int, list[str]]:
    """What the wire's bar says of a running mix, with the jobs in `over` done."""
    made = claiming(*effects, rate("cap_wood", On.CAP, "wood", 100_000, Per.STANDING))
    jobs = {c: replace(small.card(c), stages=1) if c in over else line(c, {"wood": 1}) for c in (DONE, WALK)}
    made = replace(made, cards={**made.cards, **jobs})
    save = having(made, tuple(CardShare(c, n) for c, n in shares))
    economy = replace(save.economy, cards={**save.economy.cards, **{c: CardState(stage=1) for c in over}}, days={PLAYER: Day(MixId("m0"))})
    bar = wire_view(view(replace(save, economy=economy), made)).bar
    return bar.idle, bar.empty


@pytest.mark.parametrize(("over", "shares", "said"), [
    ((DONE,), ((DONE, 10_000),), (10_000, ["shed"])),
    ((DONE,), ((DONE, 6000), (WALK, 4000)), (0, list[str]())),
    ((), ((DONE, 6000), (WALK, 4000)), (0, list[str]())),
    ((), ((DONE, 5000), (WALK, 4000)), (1000, list[str]())),
    ((DONE, WALK), ((DONE, 5000), (WALK, 4000)), (10_000, ["shed", "walk"])),
])
def test_a_part_of_the_mix_that_nothing_can_take_is_empty(over: tuple[CardId, ...], shares: tuple[tuple[CardId, int], ...], said: tuple[int, list[str]]):
    """SC43: a done job whose share another takes is not empty, and what the mix itself leaves is no job's."""
    assert idling(over=over, shares=shares) == said


def test_what_a_claim_takes_is_not_idle():
    assert idling(claim("a", 20), over=(DONE,), shares=((DONE, 10_000),)) == (8000, ["shed"])
    assert idling(claim("a", 20), over=(), shares=((DONE, 6000), (WALK, 4000))) == (0, [])
    assert idling(claim("a", 60, DONE), over=(), shares=((DONE, 6000), (WALK, 3000))) == (1000, []), "the claim has all of its card's share"
