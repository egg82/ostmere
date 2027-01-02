"""What the page asks, in the game's own values. An action's id that the catalogue lacks goes through as it came, and the game refuses it."""
from ...design.catalogue import Catalogue
from ...design.conditions import Value
from ...design.ids import BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, PlaceId, StateId, StretchId
from ...economy.state import (AmountMark, CardShare, Mark, MixRule, MixShare, NeedIs, OnStore, Otherwise, PartyRule, ShareMark, QueuedMix, QueuedRun, QueuedTap, Rule, RuleKind,
                              SeasonIs, SkillAt, StoreAt, StoreShare, TapRule, Until, Waits)
from ...engine.core.ids import AnswerId, CardId, LineKey, MixId, OfferId, SkillId, StoreId
from ...game import actions as a
from ...game.page import Look
from ...game.work import ScreenKind
from ...saves.towns.interface import Seen
from .day import days
from . import requests as r

SCREENS = frozenset(s.value for s in ScreenKind)


def action(sent: r.Action, catalogue: Catalogue) -> a.Action:
    match sent:
        case r.AnswerQuestion():
            return a.GiveAnswer(OfferId(sent.question), AnswerId(sent.answer))
        case r.Send():
            return a.Send(CardId(sent.card), tuple(PersonId(p) for p in sent.person_ids))
        case r.OrderJob():
            return a.OrderJob(CardId(sent.card), sent.stands)
        case r.ChangeSetting():
            return a.ChangeSetting(CardId(sent.card), StateId(sent.setting), _option(sent, catalogue))
        case r.StartShare():
            return a.StartShare(CardId(sent.card), MixId(sent.mix), tuple(_part(p) for p in sent.parts))
        case r.SaveOwn():
            return a.SaveOwn(PersonId(sent.owner), MixId(sent.shared), MixId(sent.mix), tuple(_part(p) for p in sent.parts), sent.name)
        case r.SceneShown():
            return a.SceneShown(BeatId(sent.scene_id))
        case r.PlacePeople() | r.NameTownMix() | r.DeleteTownMix() | r.NewTownMix():
            return _placing(sent)
        case r.SetOrder():
            return a.SetOrder(sent.which, _order(sent))
        case r.SetPartyRule():
            return a.SetPartyRule(PartyRule(sent.who, sent.twice, sent.me))
        case r.SplitStore():
            return a.SplitStore(StoreId(sent.store), tuple((ConsumerId(s.consumer), s.share) for s in sent.shares))
        case r.FeedStore():
            return a.FeedStore(StoreId(sent.store), tuple(EffectId(i) for i in sent.order))
        case r.PayBill():
            return a.PayBill(BillId(sent.line))
        case r.SizeCarts():
            return a.SizeCarts(sent.small)
        case _:
            return _mixes(sent)


def _mixes(sent: r.SaveMix | r.DeleteMix | r.DropMix | r.RunMix | r.SetRules | r.SetQueue) -> a.Action:
    match sent:
        case r.SaveMix():
            return a.SaveMix(MixId(sent.mix), tuple(_part(p) for p in sent.parts), sent.name)
        case r.DeleteMix():
            return a.DeleteMix(MixId(sent.mix))
        case r.DropMix():
            return a.DropMix(MixId(sent.mix))
        case r.RunMix():
            return a.RunMix(PersonId(sent.owner), None if sent.mix is None else MixId(sent.mix))
        case r.SetRules():
            return a.SetRules(PersonId(sent.owner), tuple(_rule(x) for x in sent.rules), sent.under_next)
        case r.SetQueue():
            return a.SetQueue(tuple(_entry(x) for x in sent.queue), sent.tapped)


def _placing(sent: r.PlacePeople | r.NameTownMix | r.DeleteTownMix | r.NewTownMix) -> a.Action:
    match sent:
        case r.PlacePeople():
            return a.PlacePeople(tuple(PersonId(p) for p in sent.person_ids), None if sent.goes_to is None else CrewId(sent.goes_to))
        case r.NameTownMix():
            return a.NameTownMix(None if sent.town_mix is None else CrewId(sent.town_mix), sent.name or "")
        case r.DeleteTownMix():
            return a.DeleteTownMix(CrewId(sent.town_mix))
        case r.NewTownMix():
            return a.NewTownMix(PersonId(sent.person_id), MixId(sent.mix), tuple(_part(p) for p in sent.parts), sent.name)


