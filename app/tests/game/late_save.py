"""A made-up save from late in the game, as full as the sheets allow: counts are those of content/reset/sheets in December 2026."""
from dataclasses import replace

from ashfall_app.design.ids import BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, PlaceId, StateId, StretchId
from ashfall_app.economy.state import (
    CardState,
    Case,
    Claim,
    Day,
    Economy,
    Hurt,
    Ill,
    Load,
    MixRule,
    Orders,
    PartyRule,
    RaidState,
    Trip,
)
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, MixId, OfferId, SkillId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.state import Pause, StoreState
from ashfall_app.engine.mixes.mixes import CardShare, Mix, SubMix
from ashfall_app.engine.orders.orders import AtLeast, AtMost, GuardedLatch, SkillLevel, StoreValue
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.page import CardLook, Ended, LastVisit, Look, Note, Page
from ashfall_app.game.save import Save
from ashfall_app.game.versions import SAVE_FORMAT
from ashfall_app.story.state import (
    Answered,
    Asked,
    Finish,
    Reply,
    Result,
    Said,
    Scene,
    Season,
    SeasonClock,
    Since,
    Story,
)

DAYS = 400
NOW = DAYS * 86_400
TEXT = "A line of the usual length, with a few numbers such as 17 in it, as the sheets' own journal has them. "


def segment(n: int) -> Segment:
    return Segment(NOW, 10**12 + n, -(10**6) - n, 0)


def said(key: str) -> Said:
    return Said(LineKey(key), TEXT, DAYS)


def economy() -> Economy:
    people = [PersonId(f"person_{n}") for n in range(60)]
    trip = Trip(tuple(people[:5]), tuple(people[5:7]), NOW - 9_000, NOW + 9_000, {StateId("setting"): "deep", StateId("n"): 3})
    cards = {CardId(f"card_number_{n}"): CardState(stage=n % 6, pile={StoreId("wood"): n * 10**6}, last_trip=trip, turns=n)
             for n in range(400)}
    cards[CardId("card_number_1")] = CardState(work=segment(1), trip=trip, held=True, first_shown=NOW, next_party=tuple(people[:2]))
    rule = MixRule(AtMost(StoreValue(StoreId("wood")), 10**9, 2 * 10**9), (AtLeast(SkillLevel(SkillId("arcana")), 3, 3),),
                   MixId("evening"))
    return Economy(
        time=NOW,
        stores={StoreId(f"store_{n}"): StoreState(StoreId(f"store_{n}"), segment(n)) for n in range(60)},
        skills={SkillId(f"skill_{n}"): segment(n) for n in range(12)},
        cards=cards,
        mixes=tuple(Mix(MixId(f"mix {n}"), (*(CardShare(CardId(f"card_number_{c}"), 900) for c in range(8)), SubMix(MixId("mix 0"), 7)))
                    for n in range(24)),
        days={**{p: Day(MixId("evening"), (rule, rule), (True, GuardedLatch(True, (False,)))) for p in people},
              CrewId("crew"): Day(None)},
        pauses=(Pause(CardId("card_number_1"), StoreId("wood"), 10**9),),
        hurts=(Hurt(people[0], EffectId("i-1/r"), NOW - 5, NOW + 5, NOW + 10),),
        cases=(Case(Ill.FEVER, None, NOW + 7), Case(Ill.GUMS, people[2], NOW + 7, True)),
        claims=(Claim(EffectId("i-1/r"), people[3], segment(3), NOW), Claim(EffectId("i-2/r"), None, segment(4))),
        placed={p: CrewId("crew") for p in people},
        orders=Orders((StateId("fire"),), (StateId("fire"), StateId("lamp")), (PlaceId("post"),), (BillId("salt"),),
                      (PartyRule("rested", None),), {StoreId("wood"): {ConsumerId("game:fire"): 2_500}}),
        loads=(Load(PlaceId("post"), StoreId("wood"), 5, NOW - 1, NOW + 1),),
        raids=RaidState({PlaceId("post"): 999_999}, frozenset({StateId("guard")}),
                        ((PlaceId("post"), StoreId("wood"), 7), (PlaceId("post"), None, 0))),
        unpaid=frozenset({BillId("salt"), BillId("cloth")}),
        spent={EffectId(f"iv-{n % 7}/r_effect_{n}"): n for n in range(500)},
        tallies={f"hours:{p}": 10**9 for p in people},
        dusk=NOW + 20_000,
        arcana_from=7,
    )


def story() -> Story:
    then = Since(311, 290)
    scene = Scene(BeatId("K9"), tuple(said(f"l_{n}") for n in range(30)), {StoreId("wood"): -5})
    return Story(
        states={StateId(f"state_name_{n}"): (True, None, "some_value", n)[n % 4] for n in range(1_219)},
        fixed={StateId(f"fixed_{n}"): "drift" for n in range(65)},
        seen={BeatId(f"B{n}"): then for n in range(1_096)},
        unshown=(scene,),
        owed=(Finish(CardId("card_number_2"), 1, None, NOW),),
        asked={OfferId("o_new"): Asked(then), OfferId("o_old"): Asked(then, True, True)},
        answered={OfferId(f"o_question_{n}"): Answered(AnswerId("room"), Reply.YES, then) for n in range(323)},
        since={**{f"card_number_{n}": then for n in range(400)}, "start": Since(0, 0)},
        said=frozenset(LineKey(f"l_said_once_{n}") for n in range(4_100)),
        journal=tuple(said(f"l_journal_{n}") for n in range(700)),
        season=SeasonClock(then, DAYS + 3, Season.COUNTING, 9),
        last_return=LineKey("l_return_3"),
        opened=frozenset(StretchId(f"iv-{n}") for n in range(40)),
        ended=frozenset({StretchId("iv-1")}),
    )


def page() -> Page:
    finish = Finish(CardId("card_number_3"), 2, None, NOW)
    hurt = Hurt(PersonId("person_1"), EffectId("i-1/r"), NOW, NOW + 5, NOW + 10)
    look = Look(frozenset({"work", "book"}), frozenset({PlaceId("post")}), frozenset({"flats"}), frozenset({StoreId("wood")}),
                frozenset({OfferId("o_new")}), frozenset(LineKey(f"l_journal_{n}") for n in range(700)),
                {CardId(f"card_number_{n}"): CardLook(n % 6, {StoreId("wood"): 10**9}, True) for n in range(400)})
    return Page(look, tuple(Note(said(f"l_note_{n}"), True) for n in range(150)),
                LastVisit((said("l_home"),), (Ended(Result(finish, (said("l_end"),)), (hurt,)),), (said("l_talk"),)))


def late_save() -> Save:
    calendar = Calendar(20_000, DAYS, DAYS, None, 900, tuple(range(DAYS)), NOW - 60, 1, False)
    return Save(SAVE_FORMAT, 2**63 - 1, "digest", 12_345, calendar, economy(), story(), "0123456789abcdef", page())


def small_save() -> Save:
    """As late_save, with none of its long lists."""
    late = late_save()
    return replace(
        late, calendar=Calendar(20_000),
        economy=replace(late.economy, cards={}, mixes=(), days={}, spent={}, stores={}),
        story=replace(late.story, states={}, seen={}, answered={}, since={}, said=frozenset[LineKey](), journal=()), page=Page())
