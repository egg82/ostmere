"""A job that the player's running mix has no share of takes one and starts (765). It is made of what saves a mix, what runs one
and what starts a job, each refusing as it does alone, and nothing is kept unless all of it is done. A key on an everyday job (769) is the
same with nothing to start: its share may be any, none included."""
from collections.abc import Callable
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.evaluate import first
from ...design.ids import OPENING, PLAYER, CrewId, PersonId
from ...economy.cards import asks, is_open, left_out, state_of
from ...economy.hands.first_shares import others_mixes
from ...economy.hands.by_share import share_set
from ...economy.hands.mixes import has_share, runs
from ...economy.hands.people import anothers, day_key, jobs_of_crews
from ...economy.limits.floors import spare
from ...economy.stages import between, mixable, needs_met, own_days, started_once, takes_hands, taps, under_way
from ...economy.state import CardShare, CardState, Day, Economy, Mix, QueuedMix, TapRule
from ...economy.stores import Town
from ...engine.core.ids import MixId, StoreId
from ..actions import Action, NameTownMix, NewTownMix, PlacePeople, Refusal, RunMix, SaveMix, SaveOwn, Send, SetRules, StartShare, Why
from ..answers import Given
from ..joint import facts_of
from ..known import Seam
from ..save import Save
from ..show.desk import desk
from ..show.tasks.everyday import everyday
from .asked import has, here, room_for

type Do = Callable[[Save, Catalogue, Action, Seam], Given | Refusal]


def asks_share(town: Town, card: Card) -> bool:
    """A job after the opening that the player's running mix would work and has no share of (765): begun already, waiting for a
    tap, or tapped while short of a store and not begun. One that runs at its share has no tap, and asks wherever the player could begin it (1263).
    Not one whose people are picked, a crew's, one with no work in it or a line."""
    picked = isinstance(card.doer, ByParty) and not card.at_share
    if card.stretch == OPENING or picked or card.standing is not None or own_days(card, town.facts) or not first(card.work_hh, town.facts.holds):
        return False
    state = state_of(town.economy, card.id)
    if not mixable(state, card) or (share_set(town, card.id) if card.at_share else has_share(_untapped(town, card), PLAYER, card.id)):
        return False
    if card.id in anothers(town) or any(card.id in jobs for jobs in jobs_of_crews(town)[0].values()):
        return False
    return under_way(state) or (_begins(town, card, state) if card.at_share else taps(card, town.facts)) and between(state, card) and is_open(town, card)


def _begins(town: Town, card: Card, state: CardState) -> bool:
    """A share would start its next stage, the stores aside."""
    return needs_met(state, card, town.facts) and not left_out(town, card, (PLAYER,))


def _untapped(town: Town, card: Card) -> Town:
    """As if no tap had the hands on it: a share of the mix is what goes on once the stage is done."""
    day = town.economy.days.get(PLAYER, Day(None))
    return town if day.tap != card.id else replace(town, economy=replace(town.economy, days={**town.economy.days, PLAYER: replace(day, tap=None)}))


def tapped_short(state: CardState) -> bool:
    """Tapped and not begun: it starts by itself once the stores can pay, so a share asks nothing of them now."""
    return state.tapped and not under_way(state)


def later_stage(card: Card, state: CardState) -> bool:
    """A job with stages that one tap started, past its first: it waits for the stores as at its first (869)."""
    return started_once(card) and state.stage > 0


def short_of(town: Town, card: Card) -> tuple[tuple[StoreId, int], ...]:
    """What a job that isn't begun still asks of each store that can't give it now. None for one that a tap has asked for, but at a later
    stage."""
    state = state_of(town.economy, card.id)
    if under_way(state) or state.tapped and not later_stage(card, state):
        return ()
    rest = ((store, n - state.pile.get(store, 0)) for store, n in asks(town, card, None).items())
    return tuple((store, n) for store, n in rest if n > spare(town, store, card))


def _takes(economy: Economy, running: MixId | None, mix: MixId) -> bool:
    """The running mix takes the share. Where somebody else runs it too a new one does, a copy, and theirs stays as it is (773)."""
    theirs = others_mixes(economy)
    if running in theirs:
        return all(m.id != mix for m in economy.mixes)
    return running in (None, mix) and mix not in theirs


def _copied(save: Save, running: MixId | None, mix: MixId) -> Save:
    """A copy starts as the running mix is, so that saving it may keep every card that one has."""
    had = next((m for m in save.economy.mixes if m.id == running), None)
    if had is None or running == mix:
        return save
    return replace(save, economy=replace(save.economy, mixes=(*save.economy.mixes, Mix(mix, "", had.parts))))


