"""What a later item brings to a view, in one list, and the neutral answer it has until then. None of it is a sample."""
from collections.abc import Mapping

OWED: Mapping[str, tuple[str, ...]] = {
    "E3": ("day.hands",),
    "E4": ("cards.count", "cards.if_tapped"),
    "E5": ("days of a crew by its people",),
    "E9": ("goal_links", "season.changes", "season.next", "a line's blanks", "home's lost part"),
    "S": ("stores.place", "stores.split", "needs", "orders.chain", "orders.carts", "orders.parties", "map", "rim_top", "rim_under"),
    "S1": ("raids",),
    "P9c": ("scene.picture", "people.place", "places.picture", "places.reached", "places.counts", "places.became",
            "places.past", "faces", "town"),
    "P10": ("sounds",),
    "the close": ("end",),
    "a field or words the sheets lack": ("sources that are effects", "a stage's waits", "links", "questions.about",
                                         "a setting's effect", "settings.at_place",
                                         "settings.counts_from", "sections' headings", "screens but the first ones",
                                         "a crew's name, so its row"),
}
"""By item, the fields that are empty or None whatever the save says."""
