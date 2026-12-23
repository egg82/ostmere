"""Every marker pays when its level lands (docs/decisions.md: a promise shown is kept). Static: read off the merged
content and its rules, no play."""
from dataclasses import replace
from functools import cache

from ashfall_app.engine import (
    CardDef, CardId, FlowKind, Modifier, ModifierKind, Outcome, PacingCurve, RateRef, Rules, SkillDef, SkillId, SourceId,
    TriggerDef, TriggerId, per_hour, units,
)
from ashfall_app.engine.orders.orders import AtLeast, SkillLevel
from ashfall_app.rules.schema import Opening, load_opening, to_rules


@cache
def merged() -> tuple[Opening, Rules]:
    o = load_opening()
    return o, to_rules(o)


def paid_levels(rules: Rules) -> dict[str, set[int]]:
    """Levels something lands on or reads: a trigger on the level, or a card's requires on it."""
    out: dict[str, set[int]] = {}
    conds = [t.when for t in rules.triggers] + [r for c in rules.cards for r in c.requires]
    for w in conds:
        if isinstance(w, AtLeast) and isinstance(w.subject, SkillLevel):
            out.setdefault(str(w.subject.skill), set()).add(w.value)
    return out


def unpaid_markers(o: Opening, rules: Rules) -> list[str]:
    paid = paid_levels(rules)
    return [f"{s.id} {lv.level} ({lv.pays_key})" for s in o.skills for lv in s.levels
            if lv.level not in paid.get(s.id, set())]


def test_every_marker_pays_when_its_level_lands():
    assert unpaid_markers(*merged()) == []
