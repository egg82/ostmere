"""EN73 on the real catalogue: every name a sum has is worked out or owed by a later item, and where no run can change a number the
game and the sheets' own reader (tools/reset_sheets/sums/values.py) give the same one."""
import re
from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest
from sums.values import value
from test_catalogue_sums import index
from tests.game.past_opening import past_opening
from tests.story import small as story

from ashfall_app.design.cards import SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, OutcomeId, PersonId
from ashfall_app.design.saying.sums import READ, Answer, NoNumber, comes_to, supposed
from ashfall_app.design.saying.words import words
from ashfall_app.design.sum_language import Num, Ref, nodes
from ashfall_app.economy.saying.named import NAMED
from ashfall_app.economy.saying.numbers import HEADS, KINDS
from ashfall_app.economy.cardlife.odds import percents
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.economy.steps import odds
from ashfall_app.engine.core.ids import CardId, OfferId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import GAME, OWED, SEASONS, WHO, numbers, owed, spoken
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.story.lines import BY_CARD, UNKNOWN, worth
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Since

STORY = {"away", "gives", "takes", *READ}


def refs(book: Catalogue) -> dict[str, Ref]:
    return {n.text: n for s in book.sums.values() for n in nodes(s.body) if isinstance(n, Ref)}


def sourced(ref: Ref) -> bool:
    if ref.text in BY_CARD:
        return True
    if ref.kind in ("game", "people"):
        return ref.parts[0] in ({*GAME, *SEASONS, *NAMED, *WHO} if ref.kind == "game" else HEADS)
    return ref.kind in STORY or ref.kind in KINDS


def goes_by_the_party(book: Catalogue, ref: Ref) -> bool:
    """A chance on a card whose outcomes a run changes, by who goes or how it is set. The sheets' reader overlooks that."""
    return ref.kind == "odds" and any(o.when != ALWAYS for o in book.cards[CardId(ref.parts[0])].outcomes)


def test_every_name_has_one_source_or_one_item_that_owes_it(made: Catalogue) -> None:
    found = refs(made)
    assert len(found) > 1000
    assert [text for text, ref in found.items() if not sourced(ref) and owed(ref) is None] == []
    assert [text for text, ref in found.items() if ref.kind in ("game", "people") and sourced(ref) and owed(ref) is not None] == []


def test_what_is_owed_is_said_by_some_line_and_owed_once(made: Catalogue) -> None:
    names = [name for each in OWED.values() for name in each]
    used = {ref.text for ref in refs(made).values()} | {f"{ref.kind}:" for ref in refs(made).values()}
    assert len(names) == len(set(names))
    assert set(names) <= used


def test_a_number_no_run_changes_is_the_one_the_sheets_reader_gives(made: Catalogue) -> None:
    save, sheets, seen, wrong = new_save(made, 7, 20 * 3600), index(), 0, list[str]()
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())
    for text, ref in refs(made).items():
        if ref.kind in STORY or owed(ref) is not None or goes_by_the_party(made, ref) or (want := value(ref, sheets)) is None:
            continue
        seen += 1
        try:
            got = comes_to(ref, facts, ask, lambda state, value: "")
        except NoNumber as why:
            wrong.append(f"{text}: none, {why}")
            continue
        assert isinstance(got, Fraction)
        if abs(float(got) - want) > 0.01:
            wrong.append(f"{text}: {float(got)} for {want}")
    assert seen > 500
    assert wrong == []
    assert comes_to(Num("0.5"), facts, ask, lambda state, value: "") == Fraction(1, 2)


def test_the_towns_named_numbers_are_worked_out_from_the_real_sheets(made: Catalogue) -> None:
    save = past_opening(new_save(made, 7, 20 * 3600), made)

    def asked(name: str, **states: str) -> Answer:
        at = story.with_states(save, **states)
        cards = {**at.economy.cards, CardId("seed_ground"): CardState(stage=1)}
        at = replace(at, economy=replace(at.economy, cards=cards))
        kept = facts_of(at, made, Seam())
        assert isinstance(kept, KeptFacts)
        return numbers(at, made, Seam())(kept)(Ref("game", (name,), f"game:{name}"))
    assert [asked(n) for n in ("beds_planted", "fire_burn_night")] == [0, 24]
    assert [asked("bed_beds", mary_digs=way, o_mary=said) for way, said in (("stone", "stone"), ("stream", "stream"), ("stream", "left"))] == [
        2, 3, 2]


def test_the_roofs_still_to_steepen_are_all_of_the_stages_before_any_is_built(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    found = [s.body for s in made.sums.values() if {n.text for n in nodes(s.body) if isinstance(n, Ref)} == {
        "stages:steep_roofs", "stage:steep_roofs"}]
    assert [comes_to(body, facts, numbers(save, made, Seam()), lambda state, value: "") for body in found] == [4]


def test_en156_one_page_paid_with_a_supper_is_its_own_row(made: Catalogue) -> None:
    save = story.with_states(new_save(made, 7, 20 * 3600), o_far="supper", lost_supper=True)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    row = next(s for s in made.screens if s.id == "value:work_paid=o_far")
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("pages_gone", "great_workings")] == ["one page", row.fields["text"]]


