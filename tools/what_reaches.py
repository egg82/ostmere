"""Print what a rate reaches, in plain ids: python3 tools/what_reaches.py <stretch>/<rate id> ..."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def plain(targets: tuple[object, ...]) -> str:
    return ", ".join(f"{type(t).__name__.removesuffix('Target')}({', '.join(str(v) for v in getattr(t, '__dict__', {}).values() if v)})"
                     if hasattr(t, "__dataclass_fields__") else str(t) for t in targets) or "-"


def main(wanted: list[str]) -> int:
    sys.path.insert(0, str(ROOT / "app"))
    from ashfall_app.design.conditions import Atom, Fact
    from ashfall_app.design.effect_sheets import compile_effects
    from ashfall_app.design.ids import EffectId
    sheets = ROOT / "content/reset/sheets"
    files = {str(p.relative_to(sheets)): p.read_text(encoding="utf-8") for p in sorted(sheets.rglob("*.jsonl"))}
    made = compile_effects(files, lambda text: Atom(Fact.STATE, text))
    for name in wanted:
        effect = made.effects.get(EffectId(name))
        if effect is None:
            print(f"{name}: no such effect")
            return 1
        print(f"{name}: {effect.on.value} {effect.op.value} {effect.amount} {effect.unit or ''} per {effect.per.value}")
        print(f"  reaches {plain(effect.reaches)}\n  within {plain(effect.within)}\n  each {plain(effect.each)}\n  when {effect.when}")
        for field in ("skips", "walkers", "floor", "instead", "stages", "change"):
            if value := getattr(effect, field):
                print(f"  {field} {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
