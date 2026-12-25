"""SC79's one note about reminders is not for an account that has seen a mention of them or has a notification on. Those are the
account's and not the town's, so the view is told here, from the Accounts system, and only while the note is still to be dismissed."""
from dataclasses import replace

from ...accounts.interface import Accounts
from ...game.screen import View
from ...game.told import Beside, BookPart, LinkTo, PartView

_SETTINGS = Beside(LinkTo.PART, "settings")


def for_account(v: View, accounts: Accounts, account: int) -> View:
    """The view without that note, beside its thing and on the Book's page of notes, where the account is past it."""
    lines = {n.line for n in v.notes if n.beside == _SETTINGS}
    if not lines or not accounts.past_reminder_note(account):
        return v
    return replace(v, notes=tuple(n for n in v.notes if n.line not in lines), book=tuple(_without(part, lines) for part in v.book))


def _without(part: PartView, lines: set[str]) -> PartView:
    if part.part is not BookPart.NOTES:
        return part
    pages = (replace(page, lines=tuple(x for x in page.lines if x.line not in lines)) for page in part.pages)
    return replace(part, pages=tuple(page for page in pages if page.lines))
