"""Which nightly rates give nothing, and only spare what another would burn (EN58)."""
from fractions import Fraction

from ...design.effects import Do, Effect, On
from ...design.ids import EffectId
from ...design.until_change.same import Same

_SPARED: Same[frozenset[EffectId]] = Same()


def spared(nightly: tuple[Effect, ...]) -> frozenset[EffectId]:
    """What gives to a store that another rate of the same scope burns from: that burns so much less, and nothing comes in. And every
    need, as one below none is what another is spared."""
    def found() -> frozenset[EffectId]:
        burns = {(target, e.scope) for e in nightly if _adds(e) < 0 for target in e.reaches}
        return frozenset(e.id for e in nightly if e.on is On.NEED or _adds(e) > 0 and any((target, e.scope) in burns for target in e.reaches))
    return _SPARED.of(nightly, found)


def _adds(effect: Effect) -> Fraction:
    """None for one that names no scope, or adds nothing to a store."""
    named = effect.on is On.STORE and effect.op is Do.ADD and effect.scope
    return effect.amount if named and isinstance(effect.amount, Fraction) else Fraction(0)
