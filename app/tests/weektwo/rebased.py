"""A save at a chapter's end written under the rules the next chapter ships after, rebased onto today's and played on
(docs/design/weeks/week-two-plan.md, item 13: "a save rebased from each earlier chapter's end loads and plays on"). The save is
the route's own: its save at the end of the saved chapter before (CHECKPOINT) with what the rules without the next
chapter lack dropped, then its decisions after that replayed under those rules to the end of the visit the chapter's
last beat is seen in, each verb applied as it was (a tap the old rules refuse is skipped, counted and logged; any other verb that no longer fits fails the replay); the first chapter's
decisions are replayed from the start. Each chapter's end is under the shipped chapters without the ones after it (day
nineteen's without days twenty-two and twenty-three, day twenty-two's without day twenty-three). A replay so costs one
chapter's decisions, however deep the chapter. Where content after the chapter acts before the checkpoint (a rule that
applies from early on), its effects on what the chapter's rules share stay in the save while its own ids go, so the save
is the old build's shape but not, there, a fresh old-build player's numbers. The replay is written once, by
tools/chapter_saves.py, and the tests read it back (from_saved, ends.py). Ids only (CLAUDE.md, "Never spoil the
owner")."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache, partial
from hashlib import sha256
from inspect import getsource
from pathlib import Path

from ashfall_app.engine import (
    AnswerOffer, AtLeast, AtMost, CardId, Order, Rules, Save, SetOrders, StateFormatError, StoreValue, TapCard, TriggerId, Verb,
    advance, decide, decode, encode, new_save, rebase, verb_to_json,
)
from ashfall_app.engine.loop.work import tappable
from ashfall_app.engine.orders.decisions import cut_in, cuts_in
from ashfall_app.engine.savefile.codec import Json, canonical
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.chapter_files import day
from ashfall_app.rules.schema import CLOSING, DAYS, OPENING, load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.play.player import DayTwoPlayer
from tests.weekone import verdicts as v1
from tests.weektwo import ends, keys, routes
from tests.weektwo.routes import played
from tests.weektwo.verdicts import CHAPTERS

PLAYED_ON_S = 24 * 3600


@dataclass(frozen=True)
class Rebased:
    before: Save
    """The save at the chapter's end under the rules without the next chapter."""
    loaded: Save
    """The same save rebased onto today's rules."""
    later: Save
    """The loaded save PLAYED_ON_S later with nobody deciding."""


def through(day: Path, days: tuple[Path, ...] = DAYS) -> tuple[Path, ...]:
    """The shipped chapters up to and including `day` in story order, then the closing ones (prestige and its pays): a
    chapter added after `day` changes nothing here."""
    return (*days[:days.index(day) + 1], *CLOSING)


def known(order: Order, rules: Rules) -> bool:
    """The order names only stores and cards `rules` has: one a player on those rules could have set."""
    stores, cards = {s.id for s in rules.stores}, {c.id for c in rules.cards}
    when = order.when
    if isinstance(when, (AtLeast, AtMost)) and isinstance(when.subject, StoreValue) and when.subject.store not in stores:
        return False
    return not (isinstance(order.then, TapCard) and order.then.card not in cards)


def as_then(verb: Verb, rules: Rules) -> Verb | None:
    """The verb as a player on `rules` made it: a rule on content `rules` lacks (day nine's chores, shown inside day
    eight's span) was never set, and an offer it lacks (day nine's first ask, the same) never answered: None. Every
    other verb is applied as it was."""
    if isinstance(verb, AnswerOffer) and verb.offer not in {o.id for o in rules.offers}:
        return None
    return SetOrders(tuple(o for o in verb.orders if known(o, rules))) if isinstance(verb, SetOrders) else verb


@dataclass(frozen=True)
class Replay:
    save: Save
    """The save after the decisions, advanced to the end."""
    skipped: tuple[tuple[int, CardId], ...]
    """The player taps the old rules refuse, as (time, card): skipped, as an old-build player's refused tap changes nothing."""


def replayed(decisions: Sequence[tuple[int, object, Verb]], until: int, rules: Rules, start: Save | None = None) -> Replay:
    """The decisions after `start` (from the start when None) applied at their times under `rules` (as_then), then
    advanced to `until`. A tap `rules` refuse at its time (an order of theirs took the lane a moment before the full
    rules' did) is skipped and returned in `skipped`; one that cuts in on the hands' task is taken, as the player's is."""
    s = new_save(rules) if start is None else start
    skipped: list[tuple[int, CardId]] = []
    for at, _, verb in decisions:
        if at > until:
            break
        if start is not None and at <= start.time:
            continue
        if (then := as_then(verb, rules)) is not None:
            s = advance(s, rules, at)
            if isinstance(then, TapCard) and not tappable(cut_in(s, rules) if cuts_in(s, rules, then.card) else s, rules, then.card):
                skipped.append((at, then.card))
                continue
            s = decide(s, rules, at, then)
    return Replay(advance(s, rules, until), tuple(skipped))


def loaded_on(before: Save, old: Rules) -> Rebased:
    """`before`, written under `old`, rebased onto today's rules and played on."""
    loaded = rebase(encode(before, old), rules3())
    return Rebased(before, loaded, advance(loaded, rules3(), loaded.time + PLAYED_ON_S))


