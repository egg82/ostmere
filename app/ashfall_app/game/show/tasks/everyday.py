"""The everyday jobs, which stay on the work page after the opening as one block (SC24)."""
from dataclasses import replace

from ....design.cards import Card
from ....design.catalogue import Catalogue
from ....economy.cards import state_of
from ....economy.changes import show
from ....economy.hands.mixes import places_taken
from ....economy.hands.times import WORKED
from ....economy.stages import mixable, of_every_day as of_every_day
from ....economy.state import CardShare, Economy, QueuedRun, QueuedTap, TapRule
from ....engine.core.ids import CardId
from ...actions import Action, NewTownMix, SaveMix, SaveOwn, Send, SetQueue, SetRules, StartShare
from ...known import Seam
from ...page import Page
from ...save import Save
from ..desk import Desk, desk


def everyday(d: Desk) -> tuple[CardId, ...]:
    """The block, in its order: by when each was first shown, those shown together as the sheets have them, and one that nothing has
    shown yet after all that were. One that took another's place goes by the first of them all (SC24). None in the opening."""
    if d.first_day:
        return ()
    there = [card for card in d.cards if of_every_day(card) and (_alone(card) or mixable(state_of(d.save.economy, card.id), card))]
    taken, sheets = places_taken(d.at.town), {card: n for n, card in enumerate(d.catalogue.cards)}

    def place(card: CardId) -> tuple[bool, int, int]:
        had = ((state_of(d.save.economy, c).first_shown, sheets[c]) for c in (card, *taken.get(card, ())))
        return min((when is None, when or 0, n) for when, n in had)

    return tuple(sorted((card.id for card in there), key=place))


def _alone(card: Card) -> bool:
    """It works by itself, so no mix takes it."""
    return card.standing is not None and bool(card.standing.by_itself)


def jobs_shown(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """With when each job of the block was first on the page, which its order goes by."""
    return replace(save, economy=show(save.economy, everyday(desk(save, catalogue, seam))))


def unused(d: Desk, block: tuple[CardId, ...]) -> frozenset[CardId]:
    """Those of the block that are still new (SC24). One that took another's place was used if that one was."""
    used, taken = d.real.page.looked.used, places_taken(d.at.town)
    return frozenset(card for card in block if used.isdisjoint((card, *taken.get(card, ()))))


def with_used(page: Page, cards: frozenset[CardId]) -> Page:
    return replace(page, looked=replace(page.looked, used=page.looked.used | cards))


def had_used(save: Save, catalogue: Catalogue) -> Save:
    """Once, for a save from before what was used was kept: what was done by hand or stands in a mix, Next or a rule."""
    if save.page.had_used:
        return save
    return replace(save, page=replace(with_used(save.page, _standing(save.economy, catalogue)), had_used=True))


def _standing(economy: Economy, catalogue: Catalogue) -> frozenset[CardId]:
    cards = {part.card for mix in economy.mixes for part in mix.parts if isinstance(part, CardShare)}
    cards |= {entry.card for entry in economy.orders.queue if isinstance(entry, QueuedTap | QueuedRun)}
    cards |= {rule.card for day in economy.days.values() for rule in day.rules if isinstance(rule, TapRule)}
    cards |= {day.tap for day in economy.days.values() if day.tap}
    cards |= {CardId(name.removeprefix(WORKED).split(":")[0]) for name, n in economy.tallies.items() if name.startswith(WORKED) and n}
    # a job that goes on is done by hand in the tallies alone: its stage says nothing of the player
    cards |= {card for card, state in economy.cards.items() if (state.begun or state.tapped) and (job := catalogue.cards.get(card)) and not job.standing}
    return frozenset(cards)


def named(action: Action) -> frozenset[CardId]:
    """The jobs that this action of the player's taps or puts in a mix, Next or a rule."""
    match action:
        case Send(card=card):
            return frozenset({card})
        case SaveMix(parts=parts) | StartShare(parts=parts) | SaveOwn(parts=parts) | NewTownMix(parts=parts):
            return frozenset(part.card for part in parts if isinstance(part, CardShare))
        case SetQueue(queue=queue):
            return frozenset(entry.card for entry in queue if isinstance(entry, QueuedTap | QueuedRun))
        case SetRules(rules=rules):
            return frozenset(rule.card for rule in rules if isinstance(rule, TapRule))
        case _:
            return frozenset()
