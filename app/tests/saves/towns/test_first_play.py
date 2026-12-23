"""The first scenes after the opening, in the real game over HTTP and a real Postgres, each request made from the view before it."""
from sqlalchemy import update

from ashfall_app.db.tables import towns
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.sides import words
from ashfall_app.game.save import encode
from ashfall_app.game.show.own import OWN_WORDS
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.saves.towns.conftest import Town
from tests.story.conftest import made

__all__ = ["made"]


def test_a_town_past_its_opening_is_played_to_its_first_answer_and_opened_again(town: Town, made: Catalogue):
    town.serve(catalogue=made)
    town.post("", {"second_of_day": 75600})
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(past_opening(town.save(), made))))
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
    asked = v["questions"][0]
    answer = next(a["answer"] for a in asked["answers"] if a["blocked"] is None)
    v = town.act({"kind": "answer", "question": asked["question"], "answer": answer}, v["actions"])["view"]
    assert v["talk"] and asked["question"] not in {q["question"] for q in v["questions"]}
    again = town.open()["view"]
    assert [x["line"] for x in again["talk"]] == [x["line"] for x in v["talk"]] and again["actions"] == v["actions"]

