"""What an action does to the saved mixes and the days that run them."""
from dataclasses import replace

from ..engine.core.ids import MixId
from .state import Day, Economy, MixShare


def delete_mix(economy: Economy, mix: MixId) -> Economy:
    """The rules that run it go with it, and it leaves every mix that holds it, whose share of it is then idle."""
    mixes = tuple(replace(m, parts=tuple(p for p in m.parts if not (isinstance(p, MixShare) and p.mix == mix)))
                  for m in economy.mixes if m.id != mix)
    return replace(economy, mixes=mixes, days={who: _without(day, mix) for who, day in economy.days.items()})


def _without(day: Day, mix: MixId) -> Day:
    kept = [i for i, rule in enumerate(day.rules) if rule.mix != mix]
    return Day(None if day.active == mix else day.active, tuple(day.rules[i] for i in kept),
               tuple(new for new, old in enumerate(kept) if old in day.on))
