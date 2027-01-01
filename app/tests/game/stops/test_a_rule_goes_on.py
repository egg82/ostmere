"""SC43: a saved rule on a job whose place another took names that one from then on, if it does for the rule what the old one did. It is
written into the save, so a wrong move can't be taken back."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.economy.needs.rules_over import Gone, over_by
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, NeedIs, OnStore, Part, SeasonIs, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from tests.game.opening.test_handover import at_most
from tests.game.stops.test_a_place_taken import JOBS, STONES, after, before, gone, made, stood, town_of

__all__ = ["after", "made"]

SEASON, HUNGRY, COLD = SeasonIs("autumn"), NeedIs(StateId("hungry")), NeedIs(StateId("cold"))


def ruled(save: Save, made: Catalogue, *rules: TapRule) -> list[tuple[str, Gone | None]]:
    """What each names once the save is settled, and whether it is over. All else of it is as it was, on the player's day and another's."""
    day, other = Day(None, rules, on=(0,), made=(0, 1)), PersonId("lucy")
    now = settled(replace(save, economy=replace(save.economy, days={PLAYER: day, other: day})), made, Seam())
    got = now.economy.days[PLAYER]
    assert now.economy.days[other] == got and decode(encode(now)) == now
    assert replace(got, rules=tuple(replace(rule, card=was.card) for rule, was in zip(got.rules, rules, strict=True) if isinstance(rule, TapRule))) == day
    town = town_of(now, made)
    return [(rule.card, over_by(town, rule)) for rule in got.rules if isinstance(rule, TapRule)]


def held(save: Save, made: Catalogue, mix: Mix, when: NeedIs = HUNGRY, active: MixId | None = None) -> tuple[Part, ...]:
    """What a mix that a rule runs holds once the save is settled. The rule and the day are as they were."""
    day = Day(active, (MixRule(when, mix.id),), made=(0,))
    now = settled(replace(save, economy=replace(save.economy, mixes=(mix,), days={PLAYER: day})), made, Seam())
    assert now.economy.days[PLAYER] == day and decode(encode(now)) == now
    return next(m.parts for m in now.economy.mixes if m.id == mix.id)


def high(store: str) -> OnStore:
    return replace(at_most(store, 9, 5), over=True)


def giving(made: Catalogue, card: str, store: str) -> Catalogue:
    """The sheets, but that the card gives that store alone. No job that took another's place gives nothing that the old one did."""
    was = made.cards[CardId(card)]
    assert was.standing is not None
    return replace(made, cards={**made.cards, was.id: replace(was, standing=replace(was.standing, makes=((StoreId(store), Fraction(1)),)))})


def test_a_rule_goes_on_with_the_new_job_only_if_that_does_for_it_what_the_old_one_did(after: Save, made: Catalogue) -> None:
    for old, by in JOBS.items():
        if (work := made.cards[CardId(old)].standing) is None:
            continue
        fills = at_most(work.makes[0][0], 5, 9)
        rules = TapRule(fills, CardId(old)), TapRule(SEASON, CardId(old)), TapRule(COLD, CardId(old), fills)
        was = before(after, old)
        assert ruled(was, made, *rules) == [(old, None)] * 3, old
        assert ruled(gone(was, old), made, *rules) == [(by.new, None)] * 3, old
    pot, roast = CardId("cook_pot"), CardId("cook_roots")
    cooks = gone(stood(after, ("clay_hearth", "hang_pot")), pot)
    assert ruled(cooks, made, TapRule(HUNGRY, roast), TapRule(COLD, pot)) == [("pot_stew", None), (pot, Gone.JOB)], "through two, and a need it doesn't end"
    one = Mix(MixId("cook_roots.1"), "", (CardShare(roast, 6000),))
    assert held(cooks, made, one) == (CardShare(CardId("pot_stew"), 6000),), "a mix of that job alone is a rule on it"
    two = replace(one, parts=(*one.parts, CardShare(pot, 4000)))
    for mix, when, active in (replace(one, name="Mine"), HUNGRY, None), (two, HUNGRY, None), (one, HUNGRY, one.id), (one, COLD, None):
        assert held(cooks, made, mix, when, active) == mix.parts, (mix, when, active)
    on_stores = TapRule(high("roots"), pot), TapRule(high("meals"), pot), TapRule(at_most("roots", 5, 9), pot)
    assert ruled(cooks, made, *on_stores) == [("pot_stew", None), (pot, Gone.JOB), (pot, Gone.JOB)], "a high store it uses, one it only fills, a low one it only uses"
    dress = CardId("dress_stone")
    walls = gone(before(after, dress), dress)
    assert ruled(walls, giving(made, "cut_walls", "timber"), TapRule(SEASON, dress), TapRule(high("stones"), dress)) == [(dress, Gone.JOB)] * 2, "nothing that the old one gave, and a high store it no longer uses"
    assert ruled(walls, made, TapRule(at_most("stones", 5, 9), dress, SEASON)) == [(dress, Gone.JOB)], "a season beside a store doesn't move it"
    dug = stood(after, seen=("K1",))
    dug = replace(dug, economy=replace(dug.economy, stores={**dug.economy.stores, **{s: replace(a, start_value=0) for s, a in dug.economy.stores.items() if s == "heap"}}))
    assert ruled(dug, made, TapRule(at_most("stones", 5, 9), STONES)) == [(STONES, Gone.JOB)], "the heap ran out, and no choice gave its place away"
