"""Which content step is which of day one's story ids, read off a save. The simulator names story moments by these ids
only (CLAUDE.md, "Never spoil the owner")."""

from ashfall_app.engine import BP, CardId, Rules, Save

TRIGGERED = {"H1": "t_night", "H2": "t_morning", "H6": "t_first_smoke", "H7": "t_prints"}
"""Story ids that land when a trigger fires. H1's step is the night's start at the end (content/team/designs/day-one.md, H1's
row), where the end lines pose its promise; its own lines follow on t_h1."""
STEPS = {"A11": "sit_up", "A12": "look_out", "H3": "look_out", "A13": "set_snare", "H4": "set_snare",
         "A14": "look_over_camp", "H5": "look_over_camp",
         "P0.1": "build_lean_to", "P0.2": "build_larder", "P0.3": "build_smoke_rack", "P0.4": "take_stock",
         "B3": "take_stock"}
"""Story ids that land at a card's first completion."""
STORY = ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "B3")
"""Day one's beats in their authored order (content/team/designs/day-one.md)."""


def landed(save: Save, rules: Rules) -> set[str]:
    """The story ids whose step has landed in this save."""
    fired = {t.id for t, f in zip(rules.triggers, save.fired) if f}
    work = {c.card: c.work.start_value for c in save.cards}
    done = {c for c in set(STEPS.values()) if CardId(c) in work and work[CardId(c)] >= _unit(rules, CardId(c))}
    return {b for b, t in TRIGGERED.items() if t in fired} | {b for b, c in STEPS.items() if c in done}


def _unit(rules: Rules, card: CardId) -> int:
    return next(c.work_s for c in rules.cards if c.id == card) * BP
