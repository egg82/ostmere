"""The requests the API makes, on one save held as the service stores it (saves/towns/service.py), and a log line for each. This is
the one place that calls the game to change it, so a replay of the lines is the same calls."""
import hashlib
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from ashfall_app.api.game import asked
from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.requests import LookRequest
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game import actions as a
from ashfall_app.game import api, calendar
from ashfall_app.game.codec import Json, codec
from ashfall_app.game.save import TAGS, Save, decode, encode
from ashfall_app.game.screen import View
from ashfall_app.game.show.seen import card_looks, pages_there, people_drawn
from ashfall_app.game.views.choices import Party

from .see import offers

ACTIONS = codec(a.GiveAnswer | a.Send | a.OrderJob | a.SceneShown | a.SetQueue | a.SetRules | a.SaveMix | a.RunMix | a.DeleteMix | a.PlacePeople
                | a.NewTownMix | a.NameTownMix | a.DeleteTownMix | a.StartShare,
                (*TAGS, (a.GiveAnswer, "answer"), (a.Send, "send"), (a.OrderJob, "order_job"), (a.SceneShown, "scene"), (a.SetQueue, "queue"), (a.SetRules, "rules"),
                 (a.SaveMix, "save_mix"), (a.RunMix, "run_mix"),
                 (a.DeleteMix, "delete_mix"), (a.PlacePeople, "place"), (a.NewTownMix, "new_town_mix"), (a.NameTownMix, "name_town_mix"),
                 (a.DeleteTownMix, "delete_town_mix"), (a.StartShare, "start_share")))
"""What the player can send. A policy that sends another adds it here."""

type Line = dict[str, Json]


def ids_of(doc: Json) -> list[str]:
    """The strings of a written action: ids, and the names the driver itself gives."""
    match doc:
        case str():
            return [doc]
        case list():
            return [x for one in doc for x in ids_of(one)][:8]
        case dict():
            return [x for one in doc.values() for x in ids_of(one)][:8]
        case _:
            return []


def digest(save: Save) -> str:
    return hashlib.sha256(encode(save).encode()).hexdigest()[:16]


class Town:
    def __init__(self, catalogue: Catalogue, log: Callable[[Line], None]) -> None:
        self.catalogue, self._log, self.n = catalogue, log, 0
        self._save: Save | None = None
        self._view: View | None = None
        self.before: Save | None = None
        """The save before the last one stored."""
        self.accepted = 0
        self.wrong: Callable[[str, list[str], Save], None] = lambda kind, ids, save: None
        self.viewed: Callable[[View], None] = lambda view: None

    @property
    def save(self) -> Save:
        assert self._save is not None, "begin or load first"
        return self._save

    def _store(self, save: Save) -> None:
        self.before, self._save, self._view = self._save, decode(encode(save)), None

    def view(self) -> View:
        if self._view is None:
            self._view = api.view(self.save, self.catalogue)
            self.viewed(self._view)
        return self._view

    def _line(self, do: str, t: int, **more: Json) -> None:
        self.n += 1
        self._log({"n": self.n, "do": do, "t": t, **more, "hash": digest(self.save)})

    def begin(self, seed: int, second_of_day: int) -> None:
        self._store(api.new_save(self.catalogue, seed, calendar.first_dawn(second_of_day)))
        self._line("begin", 0, seed=seed, second_of_day=second_of_day)

    def load(self, text: str) -> None:
        self._store(decode(text))
        self._line("load", self.save.economy.time)

    def open(self, t: int, opened: bool) -> None:
        self._store(api.visit(self.save, self.catalogue, t, opened).save)
        self._line("open", t, opened=opened)

    def act(self, t: int, action: a.Action, offer: bool = False) -> bool:
        """A refusal stores nothing, and nor does a call that raises. `offer`: the page offered just this, so neither is the player's
        doing."""
        offered, now = self._offered(action), self.save
        how: Line = {}
        try:
            came = api.advance(now, self.catalogue, t).save
            done = api.act(came, self.catalogue, t, action, came.actions)
            if isinstance(done, a.Refusal):
                how = {"refused": done.why.value}
            elif done.save.actions != came.actions:
                self._store(done.save)
                self.accepted += 1
        except Exception as e:
            how = {"raised": type(e).__name__}
        self._line("act", t, action=ACTIONS.write(action), offered=offered, **how)
        ids = [type(action).__name__, *ids_of(ACTIONS.write(action))]
        if "raised" in how:
            self.wrong("raise", [str(how["raised"]), *ids], now)
        elif how and offer:
            self.wrong("refused-offer", [str(how["refused"]), *ids], now)
        return not how

    def party(self, card: CardId, people: tuple[PersonId, ...]) -> Party | a.Refusal:
        """The party board of a card: a read, so no line."""
        return api.party(self.save, self.catalogue, card, people)

    def _offered(self, action: a.Action) -> Json:
        view, found = self.view(), list[Json]()
        match action:
            case a.GiveAnswer():
                found += [str(x.answer) for q in view.questions if q.question == action.question for x in q.answers if x.refusal is None]
            case a.SceneShown():
                pass
            case _:
                found += offers(view)
        return found

    def look(self, t: int) -> None:
        """Everything on the view counts as seen, as after a player has been through the page."""
        page: dict[str, Any] = wire_view(self.view()).model_dump(mode="json")
        lines: list[dict[str, Any]] = [*page["talk"], *page["home"], *(x for e in page["ended"] for x in e["lines"]), *(page["scene"] or {"lines": []})["lines"]]
        sent = LookRequest(
            card_ids=[x["card"] for x in page["cards"]], question_ids=[str(q.question) for q in self.view().questions],
            page_ids=page["book"]["new_page_ids"], note_ids=[x["line"] for x in page["notes"]],
            other_ids=[*(x["store"] for x in page["stores"]), *(x["screen"] for x in page["screens"]), *(x["place"] for x in page["places"])],
            talk_ids=[x["line"] for x in lines], end_ids=[page["end"]["edge"]] if page["end"] else [])
        seen, save, c = asked.seen(sent, self.catalogue), self.save, self.catalogue
        look = replace(seen.look, cards=card_looks(save, c, seen.cards), read=pages_there(save, c, seen.pages),
                       people=people_drawn(save, c, seen.people))
        after, _ = api.recorded(api.look(save, c, t, look, seen.dismissed, seen.shown), c)
        if after != save:
            self._store(after)
        self._line("look", t)

    def again(self, line: Line) -> None:
        """The request a log line records, made again."""
        t = line["t"]
        assert isinstance(t, int)
        match line["do"]:
            case "begin":
                seed, second = line["seed"], line["second_of_day"]
                assert isinstance(seed, int) and isinstance(second, int)
                self.begin(seed, second)
            case "open":
                self.open(t, line["opened"] is True)
            case "act":
                self.act(t, ACTIONS.read(line["action"], "action"))
            case "look":
                self.look(t)
            case do:
                raise ValueError(f"line {line['n']}: no such request: {do}")
