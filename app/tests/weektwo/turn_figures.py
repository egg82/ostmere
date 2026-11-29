"""The figures week seven's design reads at the Still's third turn (docs/design/weeks/week-seven-plan.md, item 12): a
route's play through night 42 read at the instant before W1, so the state the turn meets, under today's rules (nothing
after day thirty-nine acts before the turn). Every store with its cap, the hidden ones (clocks, pools) included,
every skill's shown level and phase, and the camp's value, which is its marker. Read from the play's own saves (the last at or before the instant, advanced to it),
so it costs no play beyond the chapter's. Ids and numbers only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import Save, SkillId, advance, level, units, value
from ashfall_app.engine.prestige.phases import phase_state
from ashfall_app.engine.unlocks.gates import store_cap
from tests.daytwo.play.player import DayTwoPlayer

TURN_S = 3628800
"""t_w1's instant (1008 h); the figures are read one second before it."""
CAMP = "camp"


def before_turn(p: DayTwoPlayer) -> Save:
    """`p`'s state one second before the turn: its last save at or before then, advanced to it."""
    at = TURN_S - 1
    last = max((s for s, _ in p.history if s.time <= at), key=lambda s: s.time)
    return advance(last, p.rules, at)


def items(n: int) -> str:
    return f"{n / units(1):.2f}"


def text(name: str, p: DayTwoPlayer) -> str:
    s = before_turn(p)
    rules = p.rules
    out = [f"{name}: read at {s.time / 3600:.2f} h, from a play whose last save is at {p.save.time / 3600:.2f} h", "levels:"]
    for st in s.skills:
        skill = SkillId(st.skill)
        out.append(f"  {skill} {level(s, rules, skill, s.time)} (phase {phase_state(s, rules, skill).phase})")
    out.append("stores (items, value of cap):")
    out += [f"  {d.id} {items(value(s, rules, d.id, s.time))} of {items(store_cap(s, rules, d.id))}" for d in rules.stores]
    camp = next((d.id for d in rules.stores if str(d.id) == CAMP), None)
    if camp is not None:
        out.append(f"camp marker {items(value(s, rules, camp, s.time))}")
    assert len(out) > 20, f"{name}: the figures read almost nothing"
    return "\n".join(out) + "\n"
