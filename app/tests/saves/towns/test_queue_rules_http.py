"""The rules that tap and the queue, sent and shown over the real endpoint (rulings 462 and 463)."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest
from sqlalchemy import update

from ashfall_app.db.tables import towns
from ashfall_app.design.cards import Again, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.effects import SkillTarget
from ashfall_app.design.records import Screen, StateKind
from ashfall_app.economy.stages import OWN_DAYS
from ashfall_app.economy.state import OnStore, QueuedTap, ShareMark, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.save import encode
from tests.economy.cardlife.test_odds_points import LIFT
from tests.economy.small import line as line_of
from tests.game.joined import job
from tests.saves.towns.conftest import GAME, Town
from tests.story.small import flag, line, state, with_states

LOW = {"kind": "store", "store": "ore", "over": False, "comes_on": {"kind": "units", "units": 0}, "lets_go": {"kind": "units", "units": 1}}
"""Never holds, so the rules wait and nothing is tapped."""
HOLDS = {**LOW, "comes_on": {"kind": "units", "units": 10**12}, "lets_go": {"kind": "units", "units": 2 * 10**12}}


def _tap_card(name: str, when: Any = ALWAYS) -> Card:
    return replace(job(name, 1, needs={"ore": 100}, passes=True, stages=None, again=Again.TAP, when=when), stretch=OPENING)


SKILL = next(str(t.skill) for t in LIFT.reaches if isinstance(t, SkillTarget))


def _queue_game() -> Catalogue:
    """The served game with an opening's card, a line, and one of each that the player can't see."""
    cards = (_tap_card("rack"), _tap_card("veil", flag("never")), replace(_tap_card("haul"), passes=False),
             replace(line_of("dig", {"stone": 1}), stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(2)),)),
             replace(line_of("seam", {"stone": 1}), stretch=OPENING, when=flag("never")))
    words = tuple(line(f"name_{c.id}", f"card:{c.id}") for c in cards)
    where = {str(w.where): (w,) for w in words}
    screen = Screen("ui-words", f"skill:{SKILL}", ALWAYS, {"kind": "skill", "text": f"the {SKILL}"})
    return replace(GAME, cards={**GAME.cards, **{c.id: c for c in cards}}, lines={**GAME.lines, **where},
                   line_ids=GAME.line_ids | {w.id for w in words}, screens=(*GAME.screens, screen, Screen("ui-words", "item:stone", ALWAYS, {"kind": "item", "text": "the stone"}),
                                Screen("ui-words", "item:gem", ALWAYS, {"kind": "item", "text": "the gem"})),
                   effects={**GAME.effects, LIFT.id: LIFT}, stores=GAME.stores | {"stone", "gem"})


QUEUE_GAME = _queue_game()


def _lamp_game() -> Catalogue:
    """With `lamp`, which takes the player's own day until it is dark, and so is tapped and queued only until then."""
    takes = (Case(flag("dark"), {StoreId("ore"): Fraction(100)}), Case(ALWAYS, {StoreId("ore"): Fraction(100), OWN_DAYS: Fraction(1)}))
    lamp = replace(job("lamp", 1, stages=None), inputs=takes, stretch=OPENING)
    named = line("name_lamp", "card:lamp")
    return replace(QUEUE_GAME, cards={**QUEUE_GAME.cards, lamp.id: lamp}, lines={**QUEUE_GAME.lines, "card:lamp": (named,)},
                   line_ids=QUEUE_GAME.line_ids | {named.id})


LAMP_GAME = _lamp_game()


class Page:
    def __init__(self, town: Town, ore: int = 20) -> None:
        self.town = town
        town.serve(catalogue=QUEUE_GAME)
        town.begin(ore)
        self.view = town.open()["view"]

    def send(self, action: dict[str, Any]) -> Any:
        got = self.town.act(action, self.view["actions"])
        if got["kind"] == "view":
            self.view = got["view"]
        return got

    def dusk(self) -> None:
        with self.town.engine.begin() as conn:
            conn.execute(update(towns).values(state=encode(with_states(self.town.save(), dark=True))))
        self.view = self.town.open()["view"]

    def done(self, *actions: dict[str, Any]) -> dict[str, Any]:
        for action in actions:
            got = self.send(action)
            assert got["kind"] == "view", got
        return self.view


