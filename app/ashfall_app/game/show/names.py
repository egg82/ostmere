"""The written name of every id in a view, and of no other (SC11). An id that has no word now isn't in it."""
from collections.abc import Iterable, Mapping

from ...economy.state import CardShare
from ...engine.core.ids import CardId
from ..screen import CardView, QuestionView, StoreView
from ..told import EndedView, Spoken
from ..work import DayView, Named
from ..actions import Refusal
from .desk import Desk
from .places import page_name
from .said import called

type Names = Mapping[tuple[Named, str], str]


def names(d: Desk, cards: tuple[CardView, ...], questions: tuple[QuestionView, ...], stores: tuple[StoreView, ...], ended: tuple[EndedView, ...],
          days: tuple[DayView, ...], moved: Iterable[str], lines: Iterable[Spoken], greyed: Iterable[CardId],
          pages: Iterable[str]) -> Names:
    own = d.words.own
    mixes = [m for m in d.save.economy.mixes]
    shared = {p.card for m in mixes for p in m.parts if isinstance(p, CardShare) and p.card in d.catalogue.cards}
    of_cards = {c.card for c in cards} | {e.card for e in ended} | shared | set(greyed) | {CardId(k) for s in stores for k, _ in s.sources if k} | {
        c for s in stores for c in s.made_by}
    refusals: list[Refusal] = [a.refusal for q in questions for a in q.answers if a.refusal]
    of_stores = {s.store for s in stores} | set(moved) | {s for c in cards for s, _, _ in c.inputs} | {
        s for q in questions for a in q.answers for s, _, _ in a.cost} | {s for r in refusals for s, _ in r.short} | {
        s for day in days for _, s, _ in day.full}
    people = {p for c in cards for p in (*c.out, *c.usual)} | {p for q in questions for p in q.asks} | {
        s.person for s in lines if s.person} | {h.person for e in ended for h in e.hurts} | {d_.who for d_ in days if not d_.crew}
    places = {c.place for c in cards} | {q.place for q in questions} | set(pages)
    out: dict[tuple[Named, str], str] = {}
    out |= {(Named.CARD, c): _card(d, c) for c in of_cards}
    out |= {(Named.STORE, s): own.get(f"item:{s}", "") for s in of_stores}
    out |= {(Named.PERSON, p): called(d, p, d.facts) for p in people}
    out |= {(Named.PLACE, p): page_name(d, p) or "" for p in places}
    out |= {(Named.SOURCE, k): _card(d, CardId(k)) for s in stores for k, _ in s.sources if k}
    out |= {(Named.MIX, m.id): m.name for m in mixes}
    out |= {(Named.CREW, x.who): own.get(f"crew:{x.who}", "") for x in days if x.crew}
    out |= {(Named.OUTCOME, e.outcome): own.get(f"outcome:{e.card}={e.outcome}", own.get(f"outcome:{e.outcome}", ""))
            for e in ended if e.outcome}
    out |= {(Named.SETTING, s.state): own[f"setting:{s.state}"] for c in cards for s in c.setting_rows}
    out |= {(Named.KEEPS, r.why.value): own.get(f"state:{r.why.value}", "") for r in refusals if r.line is None}
    return {key: word for key, word in out.items() if word}


def _card(d: Desk, card: CardId) -> str:
    return next(iter(d.texts(f"card:{card}")), "")
