"""Week six's rows in each route's chapter readout (report.route_text; docs/design/weeks/week-six-plan.md, item 11), read
from the play's recorded saves and lines between the end of the chapter before and this chapter's end (the visits
v1.exit_save names), so they cost no play: the walks below and about how long the post's store stood under one item;
the entrance's standing fight's rounds in stretches with its hold running against without; the line's rounds with the
laid-up chip shown against not, and how often the route's cure ran; the lane each role was cast on; each chain's length
per cast. Rows for a fight or chip the rules or the save lack are left out. Ids and numbers only (CLAUDE.md, "Never
spoil the owner")."""
from ashfall_app.engine import ActionId, ChipId, Save, StoreId, Unlock, UnlockKind
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.unlocks.unlocked import is_unlocked
from tests.daythree.play.chapter import Later
from tests.daytwo.play.player import DayTwoPlayer
from tests.weekfive import spans
from tests.weekfive.reads import cast_line, chain_lengths, chain_text
from tests.weekone import verdicts as v1

CHAPTERS = ("thirtysix", "thirtyseven", "thirtyeight", "thirtynine")
"""The chapters whose route readouts carry these rows."""
WALKS, BIND = StoreId("seam_trips"), StoreId("post_stores")
"""The walks' count, and the store a walk takes at its start (D-245)."""
ENTRANCE, LINE = "colony_lift", "raid_line"
"""The standing fight at R3's entrance, held by a card while it runs, and the line's, which the laid-up chip weakens."""
LAID_UP = ChipId("laid_up")
ROLES = ("tracker", "smith")


def rows(name: str, p: DayTwoPlayer, before: Later, chapter: Later) -> list[str]:
    """`p`'s rows from the end of `before` (the chapter before) to the end of `chapter`."""
    first, last = v1.exit_save(p, before), v1.exit_save(p, chapter)
    saves = [s for s, _ in p.history if first.time <= s.time <= last.time]
    r = p.rules
    out = [f"walks below {spans.gained(saves, r, WALKS):.1f}; {BIND} under 1 item about "
           f"{spans.hours_under_one(saves, r, BIND):.1f} h of {(last.time - first.time) / 3600:.1f} h"]
    if _runs(last, p, ENTRANCE):
        held, bare = spans.split_rounds(saves, r, ENTRANCE, spans.ran(spans.holders_of(r, ENTRANCE)))
        out.append(f"entrance {ENTRANCE}: {held.plus(bare.fought, bare.lost).text()}; with its hold running "
                   f"{held.text()}; without {bare.text()}")
    if _runs(last, p, LINE) and is_unlocked(last, r, Unlock(UnlockKind.CHIP, LAID_UP)):
        on, off = spans.split_rounds(saves, r, LINE, spans.shown(r, LAID_UP))
        cures = [c.cure for c in chapter.chip_rules if c.chip == LAID_UP]
        ran = ", ".join(f"{c} ran {completions(last, r, c) - completions(first, r, c)}" for c in cures) or "no cure rule"
        out.append(f"line {LINE}: {on.plus(off.fought, off.lost).text()}; with {LAID_UP} shown {on.text()}; "
                   f"without {off.text()}; {ran}")
    out.append(cast_line(name, last, r, ROLES))
    told = [x for x in p.lines if first.time < x.time <= last.time]
    return out + chain_text(name, chain_lengths(told, r))


def _runs(s: Save, p: DayTwoPlayer, runner: str) -> bool:
    return any(a.id == runner for a in p.rules.standing) and is_unlocked(s, p.rules, Unlock(UnlockKind.ACTION, ActionId(runner)))
