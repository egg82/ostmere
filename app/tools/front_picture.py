"""The front page's picture: the new game's camp as the server sends it once the first fire is lit. The page has no game to draw, so one is
played here, by the game's own actions on the compiled catalogue, and its view's picture is written down as it is.

    python -m tools.front_picture [OUT]   # from app/, after tools.compile_sheets; to ashfall_app/build/camp.json

The image's build runs it (Containerfile), and the page holds the file (web/page.py). It fails when the fire can't be lit.
"""
import sys
from pathlib import Path

from ashfall_app.api.game.convert import wire_view
from ashfall_app.catalogue_file import EDGE, load_catalogue
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, RunMix, SaveMix, SceneShown, Send
from ashfall_app.game.api import Done, act, new_save, view, visit
from ashfall_app.game.calendar import DAY
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.web.page import CAMP

TO_THE_FIRE = tuple(CardId(card) for card in ("stand_up", "look_around", "search_coat", "clear_spot", "ring_it", "strike_fire"))
HANDS = MixId("hands")
A_CARD = 60
"""Seconds. No card up to the fire takes longer."""
TOO_LONG = 3_600


class Player:
    def __init__(self, made: Catalogue) -> None:
        self.made, self.now = made, 0
        self.save = visit(new_save(made, 1, DAY), made, 0, True).save

    def does(self, action: Action) -> bool:
        got = act(self.save, self.made, self.now, action, self.save.actions)
        if isinstance(got, Done):
            self.save = got.save
        return isinstance(got, Done)

    def waits(self) -> None:
        self.now += A_CARD
        self.save = visit(self.save, self.made, self.now, False).save

    def taps(self, card: CardId) -> bool:
        went = self.does(Send(card, ()))
        if went:
            self.waits()
        return went

    def works(self, card: CardId) -> None:
        if not (self.does(SaveMix(HANDS, (CardShare(card, 10_000),), "hands")) and self.does(RunMix(PLAYER, HANDS))):
            raise RuntimeError(f"{card} can't be worked at")
        self.waits()
        self.does(SaveMix(HANDS, (), "hands"))

    def did(self, card: CardId) -> bool:
        return bool(facts_of(self.save, self.made, Seam()).value((Fact.DONE, card)))


def first_fire(made: Catalogue) -> str:
    player = Player(made)
    for card in TO_THE_FIRE:
        while not player.did(card):
            if player.now > TOO_LONG:
                raise RuntimeError(f"{card} isn't done after {TOO_LONG} s")
            if not player.taps(card):   # it wants wood, or stones, or what lies under them
                player.works(CardId("gather_wood"))
                player.taps(CardId("lay_to_dry"))
                player.works(CardId("scavenge_opening"))
    for scene in player.save.story.unshown:
        player.does(SceneShown(scene.beat))
    drawn = wire_view(view(player.save, made)).picture
    if drawn is None:
        raise RuntimeError("the camp has no picture")
    return drawn.model_dump_json()


def main(args: list[str]) -> None:
    out = Path(args[0]) if args else CAMP
    row = first_fire(load_catalogue(edge=EDGE))
    out.write_text(row, encoding="utf-8")
    print(f"the camp's picture written to {out}, {len(row)} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