@pytest.mark.parametrize("first", range(4))
def test_r439_however_the_workings_were_paid_the_pages_line_counts_by_the_three_flags(made: Catalogue, first: int) -> None:
    """Every way to pay for the three, a part for each answer to the first."""
    line = next(x for each in made.lines.values() for x in each if x.id == "hand.price.page_before")
    ways = [[{s: to.value for s, to in a.sets.items() if isinstance(to, SetTo) and (s == o or s.startswith("lost_"))}
             for a in made.questions[OfferId(o)].answers] for o in ("o_page", "o_far", "o_cold_page")]
    assert len(ways[0]) == 4
    paid, new = set[int](), new_save(made, 7, 20 * 3600)
    for chosen in product(ways[0][first:first + 1], *ways[1:]):
        save = story.with_states(new, **{str(s): v for way in chosen for s, v in way.items()})
        facts = facts_of(save, made, Seam())
        assert isinstance(facts, KeptFacts)
        gone = sum(facts.value((Fact.STATE, f"lost_{p}")) is True for p in ("supper", "mark", "bowl"))
        assert (facts.value((Fact.STATE, "page_paid_before")) is True) is (gone > 0), chosen
        if gone:
            work = Working(save.story, made, facts, since(save.calendar), numbers(save, made, Seam()))
            pages, works = (worth(work, line, line.blanks[b], {}, (), "so ") for b in ("pages", "work"))
            assert (pages, works.count(" and to ") + 1) == (f"{words(Fraction(gone))} page{'s' * (gone > 1)}", len(
                [way for way in chosen if any(str(s).startswith("lost_") for s in way)])), chosen
            paid.add(gone)
    assert paid == ({1, 2, 3} if any(str(s).startswith("lost_") for s in ways[0][first]) else {1, 2})


def test_r456_the_days_that_go_by_what_is_in_the_store_reckon_nothing_coming_in(made: Catalogue) -> None:
    line = next(x for each in made.lines.values() for x in each if x.id == "valley_night.9.0")
    save = new_save(made, 7, 20 * 3600)
    cards = {**save.economy.cards, CardId("cook_pot"): CardState(stage=1)}
    stores = {**save.economy.stores, StoreId("meals"): Segment(0, units(600), 0, None)}
    save = replace(save, economy=replace(save.economy, cards=cards, stores=stores))
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())
    eating = ask(facts)(Ref("people", ("eating",), "people:eating"))
    assert isinstance(eating, Fraction) and eating > 0
    said = worth(Working(save.story, made, facts, since(save.calendar), ask), line, line.blanks["a"], {}, (), "last us ")
    assert said == words(Fraction(600 // (6 * eating)))


@pytest.mark.parametrize("card,line_id,fought", [("ounce_hunt", "text_ounce_hunt", ()), ("fight_boar", "card_fight_boar.2", ("you",))])
def test_the_odds_a_line_says_are_the_ones_the_card_shows(made: Catalogue, card: str, line_id: str, fought: tuple[str, ...]) -> None:
    """`odds:` with and without a party supposed, over the lines that say them."""
    line = next(x for each in made.lines.values() for x in each if x.id == line_id)
    save = past_opening(new_save(made, 7, 20 * 3600), made)
    cards = {**save.economy.cards, CardId(card): CardState(next_party=tuple(PersonId(p) for p in fought))}
    save = replace(save, economy=replace(save.economy, cards=cards))
    said = spoken(save, made, line, Seam())
    assert UNKNOWN not in said
    if not fought:
        whole, hurt = (o.odds for o in made.cards[CardId(card)].outcomes if o.id in (
            "the den is empty and everybody comes home whole", "Sybil comes home hurt"))
        assert [int(n) for n in re.findall(r"(\d+)%", said)] == [round(c[size].value * 100) for size in (0, 1) for c in (whole, hurt)]
    if fought:
        out = Trip((PersonId("you"),), (), save.economy.time, save.economy.time, {})
        locked = {**cards, CardId(card): CardState(trip=out, chances=((OutcomeId("scattered"), 1), (OutcomeId("other"), 3)))}
        assert "25%" in spoken(replace(save, economy=replace(save.economy, cards=locked)), made, line, Seam())
        shown = odds(save.economy, made, facts_of(save, made, Seam()), CardId(card), tuple(PersonId(p) for p in fought))
        figures = dict(zip((o for o, _ in shown.chances), percents(tuple(c for _, c in shown.chances)), strict=True))
        assert f"{figures[OutcomeId('scattered')]}%" in said, said


def test_what_act_iiis_lines_count_from_the_story(made: Catalogue) -> None:
    """The days a run takes and since somebody came, and a gift to the nearest ten."""
    lines = {str(x.id): x for each in made.lines.values() for x in each}
    save = new_save(made, 7, 20 * 3600)
    assert UNKNOWN in spoken(save, made, lines["two_notches.2"], Seam())
    came = Since(since(save.calendar).dawn - 80, 0)
    save = replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("walk_in"): came}))
    assert spoken(save, made, lines["two_notches.2"], Seam()) == "Seventy-seven. Seventy-eight. Seventy-nine. Eighty-one."
    assert "nine days" in spoken(save, made, lines["william_west.5"], Seam())
    gift = made.questions[OfferId("o_far_table")].answers
    first = next(a for a in gift if a.id == "broken").gives[0].amount
    said = [spoken(save, made, lines[x], Seam()) for x in ("card_far_table_broken", "card_far_table_broken.v2")]
    assert first == 1632 and all("1630" in each for each in said), said


def test_odds_that_suppose_how_many_go_work_out_no_town(made: Catalogue, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each line that supposes something reads facts of its own, so a town settled for each of them was half of a late view."""
    save = past_opening(new_save(made, 7, 20 * 3600), made)
    facts, ask = facts_of(save, made, Seam()), numbers(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    counted = [ref for ref in refs(made).values() if ref.kind == "odds" and any(a.name is None for a in ref.assume)]

    def settled(_: Loop) -> None:
        pytest.fail("a town was worked out")

    monkeypatch.setattr(Loop, "now", settled)
    for ref in counted:
        try:
            ask(facts.supposing(supposed(ref)))(ref)
        except NoNumber:
            pass
    assert len(counted) > 5
