"""The new game's routes, under /api/town. Each asks the Towns system and answers with the view of the save it left. The view is made
after the write is committed, so an answer that is lost, or a view that fails, never undoes what was asked: the same request again
finds it done."""
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import replace

from fastapi import APIRouter, Request

from ... import services
from ...accounts.interface import Accounts, AccountsUnavailable, Limited
from ...design.catalogue import Catalogue
from ...game import api
from ...game.actions import Refusal, Why
from ...game.save import Save
from ...game.screen import View
from ...game.work import Named
from ...saves.towns.interface import ActionsLimited, Behind, NoTown, Now, Refused, Timed, Tried, TownUnavailable
from ...engine.core.ids import CardId, LineKey
from ...game.views.book import BookPart, PartView
from ...game.told import Beside, LinkTo
from ...design.ids import PersonId
from ...saves.towns.phases import phase
from ..errors import not_found, rate_limited, unavailable
from ..player import session
from . import answers, asked, work
from .convert import wire_book, wire_view
from .convert_ahead import preview, party_shown
from .convert_words import day_line
from .convert_work import block
from .names import Names
from .picture import Credit, Credits
from .requests import ActRequest, BeginRequest, DayRequest, LookRequest, OpenRequest, PartyRequest, PreviewRequest, TimesRequest

WORDS_HEADER = "X-Ashfall-Words"
"""From the page: the build whose fixed words it holds (`own_words`), as X-Ashfall-Build named it."""
_SETTINGS = Beside(LinkTo.PART, "settings")

type _Errors = dict[int | str, dict[str, object]]
_BEGIN: _Errors = {
    422: {"model": answers.Problem, "description": "invalid_decision: the request does not fit the models"},
    429: {"model": answers.Problem, "description": "rate_limited: too many new accounts just now"},
    503: {"model": answers.Problem, "description": "save_unavailable (Retry-After)"},
}
_ERRORS: _Errors = {
    401: {"model": answers.Problem, "description": "no_account"},
    404: {"model": answers.Problem, "description": "not_found: the account has no game yet"},
    422: _BEGIN[422],
    503: _BEGIN[503],
}
_ACT: _Errors = {**_ERRORS, 429: {"model": answers.Problem, "description": "rate_limited (Retry-After): too many actions just now"}}


@contextmanager
def _answered() -> Generator[None]:
    """A system's refusal as the contract's error."""
    try:
        yield
    except NoTown as ex:
        raise not_found("the account has no game yet") from ex
    except (TownUnavailable, AccountsUnavailable) as ex:
        raise unavailable(str(ex)) from ex
    except Limited as ex:
        raise rate_limited() from ex
    except ActionsLimited as ex:
        raise rate_limited("too many actions just now", ex.retry_after_s) from ex


def _add_glance(router: APIRouter) -> None:
    @router.get("/town/glance", response_model=answers.Glance, operation_id="glance_at_town", responses=_ERRORS)
    def glance(request: Request) -> answers.Glance:
        """The game in a line, as the last request left it: nothing is moved to now and no visit is counted."""
        account, towns = session.account(request), services.of(request).towns
        with _answered():
            seen = wire_view(_view(towns.stored(account), towns.catalogue(), account))
            return answers.Glance(town=seen.town, goal_text=None if seen.goal is None else seen.goal.text)


def _add_credits(router: APIRouter) -> None:
    @router.get("/town/credits", response_model=Credits, operation_id="read_credits", responses=_ERRORS)
    def credits(request: Request) -> Credits:
        """Asked for when "Credits" is opened. The names are the game's and the same for every town."""
        session.account(request)
        with _answered():
            found = api.credits(services.of(request).towns.catalogue())
        return Credits(credits=[Credit(name=name, licence=licence) for name, licence in found])


