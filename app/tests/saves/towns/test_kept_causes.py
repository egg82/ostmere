"""Under each line of the chronicle stands what brought it, where that is a card or an answer (SC52): its written name, kept with
the line as it was said. A line that nothing of the kind brought says none, and so does one from before causes were kept."""
import json

from sqlalchemy import select, update

from ashfall_app.db.tables import town_said
from tests.saves.towns.conftest import NO, SHOWN, Town
from tests.saves.towns.test_kept_read import day, two_days
from tests.saves.towns.test_kept_lines import kept, read


def by(town: Town) -> dict[str, tuple[str, str] | None]:
    """What the page is told brought each line, over every day."""
    return {x["line"]: x["brought_by"] and (x["brought_by"]["to"], x["brought_by"]["words"])
            for d in town.save().page.days for x in day(town, f"said_{d}").json()["said"]}


def test_a_scene_a_card_brought_and_a_finished_cards_words_name_the_card(town: Town):
    two_days(town)
    assert by(town) == {"gives": ("card", "name_wall"), "then": ("card", "name_wall"), "chat": None, "home_first": None,
                        "walked": ("card", "name_path")}


def test_a_reply_names_the_answer_that_brought_it(town: Town):
    read(town)
    town.reads(town.act(NO, 1))
    assert by(town)["replied"] == ("question", "button_no")


def test_a_line_kept_before_causes_were_has_none(town: Town):
    two_days(town)
    with town.engine.begin() as conn:
        for row in conn.execute(select(town_said)).all():
            old = json.loads(row.line)
            old.pop("by", None)
            conn.execute(update(town_said).where(town_said.c.id == row.id).values(line=json.dumps(old)))
    assert set(by(town).values()) == {None} and len(by(town)) == len({x["line"] for x in kept(town)})


def test_what_brought_a_line_adds_no_line(town: Town):
    read(town)
    for _ in range(2):
        town.reads(town.act(NO, 1))
    town.act(SHOWN, 0)
    assert [x["line"] for x in kept(town)] == ["gives", "then", "chat", "replied"]
