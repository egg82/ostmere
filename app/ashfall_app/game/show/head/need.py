"""What an opened need says (SC83): why, the jobs that end it and the rules that wait on it, the player's and a town mix's."""
import math
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

from ....design.effects import StoreTarget
from ....design.ids import CrewId, EffectId, StateId
from ....design.opening.needs import Need, Tone
from ....design.parts.town_needs import FiresOut, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ....economy.limits.held import gone_out
from ....economy.crews_mixes import lends
from ....economy.needs.cures import opened
from ....economy.needs.helps import helping
from ....economy.needs.town import RESTED, has_left, on as town_needs_on, turns
from ....economy.hands.days import waits_of
from ....economy.orders import RulesSet
from ....economy.state import NeedIs, OnStore, Rule, TapRule
from ....economy.stores import DRY_WOOD, amount_in, cap
from ....engine.core.ids import CardId, StoreId
from ....engine.core.units import QUANTITY_SCALE
from ...handover.rule_names import can_name
from ...told import Beside, FeltMixView, FeltOutView, FeltView, LinkTo, RuleNeedView
from ...work import WORK, DayKind, DayView
from ..desk import Desk
from ..placing.groups import nobodys
from .over import need_over


def opened_up(d: Desk, felt: tuple[FeltView, ...], jobs: tuple[RuleNeedView, ...], days: tuple[DayView, ...], ruled: bool) -> tuple[FeltView, ...]:
    """`jobs` as rule_needs has them, `days` the player's first, `ruled` while the Rules page is there."""
    needs, helps = dict(opened(d.at.town)), {n.state: n.cards for n in jobs}
    town = {StateId(need.id): entry for need, entry in town_needs_on(d.at.town)}
    out: list[FeltView] = []
    for one in felt:
        need, cards, entry = needs[one.state], helps[one.state], town.get(one.state)
        behind = _behind(d, need, entry)
        why = _why(d, one.state, need, entry) if entry else _why_opening(d, one, behind)
        new = TapRule(NeedIs(one.state), cards[0]) if ruled and cards else None
        out.append(replace(one, brought=why, ends_at=_ends_at(d, need, entry), ends_holding=_ends_holding(d, entry), helps=helping(d.at.town, cards, d.at.full), waiting=_waiting(days[0].rules, one.state, behind), new_rule=new,
                           for_mix=_for_mix(d, days, one.state, behind, cards) if new else None))
    return tuple(out)


def _for_mix(d: Desk, days: tuple[DayView, ...], state: StateId, behind: StoreId | None, cards: tuple[CardId, ...]) -> FeltMixView | None:
    able = [(day, new) for day in days if day.kind is DayKind.TOWN_MIX and (new := _mix_rule(d, day, state, cards))]
    most = max(able, key=lambda found: len(found[0].people), default=None)
    if most is None:
        return None
    day, new = most
    return FeltMixView(CrewId(day.who), _waiting(day.rules, state, behind), new)


def _mix_rule(d: Desk, day: DayView, state: StateId, cards: tuple[CardId, ...]) -> TapRule | None:
    """The first of `cards` that the mix's people can do, in a rule that `SetRules` takes for the mix."""
    who = CrewId(day.who)
    for card in cards:
        new = TapRule(NeedIs(state), card)
        if can_name(d.at.town, who, card) and not nobodys(d, (card,), day.people) and not lends(d.at.town, RulesSet(who, (*day.rules, new))):
            return new
    return None


def _behind(d: Desk, need: Need | TownNeed, entry: NeedOn | None) -> StoreId | None:
    """The store that has to fill for the need to go: what its fire burns, or what is eaten."""
    if isinstance(need, TownNeed):
        assert entry is not None
        match entry.brought:
            case FiresOut():
                return DRY_WOOD
            case StoreEmpty(store):
                return store
            case WorkedOut():
                return None
    if need.fill is None or need.fill.rate is None:
        return None
    reaches = d.catalogue.effects[need.fill.rate].reaches
    return next((t.store for t in reaches if isinstance(t, StoreTarget)), None)


