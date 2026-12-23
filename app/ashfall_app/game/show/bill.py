"""The season's bill: its lines in the player's order, what each costs now, and when it next falls due (EN64)."""
from ...design.conditions import Fact
from ...economy.bill.first_day import began
from ...economy.bill.prices import by_hand, on_list, price
from ...economy.hands.claims import owed_for
from ...economy.steps import PAYS
from ..calendar import bill_day, next_paid
from ..screen import BillRow, BillView
from .desk import Desk


def bill(d: Desk) -> BillView | None:
    town, calendar = d.at.town, d.save.calendar
    lines, rows = on_list(town), list[BillRow]()
    for line in lines:
        cost = price(town, line)
        rows.append(BillRow(line.id, tuple(cost.stores.items()), sum(owed_for(town, e) for e in cost.hours), by_hand(town, line)))
    dawns = next_paid(calendar, bill_day(calendar, d.save.story.season.turned, began(town.economy)))
    season = d.facts.value((Fact.STATE, "season"))
    due = min((at for what, at in dawns.items() if any(PAYS[what] in line.pays and season in line.seasons for line in lines)), default=None)
    return BillView(due, tuple(rows)) if rows else None
