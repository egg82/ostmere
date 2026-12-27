"""A made-up save from late in the game, as full as the sheets allow: counts are those of content/reset/sheets in December 2026.
Its ids are made up too, or a compiled catalogue's (`Ids.of`), where a visit has to read them."""
from dataclasses import dataclass, replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, PlaceId, StateId, StretchId
from ashfall_app.economy.state import (AmountMark, CardShare, CardState, Case, Claim, Day, Economy, Hurt, Ill, Learned,
                                       Load, Mix, MixRule, MixShare, OnStore, Orders, Otherwise, PartyRule, Pick, RaidState, SeasonIs, Trip)
from ashfall_app.economy.placing.record import TownMix, TownMixes
from ashfall_app.economy.skills.tops import lift_of
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, MixId, OfferId, SkillId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.state import Pause
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.page import STOOD, CardLook, Ended, LastVisit, Look, Note, Page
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


@dataclass(frozen=True)
class Ids:
    """What a late save names, and how many of each. The made-up ones need no catalogue."""

    people: tuple[str, ...] = tuple(f"person_{n}" for n in range(60))
    cards: tuple[str, ...] = tuple(f"card_number_{n}" for n in range(400))
    stages: tuple[int, ...] = (6,) * 400
    """The most stages each of `cards` can have up."""
    stores: tuple[str, ...] = tuple(f"store_{n}" for n in range(60))
    open: tuple[str, str] = ("o_new", "o_old")
    """The questions on screen, the second in its second asking."""
    answered: tuple[str, ...] = tuple(f"o_question_{n}" for n in range(323))
    seen: tuple[str, ...] = tuple(f"B{n}" for n in range(1_096))
    stretches: tuple[str, ...] = tuple(f"iv-{n}" for n in range(40))
    wood: tuple[str] = ("wood",)
    """The one store that the piles, rules and loads are of."""
    skills: tuple[tuple[str, tuple[str, ...]], ...] = tuple((f"skill_{n}", tuple(f"i-1/lift_{n}_{m}" for m in range(6))) for n in range(12))
    """Each skill with the lifts of its top that it has had."""

    @classmethod
    def of(cls, made: Catalogue) -> "Ids":
        """The first of each in the catalogue's own order, up to the made-up counts, but the questions on screen, which are its
        last two."""
        most = cls()
        cards = tuple(made.cards.values())[:len(most.cards)]
        first, again = tuple(made.questions)[-2:]
        lifts = dict[str, list[str]]()
        for effect in made.effects.values():
            if (skill := lift_of(effect)) is not None:
                lifts.setdefault(skill, []).append(effect.id)
        return cls(tuple(made.people)[:len(most.people)], tuple(c.id for c in cards), tuple(c.stages or 0 for c in cards),
                   tuple(sorted(made.stores))[:len(most.stores)], (first, again),
                   tuple(made.questions)[:len(most.answered)], tuple(made.beats)[:len(most.seen)],
                   tuple(s.id for s in made.stretches)[:len(most.stretches)],
                   (sorted(made.stores)[0],), tuple((skill, tuple(had[:6])) for skill, had in lifts.items())[:len(most.skills)])


def segment(n: int) -> Segment:
    return Segment(NOW, 10**12 + n, -(10**6) - n, 0)


def said(key: str) -> Said:
    return Said(LineKey(key), TEXT, DAYS)


def economy(ids: Ids) -> Economy:
    people = [PersonId(p) for p in ids.people]
    names = [CardId(c) for c in ids.cards]
    trip = Trip(tuple(people[:5]), tuple(people[5:7]), NOW - 9_000, NOW + 9_000, {StateId("setting"): "deep", StateId("n"): 3})
    cards = {card: CardState(stage=min(n % 6, ids.stages[n]), pile={StoreId(ids.wood[0]): n * 10**6}, last_trip=trip, turns=n)
             for n, card in enumerate(names)}
    cards[names[1]] = CardState(work=segment(1), trip=trip, held=True, first_shown=NOW, next_party=tuple(people[:2]))
    rules = (MixRule(OnStore(StoreId(ids.wood[0]), False, AmountMark(10**9), AmountMark(2 * 10**9)), MixId("evening")),
             MixRule(SeasonIs("wet"), MixId("evening")), MixRule(Otherwise(), MixId("evening")))
    return Economy(
        time=NOW,
        stores={StoreId(store): segment(n) for n, store in enumerate(ids.stores)},
        skills={SkillId(skill): Learned(segment(n), tuple(EffectId(lift) for lift in had), n, n, n) for n, (skill, had) in enumerate(ids.skills)},
        cards=cards,
        mixes=tuple(Mix(MixId(f"mix {n}"), f"Mix {n}",
                        (*(CardShare(card, 900) for card in names[:8]), MixShare(MixId("mix 0"), 7)))
                    for n in range(24)),
        days={**{p: Day(MixId("evening"), rules, (0,)) for p in people},
              CrewId("crew"): Day(None)},
        pauses=(Pause(names[1], StoreId(ids.wood[0]), 10**9),),
        hurts=(Hurt(people[0], EffectId("i-1/r"), NOW - 5, NOW + 5, NOW + 10),),
        cases=(Case(Ill.FEVER, None, NOW + 7), Case(Ill.GUMS, people[2], NOW + 7, True)),
        claims=(Claim(EffectId("i-1/r"), people[3], segment(3), 3, NOW), Claim(EffectId("i-2/r"), None, segment(4), 5)),
        placed={p: CrewId("crew") for p in people},
        town_mixes=TownMixes((TownMix(CrewId("town_2"), "Second"),), 2),
        orders=Orders((StateId("fire"),), (StateId("fire"), StateId("lamp")), (PlaceId("post"),), (BillId("salt"),),
                      (PartyRule(Pick.RESTED, None),), {StoreId(ids.wood[0]): {ConsumerId("game:fire"): 2_500}}),
        loads=(Load(PlaceId("post"), StoreId(ids.wood[0]), 5, NOW - 1, NOW + 1),),
        raids=RaidState({PlaceId("post"): 999_999}, frozenset({StateId("guard")}),
                        ((PlaceId("post"), StoreId(ids.wood[0]), 7), (PlaceId("post"), None, 0))),
        unpaid=frozenset({BillId("salt"), BillId("cloth")}),
        spent={EffectId(f"iv-{n % 7}/r_effect_{n}"): n for n in range(500)},
        tallies={f"hours:{p}": 10**9 for p in people},
        dusk=NOW + 20_000,
        arcana_from=7,
        parted=frozenset({StoreId(ids.wood[0])}),
    )


