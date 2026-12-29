"""Saves in which the player has met people (SC52), for games with no scene and no picture to meet them in."""
from collections.abc import Iterable
from dataclasses import replace

from ashfall_app.design.ids import PersonId
from ashfall_app.game.save import Save


def knows(save: Save, people: Iterable[str]) -> Save:
    looked = save.page.looked
    return replace(save, page=replace(save.page, looked=replace(looked, people=looked.people | {PersonId(p) for p in people})))
