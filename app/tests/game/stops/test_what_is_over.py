"""What the story is done with stops nobody: a scene that has played, a stretch that has opened. The stops are counted, on the real sheets."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue, Settles
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import BeatId, BillId, PLAYER, StateId
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.economy.stores import acts
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game import api, going
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from ashfall_app.story.watching import watched
from tests.design.design_sheets import compiled

HOUR = 3600
FORAGE, COOK = CardId("forage"), CardId("cook_roots")
ONE_ROOT = StateId("first_forage")
"""Whether there is a root in store. Each pot takes them all, so it turns twice a pot."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    sheets = compiled()
    return replace(sheets, cards={**sheets.cards, **{c: replace(sheets.cards[c], when=ALWAYS, needs={}) for c in (FORAGE, COOK)}})


@pytest.fixture(scope="module")
def readers(made: Catalogue) -> frozenset[BeatId]:
    of = [does for does, counts in made.settlers.items() if ONE_ROOT in counts]
    assert of and all(does is Settles.PLAYS for does, _ in of)
    return frozenset(BeatId(name) for _, name in of)


@pytest.fixture(scope="module")
def cooking(made: Catalogue, readers: frozenset[BeatId]) -> Save:
    """A young town with a pot on again and again, in which what reads the count has played."""
    save = api.advance(api.new_save(made, 1, 20 * HOUR), made, HOUR).save
    mix = Mix(MixId("m"), "m", (CardShare(FORAGE, 7000), CardShare(COOK, 3000)))
    economy = replace(save.economy, mixes=(*save.economy.mixes, mix), days={**save.economy.days, PLAYER: Day(mix.id, ())})
    return replace(save, economy=economy, story=replace(save.story, seen={**save.story.seen, **dict.fromkeys(readers, save.story.since["start"])}))


def test_a_scene_still_to_come_lands_as_its_count_turns(made: Catalogue, cooking: Save, readers: frozenset[BeatId]) -> None:
    waiting = replace(cooking.story, seen={b: at for b, at in cooking.story.seen.items() if b not in readers})
    got = api.advance(replace(cooking, story=waiting), made, cooking.economy.time + HOUR // 4)
    first_pot = next(f.at for f in got.finished if f.card == COOK)
    assert readers and all(cooking.economy.time <= got.save.page.happened[b] < first_pot for b in readers), "not when a pot is done"


def test_the_same_town_with_every_count_watched(made: Catalogue, cooking: Save, monkeypatch: pytest.MonkeyPatch) -> None:
    to = cooking.economy.time + HOUR // 12
    few = api.advance(cooking, made, to)
    assert sum(f.card == COOK for f in few.finished) > 3

    def every(_: Save, catalogue: Catalogue) -> frozenset[StateId]:
        return catalogue.settles_by
    monkeypatch.setattr(going, "watched_in", every)
    all_of_them = api.advance(cooking, made, to)
    assert encode(few.save) == encode(all_of_them.save) and few.finished == all_of_them.finished


def test_what_is_over_is_not_watched(made: Catalogue, cooking: Save, readers: frozenset[BeatId]) -> None:
    fresh = replace(cooking.story, seen={}, opened=frozenset(), ended=frozenset(), fixed={}, dropped=frozenset())
    assert ONE_ROOT in watched(fresh, made) and ONE_ROOT not in watched(cooking.story, made)
    assert ONE_ROOT in watched(replace(cooking.story, dropped=readers), made)
    again = replace(made, beats={**made.beats, **{b: replace(made.beats[b], repeats=True) for b in readers}})
    assert ONE_ROOT in watched(cooking.story, again)
    done = replace(fresh, opened=frozenset(s.id for s in made.stretches), ended=frozenset(s.id for s in made.stretches),
                   fixed={s: True for s in made.states}, seen={b: cooking.story.since["start"] for b in made.beats})
    left = {of for of, counts in made.settlers.items() if counts and (of[0] is Settles.ASKS or of[0] is Settles.PLAYS and made.beats[BeatId(of[1])].repeats)}
    assert watched(done, made) == frozenset[StateId]().union(*(made.settlers[of] for of in left))
    bare = replace(made, beats={}, questions={})
    for of, story in ((Settles.OPENS, replace(done, opened=frozenset())), (Settles.ENDS, replace(done, ended=frozenset())), (Settles.FIXES, replace(done, fixed={}))):
        wanted = frozenset[StateId]().union(*(counts for (does, _), counts in bare.settlers.items() if does is of))
        assert wanted and wanted == watched(story, bare)


def test_an_unpaid_bill_has_every_count_watched(made: Catalogue, cooking: Save) -> None:
    owing = replace(cooking, economy=replace(cooking.economy, unpaid=frozenset({BillId(str(made.bill[0].id))})))
    waiting = replace(cooking, economy=replace(cooking.economy, tallies={**cooking.economy.tallies, f"bill:waits:{made.bill[0].id}": 1}))
    assert going.watched_in(cooking, made) < made.settles_by == going.watched_in(owing, made) == going.watched_in(waiting, made)


def test_a_rate_that_an_unpaid_line_turns_off(made: Catalogue, cooking: Save) -> None:
    """The facts are the same ones before and after, so what is remembered by them mustn't answer."""
    town = Seam().town(cooking.economy, made, facts_of(cooking, made, Seam()))
    line = next(x for x in made.bill if any(name in made.effects for name in x.off))
    rate = replace(next(made.effects[name] for name in map(type(next(iter(made.effects))), map(str, line.off)) if name in made.effects), when=ALWAYS)
    town = replace(town, plan=plan_of(replace(made, effects={**made.effects, rate.id: rate})))
    assert acts(town, rate)
    assert not acts(replace(town, economy=replace(town.economy, unpaid=frozenset({line.id}))), rate)
    assert acts(town, rate)
