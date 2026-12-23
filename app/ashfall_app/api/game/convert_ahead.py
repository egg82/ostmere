"""What is asked before anything is sent or saved, to the wire."""
import math
from collections.abc import Mapping
from dataclasses import dataclass

from ...economy.steps import Forecast
from ...engine.core.units import RATE_SCALE
from ...game.screen import Party, View
from ...game.work import Named
from . import answers, convert_work
from .convert import landings
from .convert_days import bar, day
from .names import Names


@dataclass(frozen=True)
class _Worded:
    names: Mapping[tuple[Named, str], str]
    words: Mapping[str, str]


def party_shown(card: str, p: Party) -> answers.PartyShown:
    return answers.PartyShown(kind="party", party=convert_work.party(Names(_Worded(p.names, {})), card, p))


def preview(v: View, f: Forecast) -> answers.Preview:
    """`v` is of the copy that the actions were tried on."""
    n = Names(v)
    return answers.Preview(
        kind="preview", until_at=f.until,
        stores_after=[answers.StoreAfter(store=s.store, rate=math.floor(f.rates.get(s.store, 0) * RATE_SCALE), fills_at=f.fills.get(s.store),
                                         empties_at=f.empties.get(s.store)) for s in v.stores],
        landings=landings(n, f.landings),
        bar=bar(n, v.day), rows_full=[answers.RowFull(owner=d.who, full=day(n, d).full) for d in v.days if d.full])
