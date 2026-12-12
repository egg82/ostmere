"""A town mix as the page's town editor saves it (client game/town/town.ts, townEdit): the edit starts from the mix with
every completed card left out, so no save sends one (verbs.SaveMix refuses a mix holding a completed card). Every test
player's decision passes through `as_sent` (playthrough.Player.decide)."""
from dataclasses import replace

from ashfall_app.engine import TOWN_PREFIX, CardShare, Rules, Save, SaveMix, Verb
from ashfall_app.engine.cards.counts import completed_cards


def as_edited(save: Save, rules: Rules, shares: tuple[CardShare, ...]) -> tuple[CardShare, ...]:
    """`shares` as the page's editor starts from them: a completed card left out, as the town editor leaves out a card
    the view no longer has (client game/town/town.ts, townEdit), so no saved mix holds one (verbs.SaveMix)."""
    done = completed_cards(save, rules)
    return tuple(s for s in shares if s.card not in done)


def as_sent(save: Save, rules: Rules, verb: Verb) -> Verb:
    """`verb` as the page sends it: a SaveMix of a town mix without the completed cards the saved mix carried. A move
    that sets a completed card's share, or one that changes nothing but the completed cards left out, is one the page
    cannot make, and fails here (AssertionError naming the mix)."""
    if not isinstance(verb, SaveMix) or not str(verb.mix.id).startswith(TOWN_PREFIX):
        return verb
    done = completed_cards(save, rules)
    saved = next((m for m in save.mixes if m.id == verb.mix.id), None)
    if saved is None or not any(isinstance(c, CardShare) and c.card in done for c in saved.components):
        return verb
    kept = tuple(c for c in verb.mix.components if not (isinstance(c, CardShare) and c.card in done))
    carried = set(saved.components)
    set_dead = [str(c.card) for c in verb.mix.components if isinstance(c, CardShare) and c.card in done and c not in carried]
    assert not set_dead, f"mix {verb.mix.id}: the move sets completed cards {set_dead}"
    edited = {c for c in saved.components if not (isinstance(c, CardShare) and c.card in done)}
    assert set(kept) != edited, f"mix {verb.mix.id}: the save changes nothing but the completed cards it leaves out"
    return SaveMix(replace(verb.mix, components=kept))