def _ends_at(d: Desk, need: Need | TownNeed, entry: NeedOn | None) -> int | None:
    """When a need that somebody's work fills is over (`need_over`). None: it is no such need, or there is nothing to say."""
    if isinstance(need, TownNeed):
        assert entry is not None
        return need_over(d, need, entry) if isinstance(entry.brought, WorkedOut) else None
    return None if need.fill is None or need.fill.card is None else need_over(d, need, entry)


def _ends_holding(d: Desk, entry: NeedOn | None) -> tuple[StoreId, int, int] | None:
    """Of a town's need for a store that ran empty and is on Stores, what the engine waits for. Cold ends at no amount: wood that comes in feeds a fire at once,
    with the store at nothing. The opening's needs end at levels that no store of the page shows."""
    if entry is None or not isinstance(entry.brought, StoreEmpty) or entry.brought.store not in d.stores:
        return None
    store = entry.brought.store
    return store, min(dict(turns(d.at.town))[store], cap(d.at.town, store)), amount_in(d.at.town.economy, store)


def _why(d: Desk, state: StateId, need: Need | TownNeed, entry: NeedOn) -> FeltOutView | None:
    """None where what brought it on is no longer so and the sheets have no words for that."""
    said = d.words.own
    match entry.brought:
        case FiresOut(of=of):
            rates = (d.catalogue.effects[EffectId(name)] for name in gone_out(d.at.town, d.at.table, DRY_WOOD) if name in of)
            what = _joined([said[f"state:{rate.out_as}"] for rate in rates if rate.out_as])
            return _leads(said["state:need_why_cold"].replace("{what}", what), DRY_WOOD) if what else None
        case StoreEmpty(store):
            return _leads(said["state:need_why_lag" if amount_in(d.at.town.economy, store) else f"state:need_why_{store}"], store)
        case WorkedOut(hours):
            assert isinstance(need, TownNeed) and need.id == state
            short = math.ceil(hours * (RESTED - has_left(d.at.town, need)) / RESTED)
            text = said["state:need_why_tired"]
            if short == 1:
                text = text.replace(said[f"item:{WORK}"], d.words.one_of[WORK])
            return FeltOutView(text.replace("{h}", str(short)), None)


def _why_opening(d: Desk, one: FeltView, behind: StoreId | None) -> FeltOutView | None:
    """Cold is said while the chip says that the fire is out. The others have a line that leads nowhere."""
    if one.tone == Tone.COLD:
        need = next(n for n in d.catalogue.needs if n.told and n.told.state == one.state)
        wants = lights_at(d, need)
        return _leads(d.words.own["state:need_why_cold_first"].replace("{n}", wants), behind) if wants and behind else None
    text = d.words.own.get(f"state:need_why_{one.tone.value}_first")
    return None if text is None else FeltOutView(text, None)


def lights_at(d: Desk, need: Need) -> str | None:
    """How much of its store starts the rate that fills the need again, while it is paused on it."""
    fill = need.fill
    paused = next((p for p in d.at.town.economy.pauses if fill and fill.rate and str(p.runner) == str(fill.rate)), None)
    return None if paused is None else str(math.ceil(Fraction(paused.resume_at, QUANTITY_SCALE)))


def _leads(text: str, store: StoreId) -> FeltOutView:
    return FeltOutView(text, Beside(LinkTo.STORE, store))


def _joined(names: list[str]) -> str:
    """As the page joins names (client, shell/amounts.ts `listed`)."""
    if len(names) < 3:
        return " and ".join(names)
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def _waiting(rules: Sequence[Rule], state: StateId, behind: StoreId | None) -> tuple[int, ...]:
    return tuple(n for n, rule in enumerate(rules)
                 if any(w == NeedIs(state) or isinstance(w, OnStore) and w.store == behind for w in waits_of(rule)))


def change(times: Fraction) -> str:
    """As main writes it: cut to hundredths of a percent, without zeros at the end."""
    return f"{math.trunc((times - 1) * 10000) / 100:+.2f}".rstrip("0").rstrip(".") + "%"
