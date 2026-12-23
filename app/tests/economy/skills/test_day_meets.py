"""One day that a hurt (EN45), a skill (EN61) and the pen's count all have a part in: whoever is laid up is at no work, so
learns nothing and leaves nobody at the ore."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import Do, Effect, On, Per, PersonTarget, SkillTarget
from ashfall_app.design.parts.kept import Laid
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import CardId, MixId, SkillId, StoreId
from tests.economy.small import DAY, HOUR, OPEN, Played, line, small, there, through
from tests.economy.towns import facts_of, holding

CRAFT = SkillId("craft")
TOP = Effect(EffectId("top"), On.TOP, "craft", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(CRAFT),), sized_hh=Fraction(1000))
DOWN = Effect(EffectId("iii-1/r_davy_down"), On.TIME, "down", Do.SET, Fraction(2), Per.ONCE, None, (PersonTarget(PLAYER),),
              when=Atom(Fact.STATE, "davy_limp"), unit="days", hurt=Laid.BED)
MINE: Card = replace(line("mine", {"ore": 6}), skill=(Case(ALWAYS, CRAFT),))
MADE = small(TOP, DOWN, cards=(MINE,), counts=("pen_unfed",))
MIX = Mix(MixId("m"), "M", (CardShare(CardId("mine"), 10_000),))


@pytest.mark.parametrize("hurt", [False, True])
def test_whoever_is_laid_up_learns_nothing_and_leaves_the_pen_unfed(hurt: bool) -> None:
    facts = {**OPEN, (Fact.DONE, "cage_gate"): True, (Fact.STATE, "davy_limp"): hurt}
    loop = Played(replace(holding(), mixes=(MIX,), days={PLAYER: Day(MIX.id)}), MADE, facts, Asks(hands_now))
    through(loop, DAY)
    economy = dawn(loop.economy, MADE, facts_of(MADE, facts), frozenset(), 1).economy
    learned = economy.skills[CRAFT]
    assert learned.lifts == ("top",), "the top lifts whether or not they can work"
    assert [h.person for h in economy.hurts] == ([PLAYER] if hurt else [])
    assert (learned.work.start_value > HOUR, StoreId("ore") in economy.stores and there(economy, "ore") > 0, "pen_unfed" in economy.tallies) == (not hurt, not hurt, hurt)
