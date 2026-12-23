"""The recorded opening is whole and in order: a later test that plays it on the new engine can trust every row."""
import pytest

from tests.game.opening.plays import Row, end, heads, own, records, rows

PLAYS = ("base", "no_sit_up", "fireback_first", "she_goes", "woodstack_first", "woodstack_first_she_goes")
CAUSE = ("done", "trigger", "opens", "level", "chip", "beat", "line")
"""The order of the rows that one moment of the game brings."""


def bare(r: Row) -> Row:
    return {k: v for k, v in r.items() if k not in ("play", "n")}


def of(play: str, kind: str) -> list[Row]:
    return [r for r in rows(play) if r["kind"] == kind]


def test_every_play_is_there_once() -> None:
    assert [r["play"] for r in records() if r["kind"] == "play"] == list(PLAYS)
    assert not heads()["base"]["differs"] and all(heads()[p]["differs"] for p in PLAYS[1:])


@pytest.mark.parametrize("play", PLAYS)
def test_no_row_is_missing(play: str) -> None:
    assert [r["n"] for r in rows(play)] == list(range(heads()[play]["rows"]))


@pytest.mark.parametrize("play", PLAYS)
def test_rows_are_in_the_order_they_happened(play: str) -> None:
    times = [r["at"] for r in rows(play)]
    assert times == sorted(times) and times[0] == 0
    for a, b in zip(rows(play), rows(play)[1:], strict=False):
        if a["at"] == b["at"] and "act" not in (a["kind"], b["kind"]) and a["kind"] != "line":
            assert CAUSE.index(a["kind"]) <= CAUSE.index(b["kind"]), (a, b)


@pytest.mark.parametrize("play", PLAYS[1:])
def test_a_play_leaves_base_at_its_first_row(play: str) -> None:
    at: int = heads()[play]["starts_as_base_for"]
    assert bare(own(play)[0]) != bare(own("base")[at])


@pytest.mark.parametrize("play", PLAYS)
def test_what_happens_once_is_told_once(play: str) -> None:
    for kind in ("trigger", "opens", "beat"):
        told = [(r["id"], r.get("what")) for r in of(play, kind)]
        assert told and len(told) == len(set(told))
    assert all("wants" in r for r in of(play, "trigger"))


@pytest.mark.parametrize("play", PLAYS)
def test_the_hand_over_is_the_last_thing(play: str) -> None:
    (news,) = (r for r in of(play, "opens") if r["id"] == "cart_news")
    assert news["at"] == rows(play)[-1]["at"] == end(play)["at"]
    assert of(play, "beat")[-1]["id"] == "B4"


@pytest.mark.parametrize("play", PLAYS)
def test_what_is_handed_over_is_what_the_rows_led_to(play: str) -> None:
    last = end(play)
    finishes: dict[str, list[int]] = {}
    for r in of(play, "done"):
        finishes.setdefault(r["id"], []).append(r["n_done"])
    assert set(finishes) == set(last["done"])
    for card, (count, cap) in last["done"].items():
        assert finishes[card] == (list(range(1, count + 1)) if cap is not None else [1]), card
    assert {f"{r['what']}:{r['id']}" for r in of(play, "opens") if r["what"] in ("feature", "action", "answer")} == set(last["has"])
    assert {skill: max([1, *(r["level"] for r in of(play, "level") if r["id"] == skill)]) for skill in last["levels"]} == last["levels"]
    on = {r["id"]: r["on"] for r in of(play, "chip")}
    assert {c for c, shown in on.items() if shown} == set(last["chips"])
