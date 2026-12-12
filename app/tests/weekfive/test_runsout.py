"""A route gives back a role it took up when the page names its card starving a card the route's rules tap (runsout.py),
on the casting contract's fixture world: t_b is cast as the lead, takes up the role card t_b_burn, which burns a store
the hands' card t_dig needs, and a rule taps t_dig. Ids are the fixtures' own."""
from dataclasses import replace
from pathlib import Path

from ashfall_app.engine import (
    BP, AfterTime, CardId, CardShare, Order, Rules, Save, SaveMix, SetOrders, StoreId, TapCard, advance, decide, view,
)
from ashfall_app.engine.mixes.groups import taken_roles
from ashfall_app.engine.mixes.mixes import flatten_shares
from ashfall_app.engine.mixes.mixruns import running_town_mix
from tests.dayone.player.policy import Move
from tests.weekfive import fixtures, policy, runsout
from tests.weekfive.policy import CastCard

casting = fixtures.world("casting_world", "casting")
BURN = CastCard("lead", "{lane}_burn", {"typical": 2500})
DIG, ROLE = CardId("t_dig"), CardId("t_b_burn")
CHOPS = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000)
BP_TAKEN = BP
"""The role card's saved share once taken up: all of t_b's time (people/sole.py), whatever share the route put it in at."""


def _extra(burns: str) -> str:
    """The role card `{lane}_burn`, a tap of one item of `burns` (t_heap, or t_ash, which nothing makes) an hour, so
    a dry pause on it waits for one item, making t_load faster than a haul; t_dig, five of t_heap a completion; both shown from 1 s, with the stores."""
    people = ", ".join(f'"{p}"' for p in casting.PEOPLE)
    stores = ", ".join(f'{{ unlock_kind = "store", id = "{x}" }}' for x in ("t_heap", "t_load", "t_ash"))
    return ('[[stores]]\nid = "t_ash"\nlabel_key = "t_s_heap"\ncap_items = 20\n\n'
            f'[[town_cards]]\nid = "{{lane}}_burn"\nlanes = [{people}]\nkinds = []\npresentation = "action"\n'
            f'label_key = "t_c_chop"\nupside_key = "t_up"\nwork_s = 3600\ninputs = [{{ store = "{burns}", items = 1 }}]\n'
            'makes = [{ store = "t_load", items_per_hour = 3 }]\n'
            'requires = [{ test = "at_least", subject_kind = "unlocked", unlock_kind = "feature", id = "lead_{lane}", value = 1 }]\n\n'
            '[[cards]]\nid = "t_dig"\npresentation = "action"\nlabel_key = "t_c_chop"\nupside_key = "t_up"\nwork_s = 10\n'
            'cap = 2\ninputs = [{ store = "t_heap", items = 5 }]\nmakes = [{ store = "t_load", items_per_hour = 1 }]\n\n'
            '[[triggers]]\nid = "t_dig_on"\nwhen = { test = "after_time", value = 1 }\n'
            f'outcome = {{ unlocks = [{{ unlock_kind = "card", id = "t_dig" }}, {stores}] }}\n\n')


def _taken_up(tmp_path: Path, burns: str) -> tuple[Rules, Save]:
    """t_b cast as the lead, the role card put in by the route, a rule tapping t_dig, and ten minutes on."""
    r = casting.rules_of(tmp_path, extra=_extra(burns), cast_extra=', unlocks = [{ unlock_kind = "card", id = "t_b_burn" }]')
    s = casting.at(r, CHOPS)
    assert casting.held(s, r) == ["t_b"]
    s = decide(s, r, s.time, SetOrders((*s.orders, Order(AfterTime(0), TapCard(DIG)))))
    _, verbs = policy.cast_move((BURN,), "typical")(view(s, r), s, r) or ("", ())
    for verb in verbs:
        s = decide(s, r, s.time, verb)
    assert "t_b" in taken_roles(s, r), "the route took the role up"
    return r, advance(s, r, s.time + 600)


