"""The first scenes after the opening, in the real game over HTTP and a real Postgres, each request made from the view before it."""
import pytest
from sqlalchemy import update

from ashfall_app.db.tables import towns
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.sides import words
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import Refusal, SceneShown, Send
from ashfall_app.game.api import act, new_save, view, visit
from ashfall_app.game.save import Save, encode
from ashfall_app.game.show.own import OWN_WORDS
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.saves.towns.conftest import Town
from tests.story.conftest import made

__all__ = ["made"]


@pytest.fixture(scope="module")
def over(made: Catalogue) -> Save:
    """The opening has just ended."""
    return past_opening(new_save(made, 1, 75600), made)


@pytest.fixture(scope="module")
def asked(made: Catalogue, over: Save) -> Save:
    """Played on by the engine alone until a question stands."""
    save = over
    sent = act(save, made, save.economy.time, Send(CardId("walk_edge"), ()), save.actions)
    assert not isinstance(sent, Refusal)
    save = sent.save
    while not view(save, made).questions:
        if save.story.unshown:
            told = act(save, made, save.economy.time, SceneShown(save.story.unshown[0].beat), save.actions)
            assert not isinstance(told, Refusal)
            save = told.save
        else:
            save = visit(save, made, save.economy.time + 6 * HOUR, True).save
    return save


def put(town: Town, made: Catalogue, save: Save) -> None:
    town.serve(catalogue=made)
    town.post("", {"second_of_day": 75600})
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(save)))


def test_a_town_past_its_opening_is_played_to_its_first_question(town: Town, made: Catalogue, over: Save):
    put(town, made, over)
    began = town.open()["view"]
    assert (began["scene"], began["questions"], began["actions"]) == (None, [], 0)
    assert began["town"] in {case.value for s in made.screens if s.kind == "pages" and s.id == "town" for case in words(s.fields["name"])}
    assert {w["word"] for w in began["own_words"]} == set(OWN_WORDS)
    card = next(c["card"] for c in began["cards"] if c["one_tap"] == "start")
    v = town.act({"kind": "send", "card": card, "person_ids": []}, 0)["view"]
    played = list[str]()
    while not v["questions"]:
        if v["scene"]:
            played.append(v["scene"]["scene_id"])
            v = town.act({"kind": "scene_shown", "scene_id": played[-1]}, v["actions"])["view"]
        else:
            town.game.clock.tick(6 * HOUR)
            v = town.open()["view"]
        assert len(played) < 6
    assert played and v["questions"][0]["paragraphs"]


def test_its_first_question_is_answered_and_the_town_opened_again(town: Town, made: Catalogue, asked: Save):
    put(town, made, asked)
    v = town.open()["view"]
    first = v["questions"][0]
    answer = next(a["answer"] for a in first["answers"] if a["blocked"] is None)
    v = town.act({"kind": "answer", "question": first["question"], "answer": answer}, v["actions"])["view"]
    assert v["talk"] and first["question"] not in {q["question"] for q in v["questions"]}
    again = town.open()["view"]
    assert [x["line"] for x in again["talk"]] == [x["line"] for x in v["talk"]] and again["actions"] == v["actions"]

