"""Next's rows, which of them has the hands, and which could (SC22)."""
from dataclasses import replace

from ....design.ids import PLAYER
from ....economy.answered import rules_turn
from ....economy.cardlife import one_round, same_stay
from ....economy.cards import all_day
from ....economy.hands.claims import claim_of, going
from ....economy.hands.heads import before_next, next_takes
from ....economy.hands.line_runs import has_hands, length, running
from ....economy.hands.mixes import controlling, runs
from ....economy.placing.party_waits import waits_for_press
from ....economy.loads.lying import by_load
from ....economy.settling.finishing import first_picked, next_ruled, ruled_card
from ....economy.settling.free import kept_from
from ....economy.state import Day, Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap, SkillAt
from ....engine.core.units import RATE_SCALE
from ...work import QueueRow, QueueView
from ..desk import Desk
from ..head.over import run_left
from ..picked import held_off, lacking_of, mix_row
from ..tasks.hours import hours_row
from ..tasks.loaded import load_left


def queue(d: Desk) -> QueueView:
    """The player made each entry, so all are shown, on screen or not. Only what the catalogue no longer has is left out: a sent list
    replaces the whole one."""
    entries = d.save.economy.orders.queue
    kept = [n for n, entry in enumerate(entries) if _has(d, entry)]
    on, taken = _on(d), all_day(d.at.town)
    rows = tuple(QueueRow(e, all_day=True) if n == on and isinstance(e, QueuedTap) and e.card in taken else _row(d, e) for n, e in ((n, entries[n]) for n in kept))
    economy = d.at.town.economy
    first = None if going(economy) or rules_turn(economy) else first_picked(d.at.town)
    ahead = next((n for n in kept if entries[n] is first and n != on), None)
    head = _before_under(d)
    before = next((n for n in kept if entries[n] is head), None)
    return QueueView(rows, kept.index(on) if on in kept else None, controlling(d.at.town) is not None, None if ahead is None else kept.index(ahead),
                     None if before is None else kept.index(before))


def _before_under(d: Desk) -> Queued | None:
    """The entry of Next that the rules under it wait for. A tap that waits before the rules is none of Next's own."""
    economy = d.at.town.economy
    if not economy.days.get(PLAYER, Day(None)).under or not next_takes(d.at.town):
        return None
    own = tuple(e for e in economy.orders.queue if not (isinstance(e, QueuedTap | QueuedRun) and e.before_rules))
    return controlling(replace(d.at.town, economy=replace(economy, orders=replace(economy.orders, queue=own))))


def _row(d: Desk, entry: Queued) -> QueueRow:
    """What it lacks is what its card prints, and nothing for one that has the hands (672)."""
    if isinstance(entry, QueuedMix):
        return mix_row(d.at.town, entry)
    if isinstance(entry, QueuedHours):
        return hours_row(d, entry)
    town, card = d.at.town, d.catalogue.cards[entry.card]
    bar, ahead = (length(town, entry) // RATE_SCALE, run_left(d, entry)) if isinstance(entry, QueuedRun) else (0, None)
    if isinstance(entry, QueuedRun) and has_hands(town.economy, card.id) and not entry.before_rules:
        return QueueRow(entry, bar, ahead)
    if isinstance(entry, QueuedTap) and by_load(card):
        ahead = load_left(d, card, entry)
        if entry.began is not None or ahead is not None:
            return QueueRow(entry, left_s=ahead)
    lacks = lacking_of(town, card)
    after = ruled_card(town.economy) or next_ruled(town) if entry.before_rules and not going(town.economy) else None
    flag = held_off(town, card)
    kept = () if lacks or flag or has_hands(town.economy, card.id) else kept_from(town, entry)
    ready = not lacks and not kept and waits_for_press(town, card)
    then = same_stay.stay(town) if card.street and isinstance(entry, QueuedTap) else None
    return QueueRow(entry, bar, ahead, lacks, one_round.laid(town, card), kept, flag, ready=ready, after=after, stay=then[1:] if then and then[0] == card.id else None)


def _has(d: Desk, entry: Queued) -> bool:
    if isinstance(entry, QueuedHours):
        return claim_of(d.at.town.economy, entry) is not None
    if not isinstance(entry, QueuedMix):
        return entry.card in d.catalogue.cards
    if isinstance(entry.until, SkillAt):
        return f"skill:{entry.until.skill}" in d.words.own
    return entry.until.store in d.catalogue.stores


def _on(d: Desk) -> int | None:
    """A run or a step of an answer's hours that has the hands, or the entry of the card that has the whole day, or else the entry that controls: a mix that no tap or
    rule is over, or a card that hands are on."""
    if (now := running(d.at.town.economy)) is not None:
        return now[0]
    if hours := going(d.at.town.economy):
        return d.at.town.economy.orders.queue.index(hours)
    if taken := all_day(d.at.town):
        return next((n for n, entry in enumerate(d.at.town.economy.orders.queue) if isinstance(entry, QueuedTap) and entry.card in taken), None)
    head = controlling(d.at.town)
    if isinstance(head, QueuedMix) and not _ruled(d) or isinstance(head, QueuedTap) and not head.before_rules and d.at.table.hands.get(head.card):
        return d.at.town.economy.orders.queue.index(head)
    return None


def _ruled(d: Desk) -> bool:
    """A tap or a rule of the player's day is over the head of the queue: without them the head's mix is what runs."""
    economy = d.at.town.economy
    day = economy.days.get(PLAYER, Day(None))
    bare = replace(economy, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: replace(before_next(d.at.town, day), active=None)})
    now = runs(replace(d.at.town, economy=bare), PLAYER)
    return now.mix is not None or now.card is not None
