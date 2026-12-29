"""Reading a view: what a press on a card sends, and which cards lead where. What can be done is the view's own word; the game's
refusal is the last one."""
from collections.abc import Iterator, Sequence

from ashfall_app.economy.state import Queued, QueuedRun, QueuedTap
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import value_at
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game import actions as a
from ashfall_app.game.screen import CardView, StoreView, View

Pick = CardView


def short(card: CardView) -> list[StoreId]:
    """The stores it says it lacks."""
    out = [k for k, have, need in card.inputs if have is not None and have < need and str(k) != "hours"]
    return list(dict.fromkeys([*out, *(store for store, _ in (card.lacks.short if card.lacks else ()))]))


def startable(card: CardView) -> bool:
    busy = card.lacks is not None and card.lacks.why is a.Why.BUSY and card.may_queue
    if card.theirs is not None or card.most or card.unmet_need or short(card):
        return False
    tap = card.one_tap is not None and card.one_tap.value == "start"
    if card.queue_as is None:
        return tap and card.lacks is None and card.ready_at is None and card.progress is None
    return not card.all_day and (card.lacks is None or busy) and (card.queue_as.value == "run" or card.may_queue or tap)


def offers(view: View) -> list[str]:
    return [str(x.card) for x in view.cards if startable(x)]


def rows(view: View) -> tuple[Queued, ...]:
    return tuple(r.entry for r in view.queue.rows)


def press(view: View, card: CardView) -> a.Action:
    """One press, as client/src/reset/work/run.ts startOf sends it."""
    if card.queue_as is None:
        return a.Send(card.card, ())
    if card.queue_as.value == "run":
        return a.SetQueue((QueuedRun(card.card), *rows(view)), True)
    if card.one_tap is not None and card.one_tap.value == "start":
        return a.Send(card.card, ())
    return a.SetQueue((*rows(view), QueuedTap(card.card)))


def goal_cards(view: View) -> list[CardView]:
    led = {str(b.id) for b in view.goal_links}
    out = [x for x in view.cards if str(x.card) in led] + [x for x in view.cards if x.group is not None and x.group.value == "goal"]
    out += [x for x in view.cards if x.stages is not None]
    return list({x.card: x for x in out}.values())


def makers(view: View, stores: Sequence[StoreId]) -> list[CardView]:
    made = {k for s in view.stores if s.store in stores for k in s.made_by}
    return [x for x in view.cards if x.card in made]


def toward(view: View, card: CardView, over: tuple[CardId, ...] = ()) -> Iterator[Pick]:
    """The card, or where it lacks a store what makes the store, as far down as it goes."""
    if card.card in over or len(over) > 3:
        return
    if startable(card):
        yield card
        return
    for store in short(card):
        for maker in makers(view, [store]):
            yield from toward(view, maker, (*over, card.card))


def level(view: View, store: StoreView) -> float | None:
    return None if store.now is None else value_at(store.now, max(store.now.start, view.at)) / QUANTITY_SCALE


def fullness(view: View, store: StoreView) -> float | None:
    held = level(view, store)
    return None if held is None or not store.cap else held / (store.cap / QUANTITY_SCALE)


def leads(view: View) -> list[Pick]:
    """For a need, what brings something the page doesn't have yet, for the goal."""
    by = {x.card: x for x in view.cards}
    out = [y for f in view.felt for i in f.helps if i in by for y in toward(view, by[i])]
    seen = {s.store for s in view.stores}
    out += [x for x in view.cards if startable(x) and any(k not in seen for k in (*x.gives, *(k for k, _ in x.makes)))]
    out += [y for x in goal_cards(view) for y in toward(view, x)]
    return list({x.card: x for x in out}.values())


def picks(view: View) -> list[Pick]:
    """What a player would take, best first: what leads somewhere, then for the store emptiest against its room."""
    out = leads(view)
    rated = [(f, s) for s in view.stores if not s.find and (f := fullness(view, s)) is not None and f < 0.999]
    out += [y for _, s in sorted(rated, key=lambda p: p[0]) for m in makers(view, [s.store]) for y in toward(view, m)]
    return list({x.card: x for x in out}.values())
