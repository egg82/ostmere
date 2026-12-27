"""`job` (rulings 462 and 463): the card that the player's hands are on, whoever put them there, and in `rule_on` the rule that did."""
from dataclasses import replace
from fractions import Fraction


from ashfall_app.design.cards import Again, ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.hands.days import Day
from ashfall_app.economy.state import Rule
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.save import Save
from tests.economy.hands.test_hands import CUT
from tests.economy.towns import units
from tests.game.shown.test_view_small import SHED, WOOD, begun, book, word
from tests.story import small

def made() -> Catalogue:
    """`cut` is a line of three hours, and `shed` a job of two by the player's own tap."""
    book_ = book()
    shed = replace(small.card("shed"), stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER)), stretch=OPENING,
                   work_hh=(Case(ALWAYS, Fraction(2)),))
    cut = replace(CUT, work_hh=(Case(ALWAYS, Fraction(3)),), stretch=OPENING)
    return replace(book_, cards={**book_.cards, SHED: shed, cut.id: cut}, lines={**book_.lines, "card:cut": (small.line("name_cut", "card:cut"),)},
                   screens=(*book_.screens, word("item", "stone")))


def ruled(catalogue: Catalogue, *rules: Rule, **day: object) -> Save:
    save = begun(catalogue)
    economy = replace(save.economy, days={PLAYER: replace(Day(None, rules), **day)}, stores={WOOD: Segment(0, units(1), 0)})
    return replace(save, economy=economy, story=replace(save.story, opened=frozenset({OPENING})))