def _add_looks_ahead(router: APIRouter) -> None:
    @router.post("/town/preview", response_model=answers.PreviewReply, operation_id="preview_town", responses=_ERRORS)
    def preview_town(request: Request, sent: PreviewRequest) -> answers.PreviewReply:
        """What the actions would do, on a copy. Nothing is stored or counted."""
        account, towns = session.account(request), services.of(request).towns
        with _answered():
            catalogue = towns.catalogue()
            got = towns.attempt(account, tuple(asked.action(a, catalogue) for a in sent.trying), sent.after, sent.as_saved)
            if not isinstance(got, Tried):
                return _not_now(got, catalogue, account, services.of(request).accounts)
            return preview(_view(got.save, catalogue, account), got.forecast, got.whole, api.goals(got.save, catalogue),
                           api.skills(got.stood, got.save, catalogue, got.forecast))
    @router.post("/town/times", response_model=answers.TimesReply, operation_id="ask_times", responses=_ERRORS)
    def ask_times(request: Request, sent: TimesRequest) -> answers.TimesReply:
        """When the card would be done after each action by itself. Nothing is stored or counted."""
        account, towns = session.account(request), services.of(request).towns
        with _answered():
            catalogue = towns.catalogue()
            got = towns.times(account, CardId(sent.card), tuple(asked.action(a, catalogue) for a in sent.trying), sent.after)
            if not isinstance(got, Timed):
                return _not_now(got, catalogue, account, services.of(request).accounts)
            return answers.Times(kind="times", whens=[None if x is None else answers.When(lands_at=x[0], until_at=x[1]) for x in got.each])


def add_town_routes(router: APIRouter) -> None:
    _add_glance(router)
    _add_credits(router)
    _add_looks_ahead(router)
    @router.post("/town", response_model=answers.Reply, operation_id="begin_town", responses=_BEGIN)
    def begin(request: Request, sent: BeginRequest) -> answers.Reply:
        """A new game, opened. Makes the account and its cookie when this browser has none."""
        s = services.of(request)
        with _answered():
            catalogue = s.towns.catalogue()   # raises before an account is made for a game that isn't there
            account = session.who(request)
            if account is None:
                made = s.accounts.create(session.address(request), session.label(request))
                session.sign_in(request, made.token)
                account = made.account_id
            return _reply(s.towns.begin(account, sent.second_of_day), catalogue, account, s.accounts)

    @router.post("/town/open", response_model=answers.Reply, operation_id="open_town", responses=_ERRORS)
    def open_town(request: Request, sent: OpenRequest) -> answers.Reply:
        """The game as it is now. `catching_up`: ask the same again at once."""
        (account, row), s = session.account_and_town(request), services.of(request)
        with _answered():
            return _once(request, _reply(s.towns.open(account, sent.arriving, row), s.towns.catalogue(), account, s.accounts))

    @router.post("/town/act", response_model=answers.Reply, operation_id="act_in_town", responses=_ACT)
    def act(request: Request, sent: ActRequest) -> answers.Reply:
        """Applies one action, whole or not at all. The last action sent again is answered as done and changes nothing."""
        (account, row), s = session.account_and_town(request), services.of(request)
        with _answered():
            catalogue = s.towns.catalogue()
            return _once(request, _reply(s.towns.act(account, asked.action(sent.action, catalogue), sent.after, row), catalogue, account, s.accounts))

    @router.post("/town/book", response_model=answers.BookReply, operation_id="read_town_book", responses=_ERRORS)
    def book(request: Request) -> answers.BookReply:
        """The Book's words as of the view that the page holds: the save isn't moved to now, so its revision is that view's."""
        account, s = session.account(request), services.of(request)
        with _answered():
            return wire_book(_for_account(_view(s.towns.stored(account), s.towns.catalogue(), account), s.accounts, account))

    @router.post("/town/day", response_model=answers.DayShown, operation_id="read_town_day", responses=_ERRORS)
    def day(request: Request, sent: DayRequest) -> answers.DayShown:
        """One day of "What happened", for the player's own town. 404 `not_found`: it has no such day."""
        account, towns = session.account(request), services.of(request).towns
        with _answered():
            found = api.said_day(towns.stored(account), sent.page_id)
            if found is None:
                raise not_found("there is no such day")
            return answers.DayShown(kind="day", page_id=sent.page_id, said=[day_line(x) for x in towns.day(account, found)])

    @router.post("/town/look", status_code=204, response_model=None, operation_id="look_in_town", responses=_ERRORS)
    def look(request: Request, sent: LookRequest) -> None:
        """What the player has opened, dismissed or been shown."""
        (account, row), towns = session.account_and_town(request), services.of(request).towns
        with _answered():
            towns.look(account, asked.seen(sent, towns.catalogue()), row)

    @router.post("/town/party", response_model=answers.PartyReply, operation_id="ask_party", responses=_ERRORS)
    def ask_party(request: Request, sent: PartyRequest) -> answers.PartyReply:
        """What the card would say of this party. Nothing is sent, stored or counted."""
        account, towns = session.account(request), services.of(request).towns
        with _answered():
            catalogue, got = towns.catalogue(), towns.read(account, sent.after)
            if not isinstance(got, Now):
                return _not_now(got, catalogue, account, services.of(request).accounts)
            with phase("party", account, people=len(sent.person_ids)):
                found = api.party(got.save, catalogue, CardId(sent.card), tuple(PersonId(p) for p in sent.person_ids))
            if isinstance(found, Refusal):
                return _not_now(Refused(found, got.save), catalogue, account, services.of(request).accounts)
            return party_shown(sent.card, found)


