"""A trade only the player may run, and the lights it feeds (week-eight-plan item 7), on fixtures/trade/trade.toml merged
onto the opening alone: a hands trade `only_player = "story"` turning three stores at their caps into two, no town twin;
a hands light and its two town twins, each taking one of the trade's stores and holding a side while it runs. The plants
are the fixture edited, each turning the reading it names."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    BP, QUANTITY_SCALE, CardId, CardShare, Mix, MixId, Rules, Save, SaveMix, SideId, SideStrength, StoreId, SwitchMix,
    TapCard, advance, decide, explain_strength, new_save, value_at, view,
)
from ashfall_app.rules.checks.people.player_checks import unmarked
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "trade" / "trade.toml"
TRADE, LIGHTS, SIDE = "t_trade", ("t_light", "t_k1_light", "t_k2_light"), SideId("t_camp")
TRADE_S, LIGHT_S = 1800, 2400
TAG = 'id = "t_trade"\nonly_player = "story"\n'
TWIN = '[[triggers]]\nid = "t_open"'
HALF = MixId("t_half")
JOINED = 100000
"""The town lanes join here (the fixture's triggers): nothing of theirs runs before."""


def opening_of(tmp_path: Path, *edits: tuple[str, str]) -> Opening:
    """The fixture with each (old, new) replaced, old unique, loaded with every check."""
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    o = load_opening(OPENING, (path,))
    check_opening(o)
    return o


def stored(s: Save, r: Rules, store: str, t: int) -> int:
    return value_at(next(x.segment for x in view(s, r).ledger if x.store == StoreId(store)), t)


def traded(r: Rules) -> Save:
    """The trade tapped at 0 and finished: oil in hand at TRADE_S."""
    return advance(decide(advance(new_save(r), r, 0), r, 0, TapCard(CardId(TRADE))), r, TRADE_S)


def held(s: Save, r: Rules) -> list[tuple[str, int, int]]:
    """Each side entry a running card holds on the camp, as (source, amount_bp, share_bp)."""
    shares = {h.card: h.share_bp for h in view(s, r).held}
    return [(str(m.source), m.amount_bp, shares[CardId(str(m.source).removeprefix("held:"))])
            for m in explain_strength(s, r, SideStrength(SIDE)).adds]


def test_the_trade_turns_three_stores_at_their_caps_into_two_and_a_loss_of_nothing_else(tmp_path: Path):
    r = build_rules(opening_of(tmp_path))
    s = advance(new_save(r), r, 0)
    before = {x: stored(s, r, x, 0) for x in ("t_wraps", "t_roots", "t_clay", "t_oil", "t_ruddle")}
    assert {x: before[x] // QUANTITY_SCALE for x in before} == {"t_wraps": 12, "t_roots": 20, "t_clay": 8, "t_oil": 0, "t_ruddle": 0}
    done = traded(r)
    after = {x: (stored(done, r, x, TRADE_S) - before[x]) // QUANTITY_SCALE for x in before}
    assert after == {"t_wraps": -3, "t_roots": -6, "t_clay": -1, "t_oil": 4, "t_ruddle": 1}


def test_only_player_story_gives_the_trade_no_twin_and_keeps_it_off_a_town_lane(tmp_path: Path):
    o = opening_of(tmp_path)
    trade = next(c for c in o.cards if c.id == TRADE)
    assert (trade.only_player, trade.twin_of) == ("story", None) and TRADE not in {c.id for c in unmarked(o)}
    assert not [c for c in o.cards if c.twin_of == TRADE]
    twin = ('[[cards]]\nid = "t_k1_trade"\ntwin_of = "t_trade"\nlane = "t_k1"\npresentation = "action"\nlabel_key = "t_c_trade"\n'
            f'upside_key = "t_up_trade"\nwork_s = 1800\n\n{TWIN}')
    with pytest.raises(ValueError, match="card t_trade: only_player is set, but .* town twin"):
        opening_of(tmp_path, (TWIN, twin))
    with pytest.raises(ValueError, match="card t_trade: only_player is set, but the card is on a townsperson's lane"):
        opening_of(tmp_path, (TAG, f'{TAG}lane = "t_k1"\n'))
    assert TRADE in {c.id for c in unmarked(opening_of(tmp_path, (TAG, 'id = "t_trade"\n')))}


def test_the_trade_is_a_hands_card_and_no_townsperson_lane_has_it(tmp_path: Path):
    r = build_rules(opening_of(tmp_path))
    on_lane = {str(c.id): str(c.lane) for c in r.cards}
    assert on_lane[TRADE] == "hands" and [c for c, lane in on_lane.items() if "trade" in c and lane != "hands"] == []
    s = advance(new_save(r), r, 5000)
    assert [c.card for c in view(s, r).cards if "trade" in c.card] == [TRADE]


def test_a_light_holds_the_camp_only_while_it_runs_and_is_listed_with_its_source_and_share(tmp_path: Path):
    r = build_rules(opening_of(tmp_path))
    s = traded(r)
    assert held(s, r) == [] and view(s, r).held == ()
    run = decide(s, r, TRADE_S, TapCard(CardId("t_light")))
    entry = ("held:t_light", BP, BP)
    ends = next(c.completes_at for c in view(run, r).cards if c.card == "t_light")
    assert ends is not None and ends >= TRADE_S + LIGHT_S
    assert held(advance(run, r, TRADE_S + 10), r) == [entry]
    assert held(advance(run, r, ends - 1), r) == [entry]
    assert held(advance(run, r, ends), r) == []
    assert explain_strength(advance(run, r, TRADE_S + 10), r, SideStrength(SIDE)).value == 20
    assert explain_strength(s, r, SideStrength(SIDE)).value == 10


def test_a_town_twin_holds_the_camp_under_its_own_source_while_it_runs(tmp_path: Path):
    r = build_rules(opening_of(tmp_path))
    s = traded(r)
    assert held(advance(s, r, JOINED - 1), r) == [], "the lanes are not here yet"
    on = advance(s, r, JOINED + 10)
    assert sorted(held(on, r)) == [("held:t_k1_light", BP, BP), ("held:t_k2_light", BP, BP)]
    assert held(advance(s, r, JOINED + 100000), r) == [], "the four oil run out, and the lights stop"


def test_a_light_in_a_half_share_holds_half_and_says_its_share(tmp_path: Path):
    r = build_rules(opening_of(tmp_path))
    s = decide(traded(r), r, TRADE_S, SaveMix(Mix(HALF, (CardShare(CardId("t_light"), BP // 2),))))
    s = advance(decide(s, r, TRADE_S, SwitchMix(HALF)), r, TRADE_S + 10)
    assert ("held:t_light", BP // 2, BP // 2) in held(s, r)