def story(ids: Ids) -> Story:
    then = Since(311, 290)
    first, again = (OfferId(q) for q in ids.open)
    scene = Scene(BeatId(ids.seen[-1]), tuple(said(f"l_{n}") for n in range(30)), {StoreId(ids.wood[0]): -5})
    return Story(
        states={StateId(f"state_name_{n}"): (True, None, "some_value", n)[n % 4] for n in range(1_219)},
        fixed={StateId(f"fixed_{n}"): "drift" for n in range(65)},
        seen={BeatId(beat): then for beat in ids.seen},
        unshown=(scene,),
        owed=(Finish(CardId(ids.cards[2]), 1, None, NOW),),
        asked={first: Asked(then), again: Asked(then, True, then)},
        answered={OfferId(q): Answered(AnswerId("room"), Reply.YES, then) for q in ids.answered},
        stages={"c1@1": Since(3, 2)}, since={**{card: then for card in ids.cards}, "start": Since(0, 0)},
        said=frozenset(LineKey(f"l_said_once_{n}") for n in range(4_100)),
        journal=tuple(said(f"l_journal_{n}") for n in range(700)),
        season=SeasonClock(then, DAYS + 3, Season.COUNTING, 9, DAYS - 1),
        last_return=LineKey("l_return_3"),
        opened=frozenset(StretchId(s) for s in ids.stretches),
        ended=frozenset({StretchId("iv-1")}),
        landed=(replace(scene, beat=BeatId(ids.seen[0])),),
    )


def page(ids: Ids) -> Page:
    finish = Finish(CardId(ids.cards[3]), 2, None, NOW)
    hurt = Hurt(PersonId(ids.people[1]), EffectId("i-1/r"), NOW, NOW + 5, NOW + 10)
    look = Look(frozenset({"work", "book"}), frozenset({PlaceId("post")}), frozenset({"flats"}), frozenset({StoreId(ids.wood[0])}),
                frozenset({OfferId(ids.open[0])}), frozenset(LineKey(f"l_journal_{n}") for n in range(700)),
                {CardId(card): CardLook(n % 6, {StoreId(ids.wood[0]): 10**9}, True) for n, card in enumerate(ids.cards)}, frozenset(PersonId(p) for p in ids.people), used=frozenset(CardId(card) for card in ids.cards))
    return Page(look, tuple(Note(said(f"l_note_{n}"), True) for n in range(150)),
                LastVisit((said("l_home"),), (Ended(Result(finish, (said("l_end"),)), (hurt,), True),), (said("l_talk"),)), top_line=said("l_top"),
                stood=tuple(said(f"l_stood_{n}") for n in range(STOOD)), had_used=True)


def late_save(ids: Ids = Ids()) -> Save:
    calendar = Calendar(20_000, DAYS, DAYS, None, 900, tuple(range(DAYS)), NOW - 60, 1, False)
    return Save(SAVE_FORMAT, 2**63 - 1, "digest", 12_345, calendar, economy(ids), story(ids),
                "0123456789abcdef", page(ids))


def small_save() -> Save:
    """As late_save, with none of its long lists."""
    late = late_save()
    return replace(
        late, calendar=Calendar(20_000),
        economy=replace(late.economy, cards={}, mixes=(), days={}, spent={}, stores={}),
        story=replace(late.story, states={}, seen={}, answered={}, since={}, said=frozenset[LineKey](), journal=()), page=Page())
