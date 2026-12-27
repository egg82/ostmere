"""What the opening built is still drawn after it (ruling 527): a row of carried.jsonl names a scene record under `outlives`."""
from collections.abc import Mapping
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.checks_names import names
from ashfall_app.design.ids import BeatId, PlaceId, StateId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.drawn import Light
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.town import picture
from ashfall_app.story.state import Since


def drawn(save: Save, book: Catalogue, light: Light = Light.DAY) -> list[str]:
    """The pieces in the town's picture."""
    got = picture(book, facts_of(save, book, Seam()), PlaceId("town"), light)
    assert got is not None and got.pieces
    return [p.piece for p in got.pieces]


def put_so(save: Save, *seen: str, stages: Mapping[str, int] | None = None, states: Mapping[str, bool | str] | None = None) -> Save:
    """The save with these scenes seen, stages finished and states set."""
    cards = {**save.economy.cards, **{CardId(c): CardState(stage=n) for c, n in (stages or {}).items()}}
    story = replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 1) for b in seen}},
                    states={**save.story.states, **{StateId(s): v for s, v in (states or {}).items()}})
    return replace(save, economy=replace(save.economy, cards=cards), story=story)
