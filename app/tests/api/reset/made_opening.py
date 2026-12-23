"""The first day: the player's own needs, and cards whose tap would be refused."""
from ashfall_app.api.game import around as a, work as k
from ashfall_app.api.game.base import Motion
from ashfall_app.design.opening.needs import Tone
from ashfall_app.design.opening.opens import PagePart
from ashfall_app.economy.cards import Wait
from ashfall_app.game.work import CardTap, Matters
from tests.api.reset.made_parts import amount, card, price


def first_day() -> dict[str, object]:
    short = k.Block(reason=None, short=[amount(1, 4)], unmet=[], waits_for=[])
    waiting = k.Block(reason=None, unmet=["Ladder level 3 · have 1", "Mend the quay ×2 · have 0"], short=[], waits_for=[Wait.NEEDS])
    felt = [a.Felt(need="n01", name="damp", costs_now="-15% brush speed", tone=Tone.COLD),
            a.Felt(need="n02", name="peckish", costs_now="+40% biscuits eaten", tone=Tone.HUNGRY),
            a.Felt(need="n03", name="yawning", costs_now="-35% brush speed", tone=Tone.TIRED)]
    camp = a.Camp(title="Burrow level 1", now=Motion(since=0, value=12 * 3_600_000, rate=1000, limit=None), level_from=10 * 3_600_000, level_to=20 * 3_600_000,
                  next="level 2: the shelf holds 9 instead of 6", held_at=None, held_says=None)
    return {"camp": camp, "felt": felt, "opened": a.Opened(open_parts=[PagePart.BOOK, PagePart.MIX], open_skills=["k1"]), "cards": [card(1, one_tap=CardTap.START), card(2, matters=Matters.SHORT, price=[price(1, 6, 2)], blocked=short),
                                    card(3, blocked=waiting)]}
