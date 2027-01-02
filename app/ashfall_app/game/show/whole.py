"""The view: every part of it, joined."""
from collections.abc import Mapping

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER
from ...economy.cardlife.parties import busy_with
from ...economy.placing.on_crew import in_town
from ...engine.core.ids import CardId
from ..actions import Refusal
from ..known import Seam
from ..save import Save
from ..screen import View
from ..town import lesson
from ..work import ScreenKind
from . import hands, head, questions, said
from .ahead import coming
from .bill import bill
from .book import book
from .cards import cards
from .head.counted import counted
from .head.seasons import season
from .kept import down, halves
from .leads import on_screen, rows_beside
from .map.sheets import sheets
from .desk import TOWN, Desk, desk
from .folk import townsfolk
from .names import names
from .next import queue as rows
from .head.need import opened_up
from .places import opened, page_name, places, roads, screens
from .sound.sounds import sounds


def _away_on(d: Desk) -> CardId | None:
    """The job that has taken the player out of town (SC86)."""
    town = d.at.town
    return None if PLAYER in in_town(town) else busy_with(town.economy, town.plan.catalogue, PLAYER)


def shown(save: Save, catalogue: Catalogue, seam: Seam, refusal: Refusal | None = None) -> View:
    d = desk(save, catalogue, seam)
    jobs, stores, there, folk, open_parts = cards(d), head.stores(d), places(d), townsfolk(d), opened(d)
    standing = tuple(p for p in folk if not p.no_work or p.place is not None)   # an answer about somebody with no work for now stays where it stood
    asked, days, bar = questions.asked(d, rows_beside(jobs, there, stores, standing, open_parts)), hands.days(d), hands.bar(d)
    skills, tabs = head.skills(d, jobs), screens(d)
    needing = hands.rule_needs(d)
    felt = opened_up(d, head.felt(d), needing, days[0].rules, any(tab.screen is ScreenKind.RULES for tab in tabs))
    on = on_screen(jobs, asked, there, tabs)
    scene, home, ended, talk, greyed = said.scene(d), said.home(d, on), said.ended(d), said.talk(d), hands.greyed(d)
    goal, lead = head.goal(d)
    goal_to = on.led(lead)
    top, stood = said.top_line(d), said.stood(d)
    lines = (*(scene.lines if scene else ()), *home, *talk, *(x for e in ended for x in e.lines), *((top,) if top else ()), *stood)
    moved = [s for s, _ in scene.moved] if scene else []
    refusals = [a.refusal for q in asked for a in q.answers if a.refusal] + [c.lacks for c in jobs if c.lacks] + ([refusal] if refusal else [])
    queue = rows.queue(d)
    held = [*(row.held for row in queue.rows if row.held), *(why for day in days for _, why in day.line_waits)]
    words: Mapping[str, str] = {**d.words.page, **questions.reasons(d, (*refusals, *held))}
    drawn = d.town_picture
    town, costs, raids = page_name(d, TOWN), bill(d), roads(d, there)
    lacked = [store for row in queue.rows for store, _, _ in row.lacks]
    assert town is not None, "the town's page always holds"
    return View(
        at=save.economy.time, actions=save.actions, goal=goal, season=season(d), stores=stores, skills=skills, cards=jobs,
        questions=asked, day=bar, mixes=hands.mixes(d), orders=hands.orders(d), bill=costs, raids=raids, needs=(), words=words,
        town=town, names=names(d, jobs, asked, stores, ended, days, bar.claims, (*moved, *lacked), lines, [card for pair in greyed.values() for card in pair], [p.place for p in there], refusals, costs, [*(f.person for p in (drawn, scene.picture if scene else None, *(x.picture for x in there)) if p for f in p.figures)], folk, skills, raids, queue.rows),
        home=home, scene=scene, end=head.end(d), ended=ended, top_line=top, stood=stood, talk=talk, notes=said.notes(d, on), book=book(d, on), goal_links=() if goal_to is None else (goal_to,), goal_counts=counted(d),
        picture=drawn, people=folk, places=there, map=sheets(d), sounds=sounds(d, {str(x.line) for x in lines}), presses=d.catalogue.presses, screens=tabs, queue=queue, days=days, greyed_mixes=greyed, stop_lesson=lesson.stopped(save, greyed), away_on=_away_on(d), finished_parts=hands.over(d, hands.mixes(d)), spare_mixes=hands.spare_mixes(d), halves=halves(d, refusals), felt=felt, rule_needs=needing, opened=open_parts, camp=head.camp(d), coming=coming(d), down=down(d))
