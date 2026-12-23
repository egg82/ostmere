"""What a later item brings to a view, in one list, and the neutral answer it has until then. None of it is a sample."""
from collections.abc import Mapping

from ..drawn import Light, Picture

NO_PICTURE = Picture("", "", 0, 0, Light.DAY, (), (), None)
"""Nothing to draw. A picture needs a light, and nothing is drawn in this one."""

OWED: Mapping[str, tuple[str, ...]] = {
    "E3": ("day.claims", "day.hands", "skills", "answers.hours"),
    "E4": ("cards.count", "cards.if_tapped"),
    "E5": ("cards.if_empty", "cards.one_tap to stop a party", "days of a crew by its people"),
    "E9": ("goal_links", "season.changes", "season.next", "a line's blanks", "home's lost part", "bill"),
    "E9, E10": ("landings",),
    "S": ("stores.place", "stores.split", "needs", "orders.chain", "orders.carts", "orders.bill", "orders.parties", "map"),
    "S1": ("raids",),
    "P8": ("book",),
    "P9c": ("picture", "scene.picture", "people", "places.picture", "faces", "town"),
    "P10": ("sounds",),
    "the close": ("end",),
    "a field or words the sheets lack": ("sources that are effects", "a stage's waits", "links", "notes.beside", "questions.about",
                                         "a setting's effect", "sections' headings", "screens but the first ones"),
}
"""By item, the fields that are empty or None whatever the save says."""
