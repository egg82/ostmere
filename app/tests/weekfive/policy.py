"""What a route does in week five's four chapters, as data a chapter fills in when it lands (docs/design/weeks/week-five-plan.md,
item 9): a `Week` names one chapter's story ids and the ids each policy acts on, and `later` plays it on from the chapter
before as week four's `weekfour.py` does, by the same `Later` the moves read (daythree/play/moves.py). The policies:

- chip rules written at a chip's first showing, for a route that takes rules and none for a lazy one;
- the filling card and the week's second trip in the mix at a route's share, a route not named following typical;
- the cast notable's town card in the mix at a route's share once its role is cast, 0 keeping it off the line, and a
  role's card given back (no share) while the page names it draining a store a card the route's rules tap keeps running
  out of (runsout.py);
- a two-answer offer answered by route, typical the yes and sharp the other, so both paths are measured;
- both builds' order cards, the arrival offers by the kind's rule where the route set one, the asks;
- the glowing steps tapped the moment they are ready, or queued When ready;
- the new input store made by a route's choice (a keep for the routes named).

Ids come from the chapter (CLAUDE.md, "Never spoil the owner"). A chapter's moves file registers `later`'s result in
tests/weektwo/routes.py DAYS and keys.py MOVES as the earlier weeks' do; nothing here is read by a play until it does."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace

from ashfall_app.engine import BP, AnswerId, CardId, CardShare, ChipId, Mix, OfferId, Order, Rules, Save, SaveMix, Unlock, View
from ashfall_app.engine.mixes.mixes import flatten_shares
from ashfall_app.engine.mixes.mixruns import running_town_mix
from tests.daythree.play import moves
from tests.daythree.play.chapter import ChipRule, Keep, Later, Offer, Share, fired_ids
from tests.dayone.player.policy import Move
from tests.dayone.player.sinks import SINKS, Chapter, Trip
from tests.weekfive import runsout
from tests.weekfive.reads import cast_lane
from tests.rules.play.edits import as_edited
from tests.weektwo.policy import sole_lanes

TYPICAL = "typical"


def lazy(route: str) -> bool:
    """A route that neither mixes a trip nor queues a comfort (dayone/player/sinks.py SINKS): it writes no rule of its own."""
    knobs = SINKS.get(route, SINKS[TYPICAL])
    return not (knobs.mix_trips or knobs.queue_comforts)


def by_route[T](table: Mapping[str, T], route: str) -> T:
    """The route's entry, or typical's when the route is not named."""
    return table[route] if route in table else table[TYPICAL]


@dataclass(frozen=True)
class RouteShare:
    """A card in the active mix at a share set by route (basis points of the hands' time), from the visit it is shown in."""

    card: CardId
    bp: Mapping[str, int]
    until: Callable[[Save], bool] | None = None
    """Once this holds the card leaves the mix (a finite pool spent), as chapter.Share.until."""


@dataclass(frozen=True)
class CastCard:
    """A town card on the cast lane of `role`, `pattern` as the content writes its id with {lane}, in the mix at a share
    set by route once the cast has happened; a share of 0 keeps it off the line. With `lanes`, the card is held instead
    on the lane named by route from the visit it shows, before the role is cast (the counts a cast reads), and kept at no
    share on the other lanes `lanes` names, where a join may have put it, so the count leads on the route's lane. With
    `line`, the card waits after the cast until a fired trigger's outcome holds that line key, the line naming the role:
    the player puts the person to the role when the story names them (api/contract/town/casting.txt, "The pick")."""

    role: str
    pattern: str
    bp: Mapping[str, int]
    lanes: Mapping[str, str] = field(default_factory=dict[str, str])
    line: str | None = None

    def card_on(self, lane: str) -> CardId:
        return CardId(self.pattern.replace("{lane}", lane))

    def off(self, held: str, sole: frozenset[str]) -> frozenset[CardId]:
        """The card on every lane `lanes` names but `held` and those in `sole` (sole_lanes), whose person works one card
        whole: kept at no share, the engine would give it their whole time back after every save."""
        return frozenset(self.card_on(lane) for lane in self.lanes.values() if lane != held and lane not in sole)


@dataclass(frozen=True)
class TwoAnswer:
    """An offer with two answers, answered in the visit it shows: typical's, and the others' by route (sharp's the other)."""

    offer: OfferId
    answers: Mapping[str, AnswerId]


@dataclass(frozen=True)
class Week:
    """One chapter's route-facing ids; every field but the story ids is empty until the chapter has it."""

    start: str
    stop: str
    landed: Callable[[Save, Rules], set[str]]
    news: tuple[str, ...]
    chips: tuple[ChipRule, ...] = ()
    shares: tuple[RouteShare, ...] = ()
    casts: tuple[CastCard, ...] = ()
    two_answers: tuple[TwoAnswer, ...] = ()
    order_cards: tuple[tuple[Unlock, Order] | Offer, ...] = ()
    arrivals: tuple[tuple[OfferId, AnswerId], ...] = ()
    asks: tuple[tuple[OfferId, AnswerId], ...] = ()
    trips: tuple[Trip, ...] = ()
    steps: tuple[CardId, ...] = ()
    queued: tuple[CardId, ...] = ()
    keeps: tuple[tuple[Keep, frozenset[str]], ...] = ()
    """The input store's keep and the routes that make it; a route not named never does."""


def held_lane(c: CastCard, save: Save, rules: Rules, route: str) -> str | None:
    """The lane `c` is held on: the route's from `lanes`, else the lane its role was cast on (None before the cast, and
    before its `line` has fired)."""
    if c.lanes:
        return by_route(c.lanes, route)
    if c.line is not None and not _line_fired(save, rules, c.line):
        return None
    return cast_lane(save, rules, c.role)


def _line_fired(save: Save, rules: Rules, line: str) -> bool:
    fired = fired_ids(save, rules)
    return any(line in t.outcome.lines for t in rules.triggers if t.id in fired)


def cast_move(casts: tuple[CastCard, ...], route: str) -> Callable[[View, Save, Rules], Move | None]:
    """The first cast card not yet in the mix, put in at the route's share once its role is cast. A card on the hands goes
    in the hands' mix (chapter.Share's move); one on a person's lane in the running town mix, at that share of the
    person's own time, their other shares scaled to leave it (engine design/mixes/towns-mix.txt, "Town share")."""
    def move(v: View, save: Save, rules: Rules) -> Move | None:
        shown, sole = {c.card for c in v.cards}, sole_lanes(v)
        for c in casts:
            lane, bp = held_lane(c, save, rules, route), by_route(c.bp, route)
            if lane is not None and gives_back(v, save, rules, c.card_on(lane), town_card_share(save, rules, c.card_on(lane))):
                if (found := town_off(save, rules, frozenset({c.card_on(lane)}))) is not None:
                    return found
                continue
            if lane is not None and (found := town_off(save, rules, c.off(lane, sole))) is not None:
                return found
            if lane is None or bp <= 0 or c.card_on(lane) not in shown:
                continue
            card = c.card_on(lane)
            if str(next(x.lane for x in rules.cards if x.id == card)) == "hands":
                if (found := moves.share(v, save, replace(_BARE, shares=(Share(card, bp),)))) is not None:
                    return found
            elif (found := town_share(save, rules, card, lane, bp)) is not None:
                return found
        return None
    return move


def gives_back(v: View, save: Save, rules: Rules, card: CardId, share: int | None) -> bool:
    """The route keeps its cast card `card`, at `share` in the town mix (None: not in it), at no share: a role's card it
    took up that the page names starving a card its rules tap, or one it gave back while that card still waits
    (runsout.py)."""
    if share is None or not runsout.is_role_card(rules, card):
        return False
    return runsout.held_back(v, save, card) if share == 0 else runsout.starves(v, save, rules, card)


def town_card_share(save: Save, rules: Rules, card: CardId) -> int | None:
    """`card`'s share in the running town mix as the page's editor shows it; None when it is not there."""
    mix = running_town_mix(save, rules)
    flat = () if mix is None else as_edited(save, rules, flatten_shares(save.mixes, mix.id))
    return next((s.share_bp for s in flat if s.card == card), None)


def town_share(save: Save, rules: Rules, card: CardId, lane: str, bp: int) -> Move | None:
    """The running town mix saved again, flattened, with `card` at `bp` of `lane`'s time and the lane's other shares scaled
    to leave it; None when there is no running town mix or it already holds the card."""
    mix = running_town_mix(save, rules)
    if mix is None:
        return None
    flat = as_edited(save, rules, flatten_shares(save.mixes, mix.id))
    if any(s.card == card for s in flat):
        return None
    return "decision", (SaveMix(with_share(Mix(mix.id, flat), rules, card, lane, bp)),)


def town_off(save: Save, rules: Rules, off: frozenset[CardId]) -> Move | None:
    """The running town mix saved again, flattened, with each card of `off` at no share; None when there is no running
    town mix or none of them has a share in it."""
    mix = running_town_mix(save, rules)
    if mix is None:
        return None
    flat = as_edited(save, rules, flatten_shares(save.mixes, mix.id))
    if not any(s.card in off and s.share_bp > 0 for s in flat):
        return None
    return "decision", (SaveMix(without(Mix(mix.id, flat), off)),)


def without(mix: Mix, off: frozenset[CardId]) -> Mix:
    """`mix` with each card of `off` at no share; `mix` itself when none has one."""
    if not any(isinstance(c, CardShare) and c.card in off and c.share_bp > 0 for c in mix.components):
        return mix
    return replace(mix, components=tuple(CardShare(c.card, 0) if isinstance(c, CardShare) and c.card in off else c
                                         for c in mix.components))


def with_share(mix: Mix, rules: Rules, card: CardId, lane: str, bp: int) -> Mix:
    """`mix` (flat card shares) with `card` at `bp` of `lane`'s time, the lane's other shares scaled to leave it; `mix`
    itself when it already holds the card at `bp` within the lane's time, so keeping a card on never scales its lane
    twice."""
    on_lane = {x.id for x in rules.cards if str(x.lane) == lane}
    shares = [c for c in mix.components if isinstance(c, CardShare)]
    if CardShare(card, bp) in shares and sum(c.share_bp for c in shares if c.card in on_lane) <= BP:
        return mix
    kept = [c for c in shares if c.card != card]
    scaled = tuple(CardShare(c.card, c.share_bp * (BP - bp) // BP) if c.card in on_lane else c for c in kept)
    return Mix(mix.id, (*scaled, CardShare(card, bp)))


def keep_casts(prev: Callable[[View, Save, Rules], Move | None] | None, casts: tuple[CastCard, ...],
               route: str) -> Callable[[View, Save, Rules], Move | None]:
    """The earlier weeks' moves with the cast cards kept on: a town mix those moves save again (the week-two splits set a
    lane's shares whole) keeps each cast card at its share, and a save that would change nothing else is no move, so the
    split and the cast card never undo each other. A cast card its person works whole (sole_lanes) is left as it stands.
    Then the cast move itself."""
    def move(v: View, save: Save, rules: Rules) -> Move | None:
        found = prev(v, save, rules) if prev is not None else None
        if found is not None:
            kind, verbs = found
            sole = sole_lanes(v)
            kept = tuple(SaveMix(_casts_on(x.mix, v, save, rules, casts, route, sole)) if isinstance(x, SaveMix) else x
                         for x in verbs)
            if any(not isinstance(x, SaveMix) or not _saved(x.mix, save) for x in kept):
                return kind, kept
        return cast_move(casts, route)(v, save, rules)
    return move


def _saved(mix: Mix, save: Save) -> bool:
    """`mix` is saved already: the same shares, in whatever order (the player sees the same mix and saves nothing)."""
    return any(m.id == mix.id and m.layer == mix.layer and set(m.components) == set(mix.components) for m in save.mixes)


def _casts_on(mix: Mix, v: View, save: Save, rules: Rules, casts: tuple[CastCard, ...], route: str,
              sole: frozenset[str]) -> Mix:
    if not str(mix.id).startswith("town:"):
        return mix
    saved = as_edited(save, rules, tuple(x for m in save.mixes if m.id == mix.id for x in m.components if isinstance(x, CardShare)))
    for c in casts:
        lane, bp = held_lane(c, save, rules, route), by_route(c.bp, route)
        share = None if lane is None else next((x.share_bp for x in saved if x.card == c.card_on(lane)), None)
        if lane is not None and gives_back(v, save, rules, c.card_on(lane), share):
            mix = without(mix, frozenset({c.card_on(lane)}))
        elif lane is not None and lane not in sole and bp > 0 and share is not None:
            mix = with_share(mix, rules, c.card_on(lane), lane, bp)
        if lane is not None:
            mix = without(mix, c.off(lane, sole))
    return mix


def _no_story(save: Save, rules: Rules) -> set[str]:
    return set()


_BARE = Later(start="", stop="", sinks=Chapter(), steps=(), order_cards=(), keeps=(), landed=_no_story, news=())
"""A chapter that does nothing, the base a share is read through."""


def first_move(*each: Callable[[View, Save, Rules], Move | None] | None) -> Callable[[View, Save, Rules], Move | None]:
    """The first of `each` that has a move: the chapters' own moves, the earlier week's before this one's."""
    found = [f for f in each if f is not None]
    def move(v: View, save: Save, rules: Rules) -> Move | None:
        return next((m for f in found if (m := f(v, save, rules)) is not None), None)
    return move


def later(prev: Later, week: Week, route: str) -> Later:
    """`week` as `route` plays it, on from `prev`'s sinks, rules, shares and moves, which it keeps."""
    answers = [(t.offer, by_route(t.answers, route)) for t in week.two_answers]
    return replace(
        prev, start=week.start, stop=week.stop, landed=week.landed, news=week.news,
        sinks=Chapter(trips=(*prev.sinks.trips, *week.trips), comforts=prev.sinks.comforts,
                      arrivals=(*prev.sinks.arrivals, *week.arrivals), first=prev.sinks.first),
        steps=week.steps, queued=week.queued,
        order_cards=(*prev.order_cards, *week.order_cards),
        keeps=(*prev.keeps, *(k for k, routes in week.keeps if route in routes)),
        answers=(*prev.answers, *answers, *week.asks),
        shares=(*prev.shares, *(Share(s.card, bp, s.until) for s in week.shares if (bp := by_route(s.bp, route)) > 0)),
        chip_rules=(*prev.chip_rules, *(() if lazy(route) else week.chips)),
        own=keep_casts(prev.own, week.casts, route) if week.casts else prev.own)


def chip_cure(chip: str, cure: str) -> ChipRule:
    return ChipRule(ChipId(chip), CardId(cure))