def _mix(mix: str, *cards: str) -> dict[str, Any]:
    return {"kind": "save_mix", "mix": mix, "name": "Mine", "parts": [{"kind": "card", "card": card, "share": 10_000} for card in cards]}


def _queue(*entries: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "set_queue", "queue": list(entries)}


def _tap(card: str, times: int = 1) -> dict[str, Any]:
    return {"kind": "tap", "card": card, "times": times}


def _run(card: str) -> dict[str, Any]:
    return {"kind": "run", "card": card, "times": 1}


def _named(rule: dict[str, Any], store: str) -> dict[str, Any]:
    return {**rule, "when": {**rule["when"], "name": store}}


def test_a_rule_that_taps_is_sent_and_shown_beside_one_with_a_mix(town: Town) -> None:
    page = Page(town)
    rules = [{"kind": "tap", "and_when": None, "when": LOW, "card": "rack"}, {"kind": "mix", "and_when": None, "when": {"kind": "otherwise"}, "mix": "mine"}]
    view = page.done(_mix("mine"), {"kind": "set_rules", "owner": "player", "rules": rules})
    shown = [_named({**rules[0], "name": "name_rack"}, "the ore"), rules[1]]
    assert view["days"][0]["rules"] == shown
    assert page.done(_queue())["days"][0]["rules"] == shown, "and it is still there when the view is read again"


def test_a_share_of_a_store_comes_back_from_the_save_as_it_was_sent(town: Town) -> None:
    page = Page(town)
    share = {"kind": "store", "store": "ore", "over": True, "comes_on": {"kind": "share", "share": 10_000}, "lets_go": {"kind": "share", "share": 5000}}
    rules = [{"kind": "tap", "and_when": None, "when": share, "card": "rack"}, {"kind": "mix", "and_when": None, "when": {**share, "over": False, "comes_on": {"kind": "share", "share": 2500}}, "mix": "mine"}]
    view = page.done(_mix("mine"), {"kind": "set_rules", "owner": "player", "rules": rules})
    assert view["days"][0]["rules"] == [_named({**rules[0], "name": "name_rack"}, "the ore"), _named(rules[1], "the ore")]
    assert [r.when for r in town.save().economy.days[PLAYER].rules] == [OnStore(StoreId("ore"), True, ShareMark(10_000), ShareMark(5000)), OnStore(StoreId("ore"), False, ShareMark(2500), ShareMark(5000))]


@pytest.mark.parametrize("rule", [{"kind": "tap", "when": {"kind": "otherwise"}, "card": "rack"},
                                  _named({"kind": "mix", "when": {"kind": "store", "store": "ore", "over": True, "comes_on": {"kind": "share", "share": 2}, "lets_go": {"kind": "share", "share": 1}}, "mix": "mine"}, "the ore"),
                                  {"kind": "tap", "when": LOW, "card": "rack", "name": "mine"},
                                  _named({"kind": "tap", "when": LOW, "card": "rack"}, "the ore"),
                                  _named({"kind": "mix", "when": LOW, "mix": "mine"}, "the ore"),
                                  _named({"kind": "mix", "when": {"kind": "season", "season_id": "still"}, "mix": "mine"}, "the still")])
def test_a_rule_takes_no_name_of_a_card_a_store_or_a_season_and_one_that_taps_a_stores_level_only(town: Town, rule: dict[str, Any]) -> None:
    page = Page(town)
    r = town.post("/act", {"after": page.view["actions"], "action": {"kind": "set_rules", "owner": "player", "rules": [rule]}})
    assert r.status_code == 422, r.text


