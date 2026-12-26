"""What is asked before anything is sent or saved, to the wire."""
import math
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction

from ...economy.settling.spans import reaches
from ...economy.steps import Forecast
from ...engine.core.ids import CardId
from ...engine.core.units import RATE_SCALE
from ...game.screen import StoreView, View
from ...game.views.choices import Asked, Party
from ...economy.state import SkillAt
from ...game.work import GoalView, Named, SkillAheadView
from . import answers, convert_work
from .next import rows
from .convert import landings
from .convert_days import bar, day, reached
from .names import Names


@dataclass(frozen=True)
class _Worded:
    names: Mapping[tuple[Named, str], str]
    words: Mapping[str, str]
    halves: Mapping[CardId, tuple[Asked, ...]]


def party_shown(card: str, p: Party) -> answers.PartyShown:
    return answers.PartyShown(kind="party", party=convert_work.party(Names(_Worded(p.names, {}, p.halves)), card, p))


def _goal(g: GoalView) -> rows.MixGoal:
    of = (Named.SKILL, g.until.skill) if isinstance(g.until, SkillAt) else (Named.STORE, g.until.store)
    return rows.MixGoal(until=reached(Names(_Worded({of: g.name}, {}, {})), g.until), lands_at=g.lands_at)


def _after(s: StoreView, f: Forecast) -> answers.StoreAfter:
    rate, fills, empties = math.floor(f.rates.get(s.store, 0) * RATE_SCALE), f.fills.get(s.store), f.empties.get(s.store)
    day = None if (average := f.averages.get(s.store)) is None else math.floor(average * RATE_SCALE)
    if s.carted and s.now is not None:  # The forecast leaves the carts' share out, so the times are counted here, as the view's are.
        rate, day = rate + s.carted, None
        by = Fraction(rate, RATE_SCALE)
        fills = None if s.cap is None else reaches(by, s.now.start, s.cap - s.now.start_value)
        empties = reaches(by, s.now.start, -s.now.start_value)
    return answers.StoreAfter(store=s.store, rate=rate, day_rate=day, fills_at=fills, empties_at=empties)


def preview(v: View, f: Forecast, whole: bool, goals: tuple[GoalView, ...], skills: tuple[SkillAheadView, ...]) -> answers.Preview:
    """`v` is of the copy that the actions were tried on."""
    n = Names(v)
    return answers.Preview(
        kind="preview", until_at=f.until, whole=whole,
        stores_after=[_after(s, f) for s in v.stores],
        landings=landings(n, f.landings),
        bar=bar(n, v.day), rows_full=[answers.RowFull(owner=d.who, full=day(n, d).full) for d in v.days if d.full],
        goals=[_goal(g) for g in goals],
        skill_levels=[answers.SkillAhead(skill=s.skill, name=s.name, level=s.level, now_at=s.now_at, then_at=s.then_at) for s in skills],
        mix_names=[answers.MixName(mix=m.id, name=n(Named.MIX, m.id)) for m in v.mixes])
