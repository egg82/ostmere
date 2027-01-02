"""The first day: the player's own needs, and cards whose tap would be refused."""
from ashfall_app.api.game import around as a, work as k
from ashfall_app.api.game.base import Motion
from ashfall_app.design.opening.needs import Tone
from ashfall_app.design.opening.opens import PagePart
from ashfall_app.economy.cards import Wait
from ashfall_app.game.work import CardTap, Matters
from tests.api.reset.made_parts import NOW, Q, STORES, amount, card, price, source, store


def first_day() -> dict[str, object]:
    short = k.Block(reason=None, short=[amount(1, 4)], unmet=[], halves=[], waits_for=[], unfelt=None)
    waiting = k.Block(reason=None, unmet=["Ladder level 3 · have 1", "Mend the quay ×2 · have 0"],
                      halves=[k.Need(asked="Ladder level 3", have=1), k.Need(asked="Mend the quay ×2", have=0)], short=[], waits_for=[Wait.NEEDS], unfelt=None)
    felt = [a.Felt(need="n01", name="damp", costs_now="-15% brush speed", tone=Tone.COLD, need_out=None, brought=None, ends_at=None, ends_holding=None, helps=[], waiting=[], new_rule=None, for_mix=None),
            a.Felt(need="n02", name="peckish", costs_now="+40% biscuits eaten", tone=Tone.HUNGRY, need_out=None, brought=None, ends_at=None, ends_holding=None, helps=[], waiting=[], new_rule=None, for_mix=None),
            a.Felt(need="n03", name="yawning", costs_now="-35% brush speed", tone=Tone.TIRED, need_out=None, brought=None, ends_at=None, ends_holding=None, helps=[], waiting=[], new_rule=None, for_mix=None)]
    return {"camp": camp(), "coming": a.Coming(at=NOW + 420, later=False), "felt": felt, "opened": a.Opened(open_parts=[PagePart.BOOK, PagePart.MIX], open_skills=["k1"]), "cards": [card(1, one_tap=CardTap.START, glows=True), card(2, matters=Matters.SHORT, price=[price(1, 6, 2)], blocked=short),
                                    card(3, blocked=waiting, times=0), card(4, one_tap=CardTap.START, times=8)]}


def camp(**over: object) -> a.Camp:
    """Under way, a third of the way to its next level."""
    base = {"title": "Burrow level 1", "now": Motion(since=NOW, value=13 * Q, rate=1000, limit=None), "level_from": 10 * Q, "level_to": 20 * Q,
            "next": "level 2: the shelf holds 9 instead of 6", "held_at": None, "held_says": None}
    return a.Camp.model_validate({**base, **over})


def camp_held() -> dict[str, object]:
    """The store stands where it waits for a card."""
    return {"camp": camp(now=Motion(since=NOW, value=20 * Q - 1, rate=0, limit=None), held_at=20 * Q - 1, held_says="level 2: finish Repaint the north shed, both sides")}


def camp_last() -> dict[str, object]:
    return {"camp": camp(title="Burrow level 9", now=Motion(since=NOW, value=95 * Q, rate=1000, limit=None), level_from=90 * Q, level_to=None, next=None)}


def camp_unnamed() -> dict[str, object]:
    return {"camp": camp(next="something new")}


def camp_reached() -> dict[str, object]:
    """After `first_day`: the next level is reached."""
    return {**first_day(), "camp": camp(title="Burrow level 2", now=Motion(since=NOW, value=20 * Q, rate=1000, limit=None), level_from=20 * Q, level_to=40 * Q,
                                        next="level 3: the shelf holds 12 instead of 9")}


def one_cause() -> dict[str, object]:
    """Two rates of one cause are one row, under the cause's words."""
    return {"camp": camp(), "stores": [store(STORES[0], 12, 40, [source(1, "Sorting, row 1", 1250), source("damp", "the damp", -1100), source(None, "Other changes", -40)])]}