def _as_sent(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What the page sends back of what it was shown: no names, and no count of work."""
    def bare(part: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in part.items() if k not in ("name", "done_work", "work", "left_s", "lacks", "kept_stores", "held", "all_day", "after_job", "answered")}
    return [{k: bare(v) if k in ("when", "until") else v for k, v in bare(row).items()} for row in rows]


def test_every_row_the_player_made_is_shown_and_sending_back_what_is_shown_changes_nothing(town: Town) -> None:
    page = Page(town)
    unseen = page.view
    assert "veil" not in str(unseen), "what the player hasn't named stays unseen"
    rules = [{"kind": "tap", "and_when": None, "when": LOW, "card": "veil"}, {"kind": "tap", "and_when": None, "when": LOW, "card": "rack"}]
    page.done({"kind": "set_rules", "owner": "player", "rules": rules})
    view = page.done(_queue(_tap("veil"), _tap("rack")))
    assert "veil" not in [c["card"] for c in view["cards"]]
    assert view["days"][0]["rules"] == [_named({**rules[0], "name": "name_veil"}, "the ore"), _named({**rules[1], "name": "name_rack"}, "the ore")]
    assert [(e["card"], e["name"]) for e in view["queued"]] == [("veil", "name_veil"), ("rack", "name_rack")]
    before = town.save().economy
    after = page.done({"kind": "set_rules", "owner": "player", "rules": _as_sent(view["days"][0]["rules"])},
                      _queue(*_as_sent(view["queued"])))
    now = town.save().economy
    assert (now.days, now.orders, after["queued"]) == (before.days, before.orders, view["queued"])


def test_a_stores_level_names_its_store_on_either_rule_though_the_store_is_not_on_screen(town: Town) -> None:
    page = Page(town)
    assert "gem" not in [s["store"] for s in page.view["stores"]]
    over = {**LOW, "store": "gem"}
    rules = [{"kind": "mix", "when": over, "mix": "mine"}, {"kind": "tap", "when": over, "card": "rack"}]
    [day] = page.done(_mix("mine"), {"kind": "set_rules", "owner": "player", "rules": rules})["days"][:1]
    assert [r["when"]["name"] for r in day["rules"]] == ["the gem", "the gem"]


def test_a_season_is_named_on_its_rule_and_one_with_no_word_has_no_name(town: Town) -> None:
    page = Page(town)
    season = replace(state("season", StateKind.CHOICE), values=("still", "drift"))
    town.serve(catalogue=replace(QUEUE_GAME, states={**QUEUE_GAME.states, season.id: season}))
    rules = [{"kind": "mix", "when": {"kind": "season", "season_id": value}, "mix": "mine"} for value in season.values]
    view = page.done(_mix("mine"), {"kind": "set_rules", "owner": "player", "rules": rules})
    assert [r["when"]["name"] for r in view["days"][0]["rules"]] == ["the still", None]


def test_a_rule_on_a_store_the_game_no_longer_has_is_left_out(town: Town) -> None:
    page = Page(town)
    rules = [{"kind": "mix", "and_when": None, "when": {**LOW, "store": "gem"}, "mix": "mine"}, {"kind": "mix", "and_when": None, "when": {"kind": "otherwise"}, "mix": "mine"}]
    page.done(_mix("mine"), {"kind": "set_rules", "owner": "player", "rules": rules})
    town.serve(catalogue=replace(QUEUE_GAME, stores=QUEUE_GAME.stores - {"gem"},
                                 screens=tuple(s for s in QUEUE_GAME.screens if s.id != "item:gem")))
    assert town.open()["view"]["days"][0]["rules"] == [rules[1]]


def test_the_queue_is_sent_whole_and_shown_in_its_order_with_names(town: Town) -> None:
    page = Page(town)
    sent: list[dict[str, Any]] = [_run("dig"), _tap("rack", 2),
            {"kind": "mix", "mix": "mine", "until": {"kind": "store", "store": "ore", "level_units": 90 * 10**9}},
            {"kind": "mix", "mix": "mine", "until": {"kind": "share", "store": "ore", "share": 5000}},
            {"kind": "mix", "mix": "mine", "until": {"kind": "skill", "skill": SKILL, "level": 3}}]
    view = page.done(_mix("mine"), _queue(*sent))
    ore = {"store": "ore", "name": "the ore"}
    mine: dict[str, object] = {"mix": "mine", "name": "Mine", "cant_start": False, "job": None, "lacks": [], "held": None}
    [short] = view["queued"][1].pop("lacks")
    assert (short["store"], short["need_units"]) == ("ore", 360000000) and short["have_units"] < short["need_units"]
    assert view["queued"] == [
        {"kind": "run", "card": "dig", "name": "name_dig", "done_work": 0, "work": 7200, "left_s": 7200, "times": 1, "before_rules": False, "after_job": None, "lacks": [], "kept_stores": [], "held": None},
        {"kind": "tap", "card": "rack", "name": "name_rack", "times": 2, "before_rules": False, "after_job": None, "answered": False, "all_day": False, "left_s": None, "kept_stores": [], "held": None},
        {"kind": "mix", **mine, "until": {"kind": "store", **ore, "level_units": 90 * 10**9}},
        {"kind": "mix", **mine, "until": {"kind": "share", **ore, "share": 5000}},
        {"kind": "mix", **mine, "until": {"kind": "skill", "skill": SKILL, "name": f"the {SKILL}", "level": 3}}]
    assert [e["card"] for e in page.done(_queue())["queued"]] == ["dig"], "the one under way stays, whatever is sent"


def test_the_view_says_which_entry_the_hands_are_on_and_how_much_of_a_run_is_done(town: Town) -> None:
    page = Page(town)
    view = page.done(_mix("mine"), _queue({"kind": "mix", "mix": "mine", "until": {"kind": "share", "store": "ore", "share": 10000}}))
    assert view["queued_on"] == 0, "a mix at the head runs"
    assert page.done(_queue())["queued_on"] is None
    assert page.done(_queue(_run("dig")))["queued_on"] == 0
    town.game.clock.tick(3600)
    page.view = town.open()["view"]
    [run] = page.view["queued"]
    assert (run["done_work"], run["work"], page.view["queued_on"]) == (3600, 7200, 0)


def test_a_mix_under_a_rule_with_a_condition_is_not_what_the_hands_are_on(town: Town) -> None:
    page = Page(town)
    view = page.done(_mix("mine", "dig"), {"kind": "set_rules", "owner": "player", "rules": [{"kind": "mix", "when": HOLDS, "mix": "mine"}]},
                     _queue({"kind": "mix", "mix": "mine", "until": {"kind": "share", "store": "ore", "share": 10000}}))
    assert len(view["queued"]) == 1 and view["queued_on"] is None


@pytest.mark.parametrize(("why", "action"), [
    ("queue_full", _queue(*(_tap("rack") for _ in range(65)))),
    ("unknown_card", _queue(_tap("nothing"))),
    ("gone", _queue({"kind": "mix", "mix": "nothing", "until": {"kind": "store", "store": "ore", "level_units": 1}})),
    ("bad_shape", _queue(_tap("dig"))),
    ("queued", {"kind": "delete_mix", "mix": "mine"}),
])
def test_each_refusal_of_the_queue_comes_out_by_its_name(town: Town, why: str, action: dict[str, Any]) -> None:
    page = Page(town)
    page.done(_mix("mine"), _queue({"kind": "mix", "mix": "mine", "until": {"kind": "share", "store": "ore", "share": 10000}}))
    got = page.send(action)
    assert (got["kind"], got["why"]) == ("refused", why), got


def test_a_card_says_how_it_can_be_queued(town: Town) -> None:
    said = {c["card"]: c["queue_as"] for c in Page(town).view["cards"]}
    assert (said["rack"], said["dig"], said["chore"]) == ("tap", "run", "tap")


@pytest.mark.parametrize(("ore", "on"), [(20, None), (200, 0)])
def test_a_tap_at_the_head_of_the_queue_has_the_hands_once_its_store_is_there(town: Town, ore: int, on: int | None) -> None:
    """`haul` is worked by hand: one that passes by itself has no hands on it."""
    assert Page(town, ore).done(_queue(_tap("haul")))["queued_on"] == on


def test_the_places_of_the_rules_passed_over_count_the_rules_that_tap(town: Town) -> None:
    under = {**LOW, "comes_on": {"kind": "units", "units": 100 * 10**9}, "lets_go": {"kind": "units", "units": 100 * 10**9}}
    rules = [{"kind": "tap", "when": LOW, "card": "rack"}, {"kind": "tap", "when": under, "card": "seam"},
             {"kind": "mix", "when": {"kind": "otherwise"}, "mix": "mine"}]
    [day] = Page(town).done(_mix("mine", "dig"), {"kind": "set_rules", "owner": "player", "rules": rules})["days"][:1]
    assert (day["passed"], day["running"]) == ([1], "mine")


def _lamp_page(town: Town) -> Page:
    page = Page(town)
    town.serve(catalogue=LAMP_GAME)
    page.view = town.open()["view"]
    return page


def _rules(*rules: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "set_rules", "owner": "player", "rules": list(rules)}


def _refused(page: Page, why: str, action: dict[str, Any]) -> None:
    got = page.send(action)
    assert (got["kind"], got.get("why")) == ("refused", why), got


LAMP_TAP = _tap("lamp")


def test_a_queued_card_that_can_no_longer_be_tapped_stays_and_can_be_put_in_a_new_order(town: Town) -> None:
    page = _lamp_page(town)
    page.done(_queue(LAMP_TAP, _tap("rack")))
    page.dusk()
    assert [c["queue_as"] for c in page.view["cards"] if c["card"] == "lamp"] in ([], [None])
    page.done(_queue(_tap("rack"), LAMP_TAP))
    assert town.save().economy.orders.queue == (QueuedTap(CardId("rack")), QueuedTap(CardId("lamp")))


@pytest.mark.parametrize("rows", [(_run("lamp"),), (LAMP_TAP, LAMP_TAP)])
def test_a_queue_row_changed_or_sent_once_more_than_it_is_saved_is_new(town: Town, rows: tuple[dict[str, Any], ...]) -> None:
    page = _lamp_page(town)
    page.done(_queue(LAMP_TAP))
    page.dusk()
    _refused(page, "gone", _queue(*rows))
    page.done(_queue(LAMP_TAP))


def test_a_count_higher_than_the_saved_one_is_no_new_row(town: Town) -> None:
    """It may have gone down since the page was read, and that list is taken."""
    page = _lamp_page(town)
    page.done(_queue(LAMP_TAP))
    page.dusk()
    page.done(_queue(_tap("lamp", 2)))
    assert town.save().economy.orders.queue == (QueuedTap(CardId("lamp"), times=2),)


def test_a_queue_row_that_was_never_saved_is_refused_after_dusk(town: Town) -> None:
    page = _lamp_page(town)
    page.dusk()
    _refused(page, "gone", _queue(LAMP_TAP))


def _until(level: int) -> dict[str, Any]:
    return {"kind": "mix", "mix": "mine", "until": {"kind": "store", "store": "ore", "level_units": level}}


def test_a_queued_mix_that_took_a_later_card_since_stays_and_its_row_can_be_changed(town: Town) -> None:
    page = Page(town)
    page.done(_mix("mine"), _queue(_until(10**12), _tap("rack")))
    page.done({**_mix("mine"), "parts": [{"kind": "card", "card": "chore", "share": 1000}]})
    page.done(_queue(_until(10**12 + 1)))
    page.done(_queue(_tap("rack"), _until(10**12)))


def test_a_queued_run_is_the_saved_one_however_much_of_it_is_done(town: Town) -> None:
    page = Page(town)
    run = _run("dig")
    page.done(_queue(run, _tap("rack")))
    town.game.clock.tick(3600)
    later = replace(QUEUE_GAME.cards[CardId("dig")], stretch="later")
    town.serve(catalogue=replace(QUEUE_GAME, cards={**QUEUE_GAME.cards, later.id: later}))
    page.view = town.open()["view"]
    view = page.done(_queue(_tap("rack"), run))
    assert [e.get("done_work") for e in view["queued"]] == [3600, None], "the one under way stays in front"
    assert [e.get("done_work") for e in page.done(_queue(run, run))["queued"]] == [3600, 0]


RULE: dict[str, Any] = {"kind": "tap", "when": {**LOW, "comes_on": {"kind": "units", "units": 10}, "lets_go": {"kind": "units", "units": 20}}, "card": "lamp"}
OTHER = {"kind": "tap", "when": LOW, "card": "rack"}


def test_a_rule_on_a_card_that_can_no_longer_be_tapped_stays_and_can_be_put_in_a_new_order(town: Town) -> None:
    page = _lamp_page(town)
    page.done(_rules(RULE, OTHER))
    page.dusk()
    view = page.done(_rules(OTHER, RULE))
    assert [r["card"] for r in view["days"][0]["rules"]] == ["rack", "lamp"]
    assert [r.card for r in town.save().economy.days[PLAYER].rules if isinstance(r, TapRule)] == ["rack", "lamp"]


def _changed(**when: Any) -> dict[str, Any]:
    return {**RULE, "when": {**RULE["when"], **when}}


@pytest.mark.parametrize("rows", [(_changed(store="stone"),), (_changed(over=True, comes_on={"kind": "units", "units": 30}),), (_changed(comes_on={"kind": "units", "units": 11}),),
                                  (_changed(lets_go={"kind": "units", "units": 21}),), (RULE, RULE)])
def test_a_rule_changed_in_any_field_or_sent_once_more_than_it_is_saved_is_new(town: Town, rows: tuple[dict[str, Any], ...]) -> None:
    page = _lamp_page(town)
    page.done(_rules(RULE))
    page.dusk()
    _refused(page, "gone", _rules(*rows))
    page.done(_rules(RULE))
