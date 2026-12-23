"""A card with a roll, of the real sheets, over HTTP and a real Postgres: asked about, sent, the clock moved on, and opened."""
from dataclasses import replace
from time import process_time

from sqlalchemy import update

from ashfall_app.db.tables import towns
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import SetTo
from ashfall_app.design.ids import BeatId, PersonId, StateId, StretchId
from ashfall_app.economy.cards import state_of
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.saves.towns.conftest import Town
from tests.story.conftest import made
from tests.story.small import with_states

__all__ = ["made"]
HUNT = CardId("hunt_wolf")


def ready(made: Catalogue) -> Save:
    """A game past its opening, moved to where the hunt is on the board."""
    save = past_opening(new_save(made, 7, 20 * HOUR), made)
    story = replace(save.story, opened=save.story.opened | {StretchId("i-2")}, seen={**save.story.seen, BeatId("CO2"): Since(0, 0)})
    return settled(with_states(replace(save, story=story), martin_is="town"), made, Seam())


def test_a_hunt_is_asked_about_sent_and_opened_a_day_later_in_under_two_seconds_of_cpu(town: Town, made: Catalogue):
    town.serve(catalogue=made)
    town.post("", {"second_of_day": 75600})
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(ready(made))))
    town.open()

    started = process_time()
    asked = town.post("/party", {"after": 0, "card": HUNT, "person_ids": ["player"]}).json()
    sent = town.act({"kind": "send", "card": HUNT, "person_ids": ["player"]}, 0)
    gone = state_of(town.save().economy, HUNT)
    town.game.clock.tick(24 * HOUR)
    opened = town.open()
    took = process_time() - started

    assert asked["kind"] == "party" and asked["party"]["blocked"] is None and sent["kind"] == opened["kind"] == "view"
    assert gone.trip and gone.trip.people == (PersonId("player"),)
    assert sum(n for _, n in gone.chances) > 0 and len(gone.chances) == len(made.cards[HUNT].outcomes)
    after, came = town.save(), {o.sets[StateId("hunt_went")] for o in made.cards[HUNT].outcomes}
    assert state_of(after.economy, HUNT).trip is None and state_of(after.economy, HUNT).stage == gone.stage + 1
    assert SetTo(str(after.story.states[StateId("hunt_went")])) in came, after.story.states
    assert took < 2, f"{took:.2f} s of CPU"
