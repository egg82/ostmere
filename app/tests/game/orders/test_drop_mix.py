"""803: an emptied mix that nothing names is deleted by itself. The game never deletes a mix that has a job in it."""
from dataclasses import replace
from random import Random

from ashfall_app.design.ids import PLAYER, CrewId, PersonId
from ashfall_app.economy.hands.mixes import delete_mix, spare
from ashfall_app.economy.state import CardShare, Day, Economy, Mix, MixRule, MixShare, Otherwise, QueuedMix, SkillAt
from ashfall_app.engine.core.ids import CardId, MixId, SkillId
from ashfall_app.game.actions import DropMix, Refusal, SaveMix, Why
from ashfall_app.game.api import act, view
from tests.game.opening.cut_in.test_ready_starts import done
from tests.game.opening.player import catalogue
from tests.game.opening.rules.test_rule_owners_case import opening

WHOSE = (PLAYER, PersonId("nest"), CrewId("stone"))
IDS = tuple(MixId(f"m{n}") for n in range(5))


def made(seed: int, economy: Economy) -> Economy:
    """Mixes with and without jobs, and days, rules, Next and other mixes that name some of them."""
    pick = Random(seed)
    mixes = tuple(Mix(mix, "", pick.choice(((), (), (CardShare(CardId("cut_wood"), 10_000),), (MixShare(pick.choice(IDS), 5000),))))
                  for mix in IDS)
    days = {who: Day(pick.choice((None, *IDS)), tuple(MixRule(Otherwise(), pick.choice(IDS)) for _ in range(pick.randrange(2))))
            for who in pick.sample(WHOSE, pick.randrange(len(WHOSE)))}
    queue = tuple(QueuedMix(pick.choice(IDS), SkillAt(SkillId("a"), 2)) for _ in range(pick.randrange(2)))
    return replace(economy, mixes=mixes, days=days, orders=replace(economy.orders, queue=queue))


def names(economy: Economy) -> set[MixId]:
    return ({day.active for day in economy.days.values() if day.active} | {r.mix for day in economy.days.values() for r in day.rules if isinstance(r, MixRule)}
            | {e.mix for e in economy.orders.queue if isinstance(e, QueuedMix)} | {p.mix for m in economy.mixes for p in m.parts if isinstance(p, MixShare)})


def dropped(economy: Economy, mix: MixId) -> Economy:
    return delete_mix(economy, mix) if spare(economy, mix) else economy


def test_over_many_saves_only_an_empty_mix_that_nothing_names_goes() -> None:
    start, gone = opening(9200, catch=6, smoked=4).economy, 0
    for seed in range(500):
        economy = made(seed, start)
        for mix in economy.mixes:
            after = dropped(economy, mix.id)
            if after != economy:
                gone += 1
                assert not mix.parts and mix.id not in names(economy), (seed, mix.id)
                assert after == replace(economy, mixes=tuple(m for m in economy.mixes if m != mix)), (seed, mix.id)
            else:
                assert mix.parts or mix.id in names(economy), (seed, mix.id)
    assert gone > 100


def test_the_view_says_which_go_and_the_action_drops_no_other() -> None:
    had, spare = MixId("had"), MixId("spare")
    save = done(opening(9200, catch=6, smoked=4), SaveMix(had, (CardShare(CardId("woodcutting"), 10_000),), "w"), SaveMix(spare, (), "e"))
    cat = catalogue()[0]
    assert {had, spare} & view(save, cat).spare_mixes == {spare}
    for mix in (had, MixId("nobody")):
        got = act(save, cat, save.economy.time, DropMix(mix), save.actions)
        assert isinstance(got, Refusal) and got.why is Why.GONE
    after = done(save, DropMix(spare))
    assert [m.id for m in after.economy.mixes if m.id in (had, spare)] == [had]
