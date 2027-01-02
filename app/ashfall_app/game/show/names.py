"""The written name of every id in a view, and of no other (SC11). An id that has no word now isn't in it."""
from collections.abc import Iterable, Mapping, Sequence

from ...design.effects import CardTarget
from ...design.ids import EffectId, PersonId
from ...economy.hands.days import waits_of
from ...economy.saying.mix_names import names_of
from ...economy.state import CardShare, NeedIs, OnStore, QueuedMix, QueuedRun, QueuedTap, SeasonIs, SkillAt, TapRule
from ...engine.core.ids import CardId, StoreId
from ..drawn import GroupKind, PersonView
from ..screen import EATING, BillView, ClaimView, RaidView, SkillView, StoreView
from ..views.choices import CardView, QuestionView
from ..told import EndedView, Spoken
from ..work import REST, TURNED_AWAY, WORK, DayKind, DayView, Named, QueueRow
from ..actions import Refusal
from .desk import Desk
from .placing.groups import town_mixes
from .hands import mixes as shown_mixes
from .kept import kept_words
from .places import page_name
from .said import called

type Names = Mapping[tuple[Named, str], str]


def _rows_of(s: StoreView) -> tuple[str, ...]:
    """The rows of its sources that have a name, those that stand as drains too."""
    return tuple(k for k in (*(k for k, _ in (*s.sources, *s.wants)), *(x.row for x in s.drains)) if k)


def names(d: Desk, cards: tuple[CardView, ...], questions: tuple[QuestionView, ...], stores: tuple[StoreView, ...], ended: tuple[EndedView, ...],
          days: tuple[DayView, ...], claims: tuple[ClaimView, ...], moved: Iterable[str], lines: Iterable[Spoken], greyed: Iterable[CardId],
          pages: Iterable[str], refusals: Sequence[Refusal], bill: BillView | None, drawn: Iterable[str], folk: Iterable[PersonView],
          skills: Iterable[SkillView], raids: Sequence[RaidView],
          queued: Iterable[QueueRow]) -> Names:
    own = d.words.own
    rows = bill.rows if bill else ()
    waited = [when for day in days for rule in day.rules for when in waits_of(rule)]
    mixes = [m for m in d.save.economy.mixes]
    shared = {p.card for m in mixes for p in m.parts if isinstance(p, CardShare) and p.card in d.catalogue.cards}
    of_cards = {c.card for c in cards} | {e.card for e in ended if e.card is not None} | shared | set(greyed) | {CardId(k) for s in stores for k in _rows_of(s)} | {
        c for s in stores for c in s.made_by} | {r.card for day in days for r in day.rules if isinstance(r, TapRule)} | {
        e.card for e in d.save.economy.orders.queue if isinstance(e, QueuedTap | QueuedRun) and e.card in d.catalogue.cards}
    of_stores = {s.store for s in stores} | set(moved) | {s for c in cards for s, _, _ in c.inputs} | _rows(cards) | {
        s for q in questions for a in q.answers for s, _, _ in (*a.cost, *(a.starts.cost if a.starts else ()))} | {s for r in refusals for s, _ in r.short} | {
        s for day in days for _, s, _ in day.full} | {s for day in days for _, why in day.line_waits for s, _ in why.short} | {
        when.store for when in waited if isinstance(when, OnStore)} | {s for row in rows for s, _ in row.price} | {
        e.until.store for e in d.save.economy.orders.queue if isinstance(e, QueuedMix) and not isinstance(e.until, SkillAt) and e.until.store in d.catalogue.stores} | {
        s for row in queued for s, _ in row.kept}
    people = {p for c in cards for p in (*c.out, *c.usual, *(b.person for b in c.bars))} | {p for q in questions for p in q.asks} | {
        s.person for s in lines if s.person} | {h.person for e in ended for h in e.hurts} | {d_.person or d_.who for d_ in days if d_.person or d_.kind is DayKind.PERSON} | set(drawn) | {p.person for p in folk}
    doers = [one for c in cards for one in c.theirs or ()]
    people |= {PersonId(who) for kind, who in doers if kind is Named.PERSON}
    places = {c.place for c in cards} | {q.place for q in questions} | set(pages)
    out: dict[tuple[Named, str], str] = {}
    for c in cards:
        out |= c.if_empty.names if c.if_empty else {}   # first, so that the view's own words stand
    out |= {(Named.CARD, c): card_name(d, c) for c in of_cards}
    out |= {(Named.STORE, s): own.get(f"item:{s}", "") for s in of_stores}
    out |= {(Named.ONE_OF, s): d.words.one_of.get(s, "") for s in of_stores}
    out |= {(Named.SEASON, when.season): own.get(f"season:{when.season}", "") for when in waited if isinstance(when, SeasonIs)}
    out |= {(Named.FELT, when.state): own.get(f"need:{when.state}", "") for when in waited if isinstance(when, NeedIs)}
    if any(a.hours for q in questions for a in q.answers):
        out[Named.STORE, WORK] = own.get(f"item:{WORK}", "")
        out[Named.ONE_OF, WORK] = d.words.one_of.get(WORK, "")
    out |= {(Named.PERSON, p): called(d, p, d.facts) for p in people}
    out |= {(Named.PLACE, p): page_name(d, p) or "" for p in places}
    out |= {(Named.SOURCE, k): card_name(d, CardId(k)) for s in stores for k in _rows_of(s)}
    out |= {(Named.SOURCE, k): _said(d, k) for s in stores for k in _rows_of(s) if k in d.words.causes}
    out |= {(Named.SOURCE, k): called(d, k, d.facts) for s in stores for k in _rows_of(s) if k in d.catalogue.people}
    unnamed = any(x.row is None and x.id != EATING for s in stores for x in s.drains)   # not always among the sources: a store that says no rate lists none
    if unnamed or any(k is None for s in stores for k, _ in (*s.sources, *s.wants)):
        out[Named.SOURCE, REST] = own.get(f"state:{REST}", "")
    out |= {(Named.SOURCE, c.source): _claim(d, c) for c in (*claims, *(c for day in days for c in day.claims))}
    named = names_of(shown_mixes(d), lambda card: card_name(d, card) if card in d.catalogue.cards else "", d.words.page.get("idle", ""))
    out |= {(Named.MIX, mix): word for mix, word in named.items()}
    out |= {(Named.CREW, x.who): own.get(f"crew:{x.who}", "") for x in days if x.kind is DayKind.CREW}
    out |= {(Named.CREW, p.crew): own.get(f"crew:{p.crew}", "") for p in folk if p.crew}
    out |= {(Named.TOWN_MIX, mix): name for mix, name in town_mixes(d).items()}
    out |= {(Named.CREW, crew): own.get(f"crew:{crew}", "") for p in folk for crew in p.goes_to}
    out |= {(Named.CREW, p.group.who): own.get(f"crew:{p.group.who}", "") for p in folk if p.group and p.group.kind is GroupKind.CREW}
    out |= {(kind, who): own.get(f"crew:{who}", "") for kind, who in doers if kind is Named.CREW}
    out |= {(Named.SKILL, e.until.skill): own.get(f"skill:{e.until.skill}", "")
            for e in d.save.economy.orders.queue if isinstance(e, QueuedMix) and isinstance(e.until, SkillAt)}
    out |= {(Named.SKILL, s.skill): own.get(f"skill:{s.skill}", "") for s in skills}
    out |= {(Named.OUTCOME, e.outcome): own.get(f"outcome:{e.card}={e.outcome}", own.get(f"outcome:{e.outcome}", ""))
            for e in ended if e.outcome}
    out |= {(Named.SETTING, s.state): own[f"setting:{s.state}"] for c in cards for s in c.setting_rows}
    out |= {(Named.BILL, row.line): own.get(f"bill:{row.line}", "") for row in rows}
    out |= _raid_names(d, raids)
    out |= kept_words(d, (*refusals, *(why for c in cards for why in c.cannot_go)))
    return {key: word for key, word in out.items() if word}