def fired(save: Save, rules: Rules, trigger: str) -> bool:
    return dict(zip((t.id for t in rules.triggers), save.fired))[TriggerId(trigger)]


def end_of(chapter: str) -> Callable[[DayTwoPlayer], int]:
    """The end of the visit `chapter`'s last beat is seen in, on a play."""
    def end(p: DayTwoPlayer) -> int:
        return v1.exit_save(p, CHAPTERS[chapter]).time
    return end


@cache
def old_rules(chapter: str) -> Rules:
    """The rules through `chapter`: the shipped chapters without the ones after it, its last day file the last of them."""
    return build_rules(load_opening(OPENING, through(day(keys.DAY_FILES[chapter][-1]))))


ENDS: dict[str, Callable[[DayTwoPlayer], int]] = {c: end_of(c) for c in routes.CHAPTERS[:-1]}
OLD: dict[str, Callable[[], Rules]] = {c: partial(old_rules, c) for c in routes.CHAPTERS[:-1]}
"""Each saved chapter's end and the rules its save is written under: the shipped chapters without the ones after it."""
rules8, rules9, rules11, rules12, rules15, rules16, rules18, rules19 = (OLD[c] for c in (
    "eight", "nine", "eleven", "twelve", "fifteen", "sixteen", "eighteen", "nineteen"))
rules22, rules23, rules25, rules27, rules29, rules30, rules31, rules33 = (OLD[c] for c in (
    "twentytwo", "twentythree", "twentyfive", "twentyseven", "twentynine", "thirty", "thirtyone", "thirtythree"))
rules36, rules37, rules38, rules39, rules43 = (OLD[c] for c in ("thirtysix", "thirtyseven", "thirtyeight", "thirtynine", "fortythree"))
"""The old rules by the names their chapters' tests were written with; a later chapter's tests call old_rules."""
_order = [c for c in keys.ORDER if c in OLD]
CHECKPOINT: dict[str, str | None] = dict(zip(_order, [None, *_order]))
"""The saved chapter at whose end each chapter's replay starts: the one before it, None for the first."""


def checkpoint(chapter: str, p: DayTwoPlayer) -> Save | None:
    """`p`'s own save, under its rules, at the end of the chapter's CHECKPOINT (the exit of that visit); None for the
    first chapter."""
    prev = CHECKPOINT[chapter]
    if prev is None:
        return None
    at = ENDS[prev](p)
    found = [v.exit for v in p.visits if v.exit is not None and v.exit.time == at]
    assert len(found) == 1, (chapter, prev, at, len(found))
    return found[0]


def inputs(p: DayTwoPlayer, end: int, start: str | None) -> str:
    """What written() reads besides the old rules, whose digest the written save's envelope carries: the checkpoint's
    save as encoded under `p`'s rules (`start`, None from the start), `p`'s decisions to `end`, and the source of the
    engine (which imports nothing but itself) and of the replay's own functions."""
    code = sha256(ends.engine_digest().encode())
    for fn in (replayed, as_then, known, checkpoint, written):
        code.update(keys.python_form(getsource(fn)).encode())
    log: list[Json] = [[at, verb_to_json(verb)] for at, _, verb in p.decisions if at <= end]
    begun = None if start is None else sha256(start.encode()).hexdigest()
    return sha256(canonical({"until": end, "decisions": log, "code": code.hexdigest(), "from": begun}).encode()).hexdigest()


def todays_inputs(chapter: str, p: DayTwoPlayer) -> str:
    """inputs() of the chapter's save written from `p` today."""
    at = checkpoint(chapter, p)
    return inputs(p, ENDS[chapter](p), None if at is None else encode(at, p.rules))


def written(chapter: str, p: DayTwoPlayer) -> ends.SavedRebased:
    """`p`'s save at the chapter's end under its old rules, as tools/chapter_saves.py saves it: `p`'s save at the
    checkpoint rebased onto the old rules (what they lack dropped), then `p`'s decisions after it replayed under them."""
    end, old, at = ENDS[chapter](p), OLD[chapter](), checkpoint(chapter, p)
    text = None if at is None else encode(at, p.rules)
    start = None if text is None else rebase(text, old)
    replay = replayed(p.decisions, end, old, start)
    for at, card in replay.skipped:
        print(f"event=rebased.skipped chapter={chapter} card={card} t={at}", flush=True)
    print(f"event=rebased.replayed chapter={chapter} skipped={len(replay.skipped)}", flush=True)
    return ends.SavedRebased(inputs(p, end, text), encode(replay.save, old))


def from_saved(chapter: str) -> Rebased:
    """The chapter's saved save (ends.py), decoded under its old rules, rebased onto today's and played on; where none
    is saved, the save written from typical's play from the start."""
    old = OLD[chapter]()
    if not ends.available(chapter):
        return loaded_on(decode(written(chapter, played(chapter, "typical")).text, old), old)
    try:
        before = decode(ends.rebased_text(chapter).text, old)
    except StateFormatError as e:
        raise AssertionError(f"the saved save at {chapter}'s end is stale ({e}): {ends.REWRITE}") from e
    return loaded_on(before, old)
