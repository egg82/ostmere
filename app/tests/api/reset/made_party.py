"""The payloads of sending people, of settings and of jobs that ended: what each puts on top of an ordinary view (made.py). The odds of
any other party are client/fixtures/reset-party.ts's."""
from ashfall_app.api.game import picture as p, words as w, work as k
from ashfall_app.api.game.base import Thing
from ashfall_app.game.told import Voice
from ashfall_app.game.work import CardGroup, Matters
from tests.api.reset.made_parts import DAY, MILL, NOW, PEOPLE, Q, QUAY, TOWN, amount, card, line

ORLA, BERTRAND, SUNNIVA, PIM = PEOPLE[:4]
KEPT = ("In bed until Thursday, with a paint tin's dent in one foot.", "Out at the quay until tomorrow.", "Holding the ladder for somebody else.",
        "Won't go near the mill again.", "Standing at the paint shed's door.")
LANE = Thing(id="l3", name="Cooper's Lane")
type Over = dict[str, object]


def everybody(count: int) -> list[p.Person]:
    """A third of them can't go, for five reasons."""
    return [p.Person(person=t.id, name=t.name, face=f"face_{t.id}", stands_idle=False, day_off=False, no_work=False, short_jobs=[], in_group=None, can_go=[], crews_to_go=[], stays=None, bent=[], in_crew=None, at_place=TOWN, doing=None if i % 3 == 0 else f"{t.name}: mixing red paint by the back shed", job_name=None if i % 3 == 0 else "mixing red paint by the back shed", card=None,
                     kept=KEPT[i // 3 % 5] if i % 3 == 1 else None) for i, t in enumerate(PEOPLE[:count])]


def hurts() -> list[w.Hurt]:
    """`p16` is in bed, and `p31` is up and kept from this card for a while yet."""
    return [w.Hurt(person=t.id, name=t.name, bed_until=NOW + bed * DAY, work_until=NOW + work * DAY)
            for t, bed, work in ((PEOPLE[16], 2, 5), (PEOPLE[31], -1, 3))]


def odds(red: int) -> k.Odds:
    rows = (("o1", "The door is red", red), ("o2", "The door is pink", 99 - red), ("o3", "The ladder goes", 1))
    return k.Odds(known=True, chances=[k.Chance(outcome=o, name=n, percent=x) for o, n, x in rows])


def usual_party(count: int = 40) -> k.Party:
    going = [ORLA, SUNNIVA, PIM]
    return k.Party(
        card="c20", going=going, along=[], unnamed=0, odds=odds(62), blocked=None, cannot_go=[], trip=2 * DAY, cold=[], coats=[ORLA.id], food_units=12 * Q,
        fuel=[amount(6, 3)], hurts=hurts(), bars=[], others=[k.Candidate(person=t.person, name=t.name, kept=t.kept, odds=None if t.kept else odds(62 + i % 4))
                                     for i, t in enumerate(everybody(count)) if t.person not in {g.id for g in going}])


def free(i: int, **over: object) -> k.Card:
    """A card that takes nothing but people."""
    base: Over = {"stages": [], "price": [], "work": 0, "matters": Matters.NOTHING}
    return card(i, CardGroup.COULD_START, **{**base, **over})


def board() -> Over:
    """Seven cards that need people, for forty to choose from. `c21` takes one, nobody knows the chances of `c22`, `c23` can end in nine
    ways, `c24` has room for fewer than went last time, `c25` for more, and `c26` has never been sent."""
    return {"people": everybody(40), "cards": [
        free(20, least=2, most=4, if_empty=usual_party(), usual=[ORLA.id, SUNNIVA.id, PIM.id]),
        free(21, least=1, most=1, usual=[SUNNIVA.id]), free(22, least=1, most=3, usual=[ORLA.id]),
        free(23, least=1, most=3, usual=[ORLA.id, PIM.id]), free(24, least=1, most=2, usual=[ORLA.id, SUNNIVA.id, PIM.id]),
        free(25, least=3, most=5, usual=[ORLA.id, PIM.id]), free(26, least=2, most=3)]}


def sent() -> Over:
    """The save once `c20`'s usual party has gone."""
    out = card(20, CardGroup.UNDER_WAY, least=2, most=4, stages=[], price=[], matters=Matters.TIME_LEFT, back_at=NOW + 2 * DAY,
               out=[ORLA, SUNNIVA, PIM])
    return {"actions": 313, "people": everybody(40), "cards": [out, free(21, least=1, most=1, usual=[SUNNIVA.id])]}


def settings(coat: str = "slow") -> Over:
    """`c27` has two settings, and `c28` one for each of four places, with three things to choose from."""
    speeds = [k.Option(option="slow", name="Slowly", effect="Uses half the paint, and takes a day more.", cost=[], blocked=None),
              k.Option(option="fast", name="Fast", effect="Done by tonight.", cost=[], blocked=None)]
    colours = [k.Option(option="red", name="Red", effect="Two coats, and everybody can see it from the hill.", cost=[], blocked=None),
               k.Option(option="blue", name="Pale blue", effect="One coat.", cost=[], blocked=None), k.Option(option="none", name="Leave it", effect="No paint is used.", cost=[], blocked=None)]
    both = [k.Setting(setting="v1", name="How to paint", at_place=None, option=coat, options=speeds, counts_from="From the next coat."),
            k.Setting(setting="v2", name="What colour", at_place=None, option="red", options=colours, counts_from="From the next door.")]
    each = [k.Setting(setting=f"v{i + 3}", name="What colour", at_place=t, option=("red", "none", "blue", "red")[i], options=colours,
                      counts_from="From the next cart.") for i, t in enumerate((TOWN, MILL, QUAY, LANE))]
    return {"cards": [card(27, settings=both), card(28, settings=each)]}


def ended(hurt: bool) -> Over:
    """A job of `c20`, which can be sent again, and with nobody hurt one of a card that has gone."""
    bad = w.Ended(replaced=False, at=86000, unheard=False, left_undone=False, gained=[], card="c20", name=card(20).name, result=Thing(id="o3", name="The ladder goes"), hurts=[
        w.Hurt(person=t.id, name=t.name, bed_until=NOW + d * DAY, work_until=NOW + 2 * d * DAY) for t, d in ((SUNNIVA, 2), (PIM, 5))],
        lines=[line(6, "It held until he let go of it.", Voice.PERSON, SUNNIVA)])
    good = w.Ended(replaced=False, at=86000, unheard=False, left_undone=False, gained=[], card="c20", name=card(20).name, result=Thing(id="o1", name="The door is red"), hurts=[],
                   lines=[line(7, "You can see it from the hill."), line(8, "I only fell in the tin once.", Voice.PERSON, PIM)])
    gone = w.Ended(replaced=False, at=86000, unheard=False, left_undone=False, gained=[], card="c40", name="Wash the brushes", result=None, hurts=[], lines=[line(9, "They're clean.")])
    return {**board(), "ended": [bad] if hurt else [good, gone]}


PARTIES: dict[str, Over] = {
    "sending/board": board(), "sending/sent": sent(), "sending/settings": settings(), "sending/changed": {**settings("fast"), "actions": 313},
    "sending/ended_well": ended(False), "sending/ended_hurt": ended(True),
}
