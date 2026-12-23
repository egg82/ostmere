"""What a later item brings to a view, in one list, and the neutral answer it has until then. None of it is a sample."""
from collections.abc import Mapping

OWED: Mapping[str, tuple[str, ...]] = {
    "E3": ("day.hands", "skills"),
    "E3, and words the sheets lack": ("day.claims",),
    "E4": ("cards.count", "cards.if_tapped"),
    "E5": ("cards.if_empty", "cards.one_tap to stop a party", "days of a crew by its people"),
    "E9": ("goal_links", "season.changes", "season.next", "a line's blanks", "home's lost part", "bill"),
    "E9, E10": ("landings",),
    "S": ("stores.place", "stores.split", "needs", "orders.chain", "orders.carts", "orders.bill", "orders.parties", "map", "rim_top", "rim_under"),
    "S1": ("raids",),
    "what the sheets have no words for yet": ("book: people, happened, long_work",),
    "P9c": ("picture", "scene.picture", "people", "places.picture", "faces", "town"),
    "P10": ("sounds",),
    "the close": ("end",),
    "a field or words the sheets lack": ("sources that are effects", "a stage's waits", "links", "notes.beside", "questions.about",
                                         "a setting's effect", "sections' headings", "screens but the first ones",
                                         "a crew's name, so its row"),
}
"""By item, the fields that are empty or None whatever the save says."""
