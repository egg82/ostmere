"""EN42, EN46 and EN106 on the real sheets: every card that sends a party can send one, and it is gone as long as its sheet says."""
import json
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.cards import ByParty, Card, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Meant, On, StateTarget
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import EffectId, PersonId, StateId
from ashfall_app.economy.walkers import bar
from ashfall_app.economy.cardlife.parties import Why, party_now
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.loop import NOW
from ashfall_app.economy.stages import goes
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, HOUR, OPEN, Played
from tests.economy.towns import facts_of, holding
from tools.compile_sheets import SHEETS

STATES = ("stay_off", "laid_up", "frost_3_down", "frost_4_down", "frost_5_down", "clawed_down", "guard_hurt", "crack_down", "house_hurt",
          "far_guard", "house_stands")
"""EN106's list, but for `second_hurt`, which `second_off` stands in for on some cards."""


def sheet_cards() -> dict[str, Any]:
    rows = (json.loads(line) for path in SHEETS.rglob("play.jsonl") for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return {r["id"]: r for r in rows if isinstance(r.get("who"), dict)}


def parties(made: Catalogue) -> list[Card]:
    return [c for c in made.cards.values() if isinstance(c.doer, ByParty) and goes(c) and not c.at_share and not c.at_dawn]


def hours_gone(made: Catalogue, card: Card, *effects: str) -> int | None:
    """Alone on screen, in a town with plenty and everybody at home. The hours from setting out to the last stage's end."""
    assert isinstance(card.doer, ByParty)
    only = replace(card, when=ALWAYS, needs={}, outcomes=(), doer=replace(card.doer, leaves_out=()))
    acting = {EffectId(e): replace(made.effects[EffectId(e)], when=ALWAYS) for e in effects}
    people = {p: (Case(ALWAYS, True),) for p in made.people}
    town = replace(made, cards={card.id: only}, effects=acting, people=people, questions={}, states={})
    stock = {str(s): 900 for case in card.inputs for s in case.value}
    who = card.doer.come[:max(1, card.doer.least)]
    loop = Played(send(holding(**stock), card.id, who), town, OPEN, NOW)
    done = None
    for _ in range(card.stages or 1):
        done = loop.run(40 * DAY)
        if done is None:
            assert state_of(loop.economy, card.id).trip, f"nobody left on {card.id}"
            return None
    assert done and done.trip and done.trip.people == who
    return done.at


@pytest.mark.parametrize("part", range(12))
def test_every_party_can_go_and_is_gone_as_long_as_the_sheet_says(made: Catalogue, part: int) -> None:
    sheets, cards = sheet_cards(), parties(made)
    assert len(cards) > 200 and sum(c.hours_out is not None for c in cards) > 130
    for card in cards[part::12]:
        told = sheets[card.id].get("hours_out")
        plain: int | None = told if told is None or isinstance(told, int) else next(c["hours"] for c in told if c["when"] == "always")
        gone = hours_gone(made, card)
        assert plain is None or gone == plain * HOUR, card.id


def test_only_a_card_that_crosses_takes_the_day_over_the_flats(made: Catalogue) -> None:
    sheets = sheet_cards()
    for name in ("search_upper", "lens_loft", "deep_walk", "tahr_hunt"):
        card = made.cards[CardId(name)]
        base, more = hours_gone(made, card), hours_gone(made, card, "iv-2/r_trip")
        assert base and more == base + (0 if not sheets[name].get("crosses") else DAY // 2 if card.street else DAY)  # told over there in a street


def test_every_state_that_keeps_people_home_is_on_every_walk(made: Catalogue) -> None:
    walks = [c for c in parties(made) if any(case.value for case in c.hours_out or ()) or c.crosses]
    assert len(walks) > 120
    facts = facts_of(made, OPEN)
    for card in walks:
        assert isinstance(card.doer, ByParty)
        named = {m.who.state for m in card.doer.leaves_out if m == Member(m.who, ALWAYS) and isinstance(m.who, StateTarget)}
        assert named >= {StateId(s) for s in STATES} and named & {"second_hurt", "second_off"}, card.id
        assert (first(card.doer.slots, facts.holds) or 0) >= card.doer.least, card.id


def test_the_times_that_are_not_a_trips_own_say_which(made: Catalogue) -> None:
    """Ruling 390: `in` on a `time` rate."""
    meant = {e.id: e.meant for e in made.effects.values() if e.on is On.TIME and e.meant}
    assert meant == {"iii-8/r_run_days": Meant.BETWEEN,
                     **{i: Meant.WORK for i in ("i-6/r_cart", "i-6/r_robert_bench", "i-7/r_bread_road", "i-7/r_press_tired", "i-7/r_lead_martin", "iv-3/r_break_lens")}}


def test_walks_fill_a_bar_until_one_more_would_and_the_nights_at_home_empty_it(made: Catalogue) -> None:
    """2045, by the sheets' own rates: one that bar.py no longer knows moves nothing, and nobody would see it."""
    card = made.cards[CardId("lens_walk")]
    assert isinstance(card.doer, ByParty)
    only = replace(card, when=ALWAYS, outcomes=(), doer=replace(card.doer, leaves_out=()))
    acting = {EffectId(e): replace(made.effects[EffectId(e)], when=ALWAYS) for e in ("iv-1/r_mark_room", "iv-1/r_mark_night")}
    town = replace(made, cards={card.id: only}, effects=acting, people={p: (Case(ALWAYS, True),) for p in made.people}, questions={}, states={})
    who = tuple(map(PersonId, ("player", "hugh", "lewis")))
    stock = holding(**{str(s): 900 for case in card.inputs for s in case.value})
    loop = Played(send(replace(stock, tallies={"bar:hugh": 15, "bar:giles": 15}), card.id, who), town, OPEN, NOW)
    assert loop.run(40 * DAY)
    assert {name: n for name, n in loop.economy.tallies.items() if name.startswith(bar.BAR)} == {"bar:hugh": 50, "bar:lewis": 35, "bar:giles": 15}

    def kept(hugh: int) -> dict[str, Why]:
        home = replace(loop.now().town, economy=replace(stock, tallies={"bar:hugh": hugh}))
        return {c.person: c.why for c in party_now(replace(home, economy=send(home.economy, card.id, who)), only).cant}
    assert kept(65) == {"hugh": Why.BAR} and kept(64) == {}
    at_home = replace(loop.now().town, economy=replace(stock, tallies={"bar:hugh": 65, "bar:lewis": 15}))
    assert bar.paled(at_home).tallies == {"bar:hugh": 50}