def _for_account(v: View, accounts: Accounts, account: int) -> View:
    """SC79's one note about reminders is not for an account that is past it: it is left off beside its thing and off the Book's page of
    notes. That is the account's and not the town's, so it is asked here, and only while the note is still to be dismissed."""
    lines = {n.line for n in v.notes if n.beside == _SETTINGS}
    if not lines or not accounts.past_reminder_note(account):
        return v
    return replace(v, notes=tuple(n for n in v.notes if n.line not in lines), book=tuple(_without(part, lines) for part in v.book))


def _without(part: PartView, lines: set[LineKey]) -> PartView:
    if part.part is not BookPart.NOTES:
        return part
    pages = (replace(page, lines=tuple(x for x in page.lines if x.line not in lines)) for page in part.pages)
    return replace(part, pages=tuple(page for page in pages if page.lines))


def _view(save: Save, catalogue: Catalogue, account: int, refusal: Refusal | None = None) -> View:
    with phase("view", account, actions=save.actions):
        return api.view(save, catalogue, refusal)


def _reply(got: Now | Behind | Refused, catalogue: Catalogue, account: int, accounts: Accounts) -> answers.Reply:
    if isinstance(got, Now):
        return answers.Shown(kind="view", view=wire_view(_for_account(_view(got.save, catalogue, account), accounts, account)))
    return _not_now(got, catalogue, account, accounts)


def _once(request: Request, got: answers.Reply) -> answers.Reply:
    """Without the page's fixed words where the page says that it holds this build's: they are the same in every answer of one build, and a
    fourth or more of its bytes. A page of another build, or one that says nothing, gets them."""
    build = getattr(request.app.state, "build", "dev")
    if build == "dev" or request.headers.get(WORDS_HEADER) != build:
        return got
    if isinstance(got, answers.CatchingUp):
        return got.model_copy(update={"own_words": []})
    return got if got.view is None else got.model_copy(update={"view": got.view.model_copy(update={"own_words": []})})


def _not_now(got: Behind | Refused, catalogue: Catalogue, account: int, accounts: Accounts) -> answers.CatchingUp | answers.Refused:
    match got:
        case Behind(was, reached_at, until_at):
            v = wire_view(_view(was, catalogue, account))
            return answers.CatchingUp(kind="catching_up", town=v.town, picture=v.picture, reached_at=reached_at, until_at=until_at,
                                      own_words=v.own_words)
        case Refused(refusal, save):
            return _refused(refusal, _for_account(_view(save, catalogue, account, refusal), accounts, account))


def _refused(refusal: Refusal, v: View) -> answers.Refused:
    n = Names(v)
    says = refusal.why is Why.SHORT or (refusal.why is Why.GREYED and (refusal.line is not None or refusal.card is not None))
    return answers.Refused(
        kind="refused", why=refusal.why, blocked=block(n, refusal) if says else None,
        cannot_go=[work.Kept(person=who, name=n(Named.PERSON, who), because=n(Named.KEEPS, by)) for who, by in refusal.people],
        view=wire_view(v) if refusal.why is Why.STALE else None,
    )