def _share(s: Save, r: Rules) -> int | None:
    town = running_town_mix(s, r)
    assert town is not None
    return next((c.share_bp for c in flatten_shares(s.mixes, town.id) if c.card == ROLE), None)


def test_the_role_card_is_given_back_when_the_page_names_it_starving_a_card_the_rules_tap(tmp_path: Path):
    """The page: t_dig waits on t_heap, the t_heap line is starved and names t_b_burn among its paused drains. The route
    puts t_b_burn at no share and t_b leaves the role (docs/decisions/people.md, "a share set back to 0 returns them")."""
    r, s = _taken_up(tmp_path, "t_heap")
    v = view(s, r)
    line = next(ln for ln in v.ledger if ln.store == "t_heap")
    dig = next(c for c in v.cards if c.card == DIG)
    assert runsout.waits_on(dig) == StoreId("t_heap") and line.starved and str(ROLE) in runsout.drains(line)
    found = policy.cast_move((BURN,), "typical")(v, s, r)
    assert found is not None, "the role card starving the dig was left on"
    for verb in found[1]:
        s = decide(s, r, s.time, verb)
    assert _share(s, r) == 0 and "t_b" not in taken_roles(s, r)


def test_a_role_card_burning_a_store_no_tapped_card_waits_on_is_kept(tmp_path: Path):
    """The control: t_b_burn burns t_ash, which t_dig does not need; t_dig still waits on t_heap. No move."""
    r, s = _taken_up(tmp_path, "t_ash")
    v = view(s, r)
    assert runsout.waits_on(next(c for c in v.cards if c.card == DIG)) == StoreId("t_heap")
    assert policy.cast_move((BURN,), "typical")(v, s, r) is None
    assert _share(s, r) == BP_TAKEN


def test_a_forecast_emptying_before_the_ready_time_is_running_out_and_one_after_it_is_not(tmp_path: Path):
    """runsOutOn's forecast arm alone (the line unstarved): an emptying at or before t_dig's ready time runs out, one
    after it does not."""
    r, s = _taken_up(tmp_path, "t_heap")
    v = view(s, r)
    dig = next(c for c in v.cards if c.card == DIG)
    line = next(ln for ln in v.ledger if ln.store == "t_heap")
    assert dig.blocker is not None and dig.blocker.ready_at is not None
    calm = replace(line, starved=False)
    ready = dig.blocker.ready_at
    assert runsout.runs_out(dig, calm, lambda _: ready)
    assert not runsout.runs_out(dig, calm, lambda _: ready + 1)
    assert not runsout.runs_out(dig, calm, lambda _: None)


def test_the_route_gives_the_role_back_once_and_does_not_take_it_up_again_while_the_dig_waits(tmp_path: Path):
    """Glance after glance, an earlier week's move saving the town mix as it stands each time (what put cast cards back
    at their share before): t_b_burn goes to no share once and stays there while t_dig is on the panel needing t_heap."""
    r, s = _taken_up(tmp_path, "t_heap")

    def saves_again(v: object, save: Save, rules: Rules) -> Move | None:
        now = running_town_mix(save, rules)
        assert now is not None
        return "decision", (SaveMix(type(now)(now.id, flatten_shares(save.mixes, now.id))),)
    moves = policy.keep_casts(saves_again, (BURN,), "typical")
    seen = [_share(s, r)]
    for _ in range(8):
        found = moves(view(s, r), s, r)
        for verb in () if found is None else found[1]:
            s = decide(s, r, s.time, verb)
        s = advance(s, r, s.time + 300)
        seen.append(_share(s, r))
        assert any(c.card == DIG for c in view(s, r).cards), "the dig is still on the panel"
    assert seen[0] == BP_TAKEN and set(seen[1:]) == {0}, seen
    town = running_town_mix(s, r)
    assert town is not None and CardShare(ROLE, 0) in flatten_shares(s.mixes, town.id)
