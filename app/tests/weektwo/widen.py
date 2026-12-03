"""A saved end loaded under rules that add ids (ends.py): every Save in it, played under rules without a later chapter's
ids, made the Save today's rules shape. A Save is aligned to its rules (an Event's sequence too): stores, skills and cards follow rules order, the
lanes HANDS then rules.lanes, the pauses runner order, and chips, chips_seen and fired are positional over rules.chips
and rules.triggers. Each id the old rules had keeps its state; each new one takes the state a new save gives it
(engine new_save: a store at its initial value, a skill at XP 0, a chip off and unseen, a trigger unfired, a lane free,
a card absent), at the Save's own time. That is the state a play under today's rules has wherever the new content has
not acted; where it acts inside an earlier span the saved end is not that play, which a full run with an empty cache
checks (keys.py). An id the old rules had and today's lack is no widening: the key should have moved, and the load
fails."""
from dataclasses import dataclass, fields, replace
from typing import Any

from ashfall_app.engine import Rules, Save
from ashfall_app.engine.cards.cards import LaneState
from ashfall_app.engine.core.index import index
from ashfall_app.engine.core.events import Event, EventKind
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.state import SkillState, StoreState


@dataclass(frozen=True)
class Shape:
    """The ids a Save under some rules is aligned to, in their order."""
    stores: tuple[str, ...]
    skills: tuple[str, ...]
    chips: tuple[str, ...]
    triggers: tuple[str, ...]
    lanes: tuple[str, ...]
    cards: tuple[str, ...]

    def as_json(self) -> dict[str, list[str]]:
        return {f.name: list(getattr(self, f.name)) for f in fields(self)}


def shape_of(rules: Rules) -> Shape:
    return Shape(tuple(s.id for s in rules.stores), tuple(s.id for s in rules.skills), tuple(c.id for c in rules.chips),
                 tuple(t.id for t in rules.triggers), tuple(str(x) for x in index(rules).lanes),
                 tuple(c.id for c in rules.cards))


def shape_from(found: Any) -> Shape:
    return Shape(**{f.name: tuple(str(x) for x in found[f.name]) for f in fields(Shape)})


class WidenError(ValueError):
    pass


def dropped(old: Shape, new: Shape) -> list[str]:
    """Each id `old` holds and `new` does not, as kind:id."""
    return [f"{f.name}:{i}" for f in fields(Shape) for i in getattr(old, f.name) if i not in set(getattr(new, f.name))]


def widened(save: Save, old: Shape, rules: Rules) -> Save:
    """`save`, aligned to `old`, aligned to `rules` (which hold every id `old` does)."""
    t = save.time
    stores = {st.store: st for st in save.stores}
    skills = {st.skill: st for st in save.skills}
    chips = dict(zip(old.chips, zip(save.chips, save.chips_seen)))
    fired = dict(zip(old.triggers, save.fired))
    lanes = {ls.lane: ls for ls in save.lanes}
    cards = {cs.card: cs for cs in save.cards}
    pos = index(rules).runner_pos
    return replace(
        save,
        stores=tuple(stores.get(d.id) or StoreState(d.id, Segment(t, d.initial, 0)) for d in rules.stores),
        skills=tuple(skills.get(d.id) or SkillState(d.id, Segment(t, 0, 0)) for d in rules.skills),
        chips=tuple(chips.get(c.id, (False, 0))[0] for c in rules.chips),
        chips_seen=tuple(chips.get(c.id, (False, 0))[1] for c in rules.chips),
        fired=tuple(fired.get(x.id, False) for x in rules.triggers),
        lanes=tuple(lanes.get(lane) or LaneState(lane) for lane in index(rules).lanes),
        cards=tuple(cards[c.id] for c in rules.cards if c.id in cards),
        pauses=tuple(sorted(save.pauses, key=lambda p: pos[p.runner])))


def by_id(found: dict[Any, int]) -> dict[str, int]:
    return {str(k): v for k, v in found.items()}


def sequences(rules: Rules) -> dict[EventKind, dict[str, int]]:
    """Each event kind's sequence by its subject under `rules` (events.EventKind says what each indexes); LATCH and
    QUEUE_POP index the save's orders, not the rules, and stay as they are."""
    at = index(rules)
    cards = {**by_id(at.card_pos), "": len(rules.cards)}
    skills = by_id(at.skill_pos)
    return {EventKind.STORE_LIMIT: by_id(at.store_pos), EventKind.RESUME: by_id(at.runner_pos),
            EventKind.COMPLETION: cards, EventKind.REQUIRES: cards, EventKind.READY: cards,
            EventKind.TAP_DONE: by_id(at.lane_pos), EventKind.LEVEL_UP: skills, EventKind.TOP_OUT: skills,
            EventKind.CARRY_END: skills, EventKind.CHIP: {c.id: i for i, c in enumerate(rules.chips)},
            EventKind.TRIGGER: {t.id: i for i, t in enumerate(rules.triggers)}}


def widening(old: Shape, rules: Rules) -> dict[type, type]:
    """The classes an unpickler builds each Save and each Event as instead: on its state's arrival each widens it from
    `old` to `rules` (an Event's sequence is its subject's index there) and becomes the plain class, before anything
    holding it is built. Refuses rules that drop an id `old` holds."""
    gone = dropped(old, shape_of(rules))
    if gone:
        raise WidenError(f"a saved end loads only under rules holding every id it was played under: {gone[:5]} "
                         f"({len(gone)}) are gone, so its key should have moved")
    seq = sequences(rules)

    class WidenedSave(Save):
        def __setstate__(self, state: dict[str, Any]) -> None:
            plain = Save.__new__(Save)
            plain.__dict__.update(state)
            object.__setattr__(self, "__class__", Save)
            self.__dict__.update(widened(plain, old, rules).__dict__)

    class WidenedEvent(Event):
        def __setstate__(self, state: dict[str, Any]) -> None:
            object.__setattr__(self, "__class__", Event)
            kind = state["kind"]
            self.__dict__.update(state, sequence=seq[kind][state["subject"]] if kind in seq else state["sequence"])

    return {Save: WidenedSave, Event: WidenedEvent}