def _queued(save: Save, was: MixId | None, mix: MixId) -> Save:
    """What is Next for the shared mix is Next for the player's copy of it (773)."""
    orders = save.economy.orders
    queue = tuple(replace(e, mix=mix) if isinstance(e, QueuedMix) and e.mix == was else e for e in orders.queue)
    return replace(save, economy=replace(save.economy, orders=replace(orders, queue=queue)))


def started(save: Save, catalogue: Catalogue, action: StartShare, seam: Seam, do: Do) -> Given | Refusal:
    town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
    card = catalogue.cards.get(action.card)
    running = runs(town, PLAYER).mix or save.economy.days.get(PLAYER, Day(None)).active
    every = action.card in everyday(desk(save, catalogue, seam))
    if card is None or not (every or asks_share(town, card)) or not _takes(save.economy, running, action.mix):
        return Refusal(Why.GONE)
    if not room_for(save.economy, action.mix):
        return Refusal(Why.BAD_SHAPE)
    if not every and not any(isinstance(p, CardShare) and p.card == card.id for p in action.parts):
        return Refusal(Why.BAD_SHAPE)
    if not every and (short := short_of(town, card)):
        return Refusal(Why.SHORT, short=short)
    day = save.economy.days.get(PLAYER, Day(None))
    steps: list[Action] = [SaveMix(action.mix, action.parts)]
    if running is None or running != action.mix and day.active == running:
        steps.append(RunMix(PLAYER, action.mix))
    rules = tuple(r if isinstance(r, TapRule) or r.mix != running else replace(r, mix=action.mix) for r in day.rules)
    if rules != day.rules:
        steps.append(SetRules(PLAYER, rules, len(day.under)))
    state = state_of(save.economy, card.id)
    if not every and not card.at_share and not under_way(state) and not state.tapped and not takes_hands(card, town.facts):   # its share starts that one, and leaves the hands
        steps.append(Send(card.id, ()))
    given = Given(_queued(_copied(save, running, action.mix), running, action.mix), ())
    return _each(given, catalogue, steps, seam, do)


def _each(given: Given, catalogue: Catalogue, steps: tuple[Action, ...] | list[Action], seam: Seam, do: Do) -> Given | Refusal:
    """One step after another, each refusing as it does alone: the first refusal is the answer and nothing is kept."""
    for step in steps:
        got = do(given.save, catalogue, step, seam)
        if isinstance(got, Refusal):
            return got
        given = replace(got, lines=(*given.lines, *got.lines))
    return given


def new_town(save: Save, catalogue: Catalogue, action: NewTownMix, seam: Seam, do: Do) -> Given | Refusal:
    """The person goes to a new town mix, which gets a mix of these parts and runs it (974)."""
    if has(seam.town(save.economy, catalogue, facts_of(save, catalogue, seam)), action.mix):
        return Refusal(Why.GONE)
    placed = do(save, catalogue, PlacePeople((action.who,), None), seam)
    if isinstance(placed, Refusal):
        return placed
    made = placed.save.economy.town_mixes.rows[-1].id
    steps: list[Action] = [SaveMix(action.mix, action.parts), RunMix(PersonId(made), action.mix)]
    if action.name:
        steps.append(NameTownMix(made, action.name))
    return _each(placed, catalogue, steps, seam, do)


def saved_own(save: Save, catalogue: Catalogue, action: SaveOwn, seam: Seam, do: Do) -> Given | Refusal:
    """"Only for you" (773): the mix as sent is a copy that this day has and has on. Nobody else's mix or day is touched."""
    town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
    if not has(town, action.shared) or has(town, action.mix) or not here(town, action.who):
        return Refusal(Why.GONE)
    if not room_for(save.economy, action.mix):
        return Refusal(Why.BAD_SHAPE)
    steps = (SaveMix(action.mix, action.parts, action.name), RunMix(action.who, action.mix))
    given = _each(Given(_copied(save, action.shared, action.mix), ()), catalogue, steps, seam, do)
    if isinstance(given, Refusal):
        return given
    who = day_key(town, action.who)
    ruled = _ruled(given.save, who, action.shared, action.mix)
    return replace(given, save=_queued(ruled, action.shared, action.mix) if who == PLAYER else ruled)


def _ruled(save: Save, who: PersonId | CrewId, was: MixId, mix: MixId) -> Save:
    """The day's rules that ran the shared mix run the copy. They are moved where they stand, so that what a store had set off stays on."""
    day = save.economy.days[who]
    rules = tuple(r if isinstance(r, TapRule) or r.mix != was else replace(r, mix=mix) for r in day.rules)
    return replace(save, economy=replace(save.economy, days={**save.economy.days, who: replace(day, rules=rules)}))
