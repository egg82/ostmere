"""Each need that is on is told with its label, what it costs and its tone, in main's order, and only once it has opened."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import StateId
from ashfall_app.design.opening.needs import Need, NeedTold, Tone
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.economy.state import CardState
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save
from ashfall_app.game.told import Beside, FeltOutView, FeltView, LinkTo
from tests.api.reset.view_made import made_view
from tests.game.joined import book, start
from tests.game.opening.player import begun, catalogue
from tests.story.small import flag

COLD = FeltView(StateId("cold"), "cold", "-20% hands speed", Tone.COLD)
HUNGRY = FeltView(StateId("hungry"), "hungry", "+50% energy drain", Tone.HUNGRY,
                  brought=FeltOutView("You haven't had enough to eat.", None))
TIRED = FeltView(StateId("tired"), "tired", "-50% hands speed", Tone.TIRED,
                  brought=FeltOutView("You've been on your feet too long without a rest.", None))


def small() -> Catalogue:
    def need(name: str, opens: str, by: Fraction, tone: Tone) -> Need:
        return Need(StoreId(f"{name}_store"), told=NeedTold(StateId(name), flag(opens), tone, by))

    def word(kind: str, name: str, text: str) -> Screen:
        return Screen("ui-words", f"{kind}:{name}", ALWAYS, {"text": text})

    page = Screen("pages", "town", ALWAYS, {"name": "the town"})
    words = [word("need", n, f"{n} word") for n in ("wet", "sore")] + [word("need_cost", n, "{pct} pace") for n in ("wet", "sore")]
    return replace(book(), needs=(need("wet", "roof", Fraction(3, 4), Tone.COLD), need("sore", "bench", Fraction(5, 4), Tone.TIRED)), screens=(page, *words))


def told(catalogue: Catalogue, **states: bool) -> list[tuple[str, str, str]]:
    save = start(catalogue)
    save = replace(save, story=replace(save.story, states={**save.story.states, **states}))
    return [(f.state, f.name, f.cost) for f in view(save, catalogue).felt]


def test_a_need_is_told_while_it_is_on_and_has_opened_in_the_records_order() -> None:
    town, wet, sore = small(), ("wet", "wet word", "-25% pace"), ("sore", "sore word", "+25% pace")
    assert told(town, wet=True, sore=True, roof=True, bench=True) == [wet, sore]
    assert told(town, wet=True, sore=True, bench=True) == [sore], "on, and not opened"
    assert told(town, sore=True, roof=True, bench=True) == [sore], "opened, and not on"


def test_the_wire_has_each() -> None:
    sent = wire_view(replace(made_view(), felt=(COLD, TIRED))).model_dump(mode="json")["felt"]
    assert sent == [{"need": "cold", "name": "cold", "costs_now": "-20% hands speed", "tone": "cold", "need_out": None, "brought": None, "helps": [], "waiting": [], "new_rule": None},
                    {"need": "tired", "name": "tired", "costs_now": "-50% hands speed", "tone": "tired", "need_out": None,
                     "brought": {"text": "You've been on your feet too long without a rest.", "leads": None}, "helps": [], "waiting": [], "new_rule": None}]


def low(save: Save, *stores: str) -> Save:
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **{StoreId(s): Segment(save.economy.time, 0, 0) for s in stores}}))


def test_the_real_openings_three() -> None:
    made = catalogue()[0]
    save = advance(low(begun(made).save, "warmth", "fullness", "energy"), made, 1).save
    assert view(save, made).felt == (HUNGRY, TIRED), "nobody has lit the fire, so cold hasn't opened"
    lit = replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("strike_fire"): CardState(stage=1)}))
    out = "the fire's out: it takes 6 dry wood to light"
    cold = replace(COLD, need_out=FeltOutView(out, None), brought=FeltOutView(out, Beside(LinkTo.STORE, "dry_wood")))
    assert view(lit, made).felt == (cold, HUNGRY, TIRED)
