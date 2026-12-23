"""Two checks past the sinks (docs/design/banked-time-plan.md, item 7), each a pure function of a save and the rules,
so they read any chapter: a card showing every need met starts when tapped, and a tapped card lands when the page draws
it. Problems name ids and seconds only (CLAUDE.md, "Never spoil the owner")."""
from collections.abc import Iterable

from ashfall_app.engine import (
    AtLeast, CardCount, CardId, CardView, Rules, Save, SkillLevel, Unlock, UnlockKind, Unlocked, View, advance,
    value_at,
)
from ashfall_app.engine.loop.work import completions


def needs_met_blocked(views: Iterable[View]) -> tuple[int, list[str]]:
    """(cards judged, those showing every need met whose blocker is not a skill level, a card's completions or the
    answer to the open ask its face names (CardView.held_by))."""
    checked, broken = 0, set[str]()
    for v in views:
        for c in v.cards:
            if c.cap is not None and c.completions >= c.cap:
                continue
            if all(value_at(n.segment, v.time) >= n.quantity for n in c.needs):
                checked += 1
                shown = c.blocker is not None and isinstance(c.blocker.condition, AtLeast) \
                    and (isinstance(c.blocker.condition.subject, SkillLevel | CardCount) or _asked(c))
                if c.blocker is not None and not shown:
                    broken.add(f"{c.card} at t={v.time}")
    return checked, sorted(broken)


def _asked(c: CardView) -> bool:
    """The card's blocker is the answer to the open dilemma holding it, which its face names (dilemma-holds.txt)."""
    return c.held_by is not None and c.blocker is not None \
        and c.blocker.condition == AtLeast(Unlocked(Unlock(UnlockKind.ANSWERED, c.held_by)), 1, 1)


def landing_kept(save: Save, rules: Rules, card: CardId, at: int) -> bool:
    """A tap of `card` drawn landing at `at` lands then: one more completion at `at`, none a second before."""
    before = completions(save, rules, card)
    early = completions(advance(save, rules, at - 1), rules, card) if at - 1 > save.time else before
    return early == before and completions(advance(save, rules, at), rules, card) == before + 1
