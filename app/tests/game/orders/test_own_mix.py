"""789, 773: what one day saves leaves everybody else's mix and day as they were, unless the player chose "for all"."""
import hashlib
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, CrewId, PersonId
from ashfall_app.economy.hands.days import Otherwise
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, QueuedMix, SkillAt
from ashfall_app.engine.core.ids import CardId, MixId, SkillId
from ashfall_app.game.actions import Refusal, SaveMix, SaveOwn, SetRules, StartShare, Why
from ashfall_app.game.api import act, view
from ashfall_app.game.save import Save, decode, encode
from tests.game.test_start_share import BEFORE, COPY, JOB, MAIN, THEIR, also_theirs, did, mix, offered, parts
from tests.story.conftest import made

__all__ = ["made", "offered"]
THEIRS = MixId("theirs")
HEARTH = CrewId("hearth")
"""A crew that is at home, so its day can be saved for."""


def apart(save: Save) -> Save:
    """A crew whose day runs a mix of its own."""
    economy = save.economy
    theirs = Mix(THEIRS, "Theirs", (CardShare(CardId("n1_forage"), 10_000),))
    mixes = (*(m for m in economy.mixes if m.id != THEIRS), theirs)
    return replace(save, economy=replace(economy, mixes=mixes, days={**economy.days, THEIR: Day(THEIRS)}))


def elses(save: Save, *mine: MixId, whose: PersonId | CrewId = PLAYER) -> str:
    """Every mix but `mine` and every day but `whose`, as one hash."""
    economy = save.economy
    seen = sorted((repr(m) for m in economy.mixes if m.id not in mine)), sorted((who, repr(day)) for who, day in economy.days.items() if who != whose)
    return hashlib.sha256(repr(seen).encode()).hexdigest()


def test_the_last_job_is_taken_out_and_saved(offered: Save, made: Catalogue) -> None:
    both = apart(offered)
    idle = did(both, made, SaveMix(MAIN, ()))
    assert mix(idle, MAIN) == () and idle.economy.days[PLAYER] == both.economy.days[PLAYER]
    assert elses(idle, MAIN) == elses(both, MAIN)
    assert view(decode(encode(idle)), made).day is not None


def test_only_for_you_is_a_copy_on_the_players_day_alone(offered: Save, made: Catalogue) -> None:
    both = did(also_theirs(offered), made, SetRules(PLAYER, (MixRule(Otherwise(), MAIN),)))
    going = did(both, made, SaveOwn(PLAYER, MAIN, COPY, parts(both), None))
    assert mix(going, MAIN) == BEFORE and mix(going, COPY) == parts(both)
    day = going.economy.days[PLAYER]
    assert day.active == COPY and day.rules == (MixRule(Otherwise(), COPY),)
    assert elses(going, COPY) == elses(both)
    assert going.actions == both.actions + 1


def test_only_for_them_leaves_the_players_day_and_mix(offered: Save, made: Catalogue) -> None:
    ruled = did(offered, made, SetRules(PLAYER, (MixRule(Otherwise(), MAIN),)))
    theirs = Day(MAIN, rules=(MixRule(Otherwise(), MAIN),))
    both = replace(ruled, economy=replace(ruled.economy, days={**ruled.economy.days, HEARTH: theirs}))
    going = did(both, made, SaveOwn(HEARTH, MAIN, COPY, parts(both), None))
    assert mix(going, MAIN) == BEFORE and mix(going, COPY) == parts(both)
    day = going.economy.days[HEARTH]
    assert day.active == COPY and day.rules == (MixRule(Otherwise(), COPY),)
    assert elses(going, COPY, whose=HEARTH) == elses(both, whose=HEARTH)


def test_a_copy_is_refused_whole(offered: Save, made: Catalogue) -> None:
    both = also_theirs(offered)
    for action in (SaveOwn(PLAYER, MixId("gone"), COPY, parts(both), None), SaveOwn(PLAYER, MAIN, MAIN, parts(both), None),
                   SaveOwn(CrewId("nobody"), MAIN, COPY, parts(both), None)):
        got = act(both, made, both.economy.time, action, both.actions)
        assert isinstance(got, Refusal) and got.why is Why.GONE, (action, got)


def queued(save: Save, *mixes: MixId) -> Save:
    """These mixes are what is Next."""
    orders = replace(save.economy.orders, queue=tuple(QueuedMix(m, SkillAt(SkillId("woodcutting"), 40)) for m in mixes))
    return replace(save, economy=replace(save.economy, orders=orders))


def next_up(save: Save) -> list[MixId]:
    return [entry.mix for entry in save.economy.orders.queue if isinstance(entry, QueuedMix)]


def test_what_is_next_goes_over_to_the_copy_that_a_save_makes(offered: Save, made: Catalogue) -> None:
    both = queued(also_theirs(apart(offered)), MAIN, THEIRS)
    going = did(both, made, SaveOwn(PLAYER, MAIN, COPY, parts(both), None))
    assert next_up(going) == [COPY, THEIRS] and elses(going, COPY) == elses(both)


def test_what_is_next_goes_over_to_the_copy_that_a_started_job_makes(offered: Save, made: Catalogue) -> None:
    both = queued(also_theirs(apart(offered)), MAIN, THEIRS)
    going = did(both, made, StartShare(JOB, COPY, parts(both)))
    assert next_up(going) == [COPY, THEIRS] and elses(going, COPY) == elses(both)


def test_what_is_next_stays_where_the_copy_is_for_somebody_else(offered: Save, made: Catalogue) -> None:
    theirs = replace(offered.economy, days={**offered.economy.days, HEARTH: Day(MAIN)})
    both = queued(replace(offered, economy=theirs), MAIN)
    going = did(both, made, SaveOwn(HEARTH, MAIN, COPY, parts(both), None))
    assert next_up(going) == [MAIN] and elses(going, COPY, whose=HEARTH) == elses(both, whose=HEARTH)
