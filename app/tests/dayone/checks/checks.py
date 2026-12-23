"""The checks on one played route, each a pure function of the player's records that returns its problems (empty: the
check holds). Both name minutes and content ids only (CLAUDE.md, "Never spoil the owner")."""
from collections.abc import Iterable

from ashfall_app.engine import View
from tests.dayone.player.beats import STORY

# ---------- the story ----------

def story_order(landed_at: dict[str, int], all_land: bool = True) -> list[str]:
    """Day one's beats all land (`all_land`; a route that is only reported need not), in the authored order
    (H6 < H7 < B3 and H1 < H2 among them)."""
    missing = [b for b in STORY if b not in landed_at] if all_land else []
    order = sorted((b for b in STORY if b in landed_at), key=lambda b: (landed_at[b], STORY.index(b)))
    found = [f"never landed: {missing}"] if missing else []
    return found + ([f"order {order}"] if order != [b for b in STORY if b in order] else [])


# ---------- queueable before it can be afforded ----------

def boosts_shown_unready(seen: Iterable[View], returns: set[int], end_at: int, boosts: tuple[str, ...]) -> list[str]:
    """Each push of each rate- or cap-raising step is on screen unready with a known ready time during a visit before
    it turns ready, so the queue can wait on it, unless it turns ready while the player is there (the plan's design
    rule for the 2 AM test). `seen`: every view the player saw, in order; `returns`: the times it came back. A push
    first seen ready on a return was readied unseen, and the babysitter is ahead."""
    views = list(seen)
    found: list[str] = []
    for card in boosts:
        queueable: set[int] = set()
        done: set[int] = set()
        for v in views:
            cv = next((c for c in v.cards if c.card == card), None)
            if cv is None or cv.completions in done:
                continue
            if cv.blocker is not None:
                if cv.blocker.ready_at is not None:
                    queueable.add(cv.completions)
                continue
            done.add(cv.completions)
            if v.time in returns and cv.completions not in queueable:
                found.append(f"{card} push {cv.completions + 1} first seen ready on a return, "
                             f"{(v.time - end_at) / 3600:.1f}h after the end")
    return found
