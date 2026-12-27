"""What an opened need says (SC83): why, the jobs that end it and the player's rules that wait on it."""
import math
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

from ....design.effects import StoreTarget
from ....design.ids import EffectId, StateId
from ....design.opening.needs import Need, Tone
from ....design.parts.town_needs import FiresOut, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ....economy.limits.held import gone_out
from ....economy.limits.levels import to_come
from ....economy.needs.cures import opened
from ....economy.needs.pool import rested_at, worked_on
from ....economy.needs.town import RESTED, has_left, on as town_needs_on
from ....economy.hands.days import waits_of
from ....economy.state import NeedIs, OnStore, Rule, TapRule
from ....economy.stores import DRY_WOOD, amount_in
from ....engine.core.ids import StoreId
from ....engine.core.units import QUANTITY_SCALE
from ...told import Beside, FeltOutView, FeltView, LinkTo, RuleNeedView
from ...work import WORK
from ..desk import Desk
from .store import before, known_end, rate_ends


def opened_up(d: Desk, felt: tuple[FeltView, ...], jobs: tuple[RuleNeedView, ...], rules: Sequence[Rule], ruled: bool) -> tuple[FeltView, ...]:
    """`jobs` as rule_needs has them, `rules` the player's as sent, `ruled` while the Rules page is there."""
    needs, helps = dict(opened(d.at.town)), {n.state: n.cards for n in jobs}
    town = {StateId(need.id): entry for need, entry in town_needs_on(d.at.town)}
    out: list[FeltView] = []
    for one in felt:
        need, cards, entry = needs[one.state], helps[one.state], town.get(one.state)
        behind = _behind(d, need, entry)
        why = _why(d, one.state, need, entry) if entry else _why_opening(d, one, behind)
        new = TapRule(NeedIs(one.state), cards[0]) if ruled and cards else None
        out.append(replace(one, brought=why, ends_at=_ends_at(d, need, entry), helps=cards, waiting=_waiting(rules, one.state, behind), new_rule=new))
    return tuple(out)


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
    """When a need that somebody's work fills is over at the rate of now, by the rule of a store's times (953). None: it is no such need,
    or there is nothing to say."""
    if isinstance(need, TownNeed):
        assert entry is not None
        if not isinstance(entry.brought, WorkedOut):
            return None
        jobs = worked_on(d.at)
        ends = known_end(d, d.at, (line for line in d.at.table.lines if line.source in jobs))
        return before(ends, rested_at(d.at, need, entry.brought))
    if need.told is None or need.fill is None or need.fill.card is None:
        return None
    found = to_come(d.at.town, d.at.table).get(need.told.state)
    return None if found is None else before(rate_ends(d, d.at, need.store), found[0])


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