def _rows(cards: tuple[CardView, ...]) -> set[StoreId]:
    """What the cards make, and what they take by the hour."""
    hours = [h for c in cards for h in (c.hour, c.round_hour) if h]
    return {s for c in cards for s in (*c.gives, *(s for s, _ in c.makes))} | {s for h in hours for s in (*(s for s, _, _ in h.takes), *(s for s, _ in h.makes))}


def _raid_names(d: Desk, raids: Sequence[RaidView]) -> Names:
    own = d.words.own
    rows = [g for r in raids for g in r.guard_rows]
    stores = {s for r in raids for s, _ in r.loses} | {s for g in rows for s, _ in g.cost or ()}
    out = {(Named.STORE, s): own.get(f"item:{s}", "") for s in stores} | {(Named.ONE_OF, s): d.words.one_of.get(s, "") for s in stores}
    out |= {(Named.SETTING, r.setting.state): own[f"setting:{r.setting.state}"] for r in raids if r.setting}
    out |= {(Named.GUARD, g.guard): own.get(f"bill:{g.guard}", "") for g in rows}
    out |= {(Named.RAID_WHERE, r.place): own.get(f"value:raid_where={r.place}", "") for r in raids if r.place}
    out |= {(Named.RAID_GUARD, g): own.get(f"value:raid_guard={g}", "") for r in raids for g in r.guards}
    out |= {(Named.RAID_STATE, TURNED_AWAY): own.get(f"state:{TURNED_AWAY}", "") for r in raids if r.turned}
    return out


def _said(d: Desk, cause: str) -> str:
    return filled(d, d.cause(cause))


def filled(d: Desk, text: str) -> str:
    """A cause's word with its blanks said: a person by their name, a crew by its lead's."""
    who = {c.crew: c.lead for c in d.catalogue.crews if c.lead and d.facts.holds(c.when)}
    for blank, person in [*((person, person) for person in d.words.people), *who.items()]:
        if f"{{{blank}}}" in text:
            text = text.replace(f"{{{blank}}}", called(d, person, d.facts))
    return text


def _claim(d: Desk, claim: ClaimView) -> str:
    """The claim's own word, or else the card on screen that it is worked on."""
    if said := claim_word(d, claim.source):
        return said
    effect = d.catalogue.effects.get(EffectId(claim.source))
    if effect and effect.claim_as:
        return ""
    shown = {c.id for c in d.cards}
    return next((card_name(d, t.card) for t in (effect.within if effect else ()) if isinstance(t, CardTarget) and t.card in shown), "")


def claim_word(d: Desk, source: str) -> str:
    """The rate's own word, or else the answer's button (455). Empty: the claim has none."""
    effect = d.catalogue.effects.get(EffectId(source))
    if effect and effect.claim_as:
        return d.words.own.get(f"claim:{effect.claim_as}", "")
    return next((c.words for c in d.save.economy.claims if c.source == source and c.words), "")


def card_name(d: Desk, card: CardId) -> str:
    return d.card_name(card)