def _rule(sent: days.MixRule | days.TapRule) -> Rule:
    if isinstance(sent, days.TapRule):
        assert not isinstance(sent.when, days.Otherwise), "the model takes no other"
        return TapRule(_waits(sent.when), CardId(sent.card), sent.and_when and _waits(sent.and_when))
    return MixRule(_when(sent.when), MixId(sent.mix), sent.and_when and _waits(sent.and_when))


def _entry(sent: days.TapEntry | days.RunEntry | days.MixEntry) -> QueuedTap | QueuedRun | QueuedMix:
    match sent:
        case days.TapEntry():
            return QueuedTap(CardId(sent.card), times=sent.times, before_rules=sent.before_rules)
        case days.RunEntry():
            return QueuedRun(CardId(sent.card), times=sent.times, before_rules=sent.before_rules)
        case days.MixEntry():
            return QueuedMix(MixId(sent.mix), _until(sent.until))


def _until(sent: days.StoreUntil | days.ShareUntil | days.SkillUntil) -> Until:
    match sent:
        case days.StoreUntil():
            return StoreAt(StoreId(sent.store), sent.level_units)
        case days.ShareUntil():
            return StoreShare(StoreId(sent.store), sent.share)
        case days.SkillUntil():
            return SkillAt(SkillId(sent.skill), sent.level)


def _part(part: days.Part) -> CardShare | MixShare:
    return CardShare(CardId(part.card), part.share) if isinstance(part, days.CardPart) else MixShare(MixId(part.mix), part.share)


def _when(when: days.When) -> RuleKind:
    return Otherwise() if isinstance(when, days.Otherwise) else _waits(when)


def _waits(when: days.OnStore | days.SeasonIs | days.NeedIs) -> Waits:
    match when:
        case days.OnStore():
            return _on_store(when)
        case days.SeasonIs():
            return SeasonIs(when.season_id)
        case days.NeedIs():
            return NeedIs(StateId(when.need))


def _on_store(when: days.OnStore) -> OnStore:
    return OnStore(StoreId(when.store), when.over, _mark(when.comes_on), _mark(when.lets_go))


def _mark(sent: days.AmountMark | days.ShareMark) -> Mark:
    return AmountMark(sent.units) if isinstance(sent, days.AmountMark) else ShareMark(sent.share)


def _order(sent: r.SetOrder) -> a.Ordered:
    match sent.which:
        case a.OrderList.CHAIN:
            return tuple(StateId(i) for i in sent.ids)
        case a.OrderList.CARTS:
            return tuple(PlaceId(i) for i in sent.ids)
        case a.OrderList.BILL:
            return tuple(BillId(i) for i in sent.ids)


def _option(sent: r.ChangeSetting, catalogue: Catalogue) -> Value:
    """The setting's value that is written this way. A word the sheets don't have stays a word."""
    card = catalogue.cards.get(CardId(sent.card))
    values = (v for s in (card.settings if card else ()) if s.state == sent.setting for case in s.values for v in case.value)
    return next((v for v in values if _written(v) == sent.option), sent.option)


def _written(value: Value) -> str:
    """As the view writes an option."""
    return str(value).lower() if isinstance(value, bool) or value is None else str(value)


def seen(sent: r.LookRequest, catalogue: Catalogue) -> Seen:
    """Only what the catalogue has is kept, so a page can't fill the save."""
    pages = {s.id for s in catalogue.screens}
    other = frozenset(sent.other_ids)
    look = Look(
        screens=other & SCREENS, places=frozenset(PlaceId(i) for i in other & pages), sheets=other & {m.id for m in catalogue.maps},
        stores=frozenset(StoreId(i) for i in other) & catalogue.stores,
        questions=frozenset(q for i in sent.question_ids if (q := OfferId(i)) in catalogue.questions),
        ends=frozenset(StretchId(i) for i in sent.end_ids) & {s.id for s in catalogue.stretches},
        used=frozenset(CardId(i) for i in sent.used_ids) & {*catalogue.cards},
    )
    return Seen(look, tuple(CardId(i) for i in sent.card_ids), frozenset(LineKey(i) for i in sent.note_ids),
                frozenset(LineKey(i) for i in sent.talk_ids), tuple(sent.page_ids), frozenset(PersonId(i) for i in sent.people_ids) & {*catalogue.people})
