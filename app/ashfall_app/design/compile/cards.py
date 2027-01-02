"""Cards, crews and the season's bill."""
from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction

from ...engine.core.ids import CardId, OfferId, SkillId, StoreId
from ..cards import (Again, Bent, BillLine, ByCrew, ByParty, Card, Crew, Due, EachSeason, Mark, Member, Outcome, SaysLeft, Setting, Standing)
from ..conditions import ALWAYS, Case, Cases, Condition, Not, Value
from ..effects import CardTarget, CrewTarget, Do, Effect, On, Per, PersonTarget, StateTarget, StoreTarget, Target, Who
from ..ids import PLAYER, BillId, CrewId, EffectId, OutcomeId, PersonId, PlaceId, StateId, StretchId
from ..parts.town_needs import Gives, Meets
from ..sets import read_sets
from ..sum_index import item_key
from ..targets import exact
from .source import Json, Source, both, is_record
from .story import people

LAID_UP = ("stay_off", "laid_up", "second_hurt", "frost_3_down", "frost_4_down", "frost_5_down", "clawed_down", "guard_hurt",
           "crack_down", "house_hurt", "far_guard", "house_stands")
"""EN106's states. Each names whoever goes on no walk."""
NEVER: Condition = Not(ALWAYS)
STANDS_IN = {"second_hurt": "second_off"}
NOT_WITH_PASSES = ("who", "crew", "hours_out", "at_share", "kind", "lands", "at_once")
"""What says who does a card, or when it is done in another way."""


def told(pays: list[Json]) -> Mapping[StoreId, Fraction]:
    """By the item, the first word of `what`, of each `on: said` entry that names its number and is the item's only one."""
    said = [(StoreId(item_key(p["what"].split(",")[0])), p["amount"]) for p in pays if p["acts"]["on"] == "said"]
    items = [item for item, _ in said]
    return {item: exact(n) for item, n in said if items.count(item) == 1 and isinstance(n, int | float)}


def may_be_none[T](cases: Cases[T], none: Callable[[T], bool]) -> bool:
    """In one case it is nothing, or no case may hold."""
    return any(none(case.value) for case in cases) or not any(case.when == ALWAYS for case in cases)


def ends_in_time(card: Card) -> None:
    """A card with no end that asks nothing in a case would go round at one instant in it. One that waits for light comes once a morning."""
    asks = any(case.value for case in (*card.inputs, *card.work_hh)) or card.hours_out is not None
    if card.stages is not None or card.standing or card.at_dawn or not asks:
        return
    away = card.hours_out if isinstance(card.doer, ByParty) and not card.at_share else None
    if (may_be_none(card.inputs, lambda price: not any(price.values())) and may_be_none(card.work_hh, lambda work: not work)
            and (away is None or may_be_none(away, lambda hours: not hours))):
        raise ValueError("it has no end, and in one case asks no work, price or time")


def stage_hours(effect: Effect) -> CardId | None:
    """The card whose every stage this rate asks so many hand-hours more of, while it holds."""
    if not (effect.on is On.NEED and effect.op is Do.ADD and effect.per is Per.EACH and effect.at_end
            and effect.reaches == (StoreTarget(StoreId("hand_hours")),) and len(effect.each) == 1):
        return None
    return effect.each[0].card if isinstance(effect.each[0], CardTarget) else None


def more_hours(effects: Iterable[Effect]) -> Mapping[CardId, Cases[Fraction]]:
    """By card, what its rates add to every stage, in the order of the rates."""
    found: dict[CardId, list[Case[Fraction]]] = {}
    for effect in effects:
        if (card := stage_hours(effect)) is not None and isinstance(effect.amount, Fraction):
            found.setdefault(card, []).append(Case(effect.when, effect.amount))
    return {card: tuple(cases) for card, cases in found.items()}


def choices(values: list[Value]) -> tuple[Value, ...]:
    return tuple(values)


class Cards:
    def __init__(self, src: Source, effects: Mapping[EffectId, Effect]) -> None:
        self.src, self.effects = src, effects
        self.more = more_hours(effects.values())

    def card(self, at: str, r: Json) -> Card:
        src, name, again = self.src, r["id"], r.get("again")
        standing = r.get("kind") == "standing"
        self.timed(r)
        skill = src.cases(r.get("skill"), "skill", lambda s: None if s is None else SkillId(s))
        setting: Json | list[Json] = r.get("setting") or list[Json]()
        settings = setting if isinstance(setting, list) else [setting]
        paid = [(self.effects.get(EffectId(f"{at}/{name}/pays/{n}")), p.get("stage")) for n, p in enumerate(r["pays"])]
        season = again.removeprefix("season:") if again and again.startswith("season:") else None
        made = Card(
            CardId(name), StretchId(at), PlaceId(r["place"]),
            src.opened(at, src.when(r["when"]), *src.shut.get(name, ()), name=name), self.doer(r), r["stages"],
            src.cases(r["inputs"], "inputs", self.stores), src.cases(r["work_hh"], "work_hh", exact), skill,
            src.cases(r["hours_out"], "hours", int) if "hours_out" in r else None,
            {stage: both(*(src.when(n["until"]) for n in r["needs"] if n["stage"] == stage))
             for stage in dict.fromkeys(n["stage"] for n in r.get("needs", ()))},
            tuple((effect, stage) for effect, stage in paid if effect is not None), self.stores(r.get("brings", {})),
            tuple(Mark(src.when(m["when"]), read_sets(m["sets"])) for m in r.get("marks", ())),
            tuple(Outcome(OutcomeId(o["id"]), src.when(o.get("when")), src.cases(o["odds"], "odds", exact), read_sets(o["sets"]), o.get("worst", False),
                          o.get("harms", False)) for o in r.get("outcomes", ())),
            src.when(r.get("odds_known")),
            tuple(Setting(StateId(s["state"]), src.cases(s["values"], "values", choices)) for s in settings),
            self.standing(r) if standing else None, src.when(r["until"]) if "until" in r else None,
            Again(again) if again in ("night", "tap") else EachSeason(season) if season
            else both(src.when(again), *src.shut.get(name, ())) if again else None,
            tuple((src.when(t["when"]), CardId(t["card"])) for t in r.get("takes_over", ())), r.get("lands") == "light",
            r.get("crosses", False), r.get("street"), r.get("heat") == "full", r.get("at_once", False),
            r.get("at_share", False), src.cases(r["spot"], "spot", src.spot) if "spot" in r else (), r.get("lesson", False),
            self.left(r), told(r["pays"]), r.get("passes", False), r.get("glows", False),
            self.practice(r), r.get("on_tasks", False), home_between=r.get("home_between", False), bars=r.get("bars", False),
            more_hh=self.more.get(CardId(name), ()) if r["stages"] else ())
        ends_in_time(made)
        return made

    def timed(self, r: Json) -> None:
        if not r.get("passes"):
            return
        if named := [key for key in NOT_WITH_PASSES if r.get(key)]:
            raise ValueError(f"it passes by itself, and has {named}")
        if any("own_days" in case.value for case in self.src.cases(r["inputs"], "inputs", self.stores)):
            raise ValueError("it passes by itself, and takes days of the player's own")
        if not all(case.value > 0 for case in self.src.cases(r["work_hh"], "work_hh", exact)):
            raise ValueError("it passes by itself, in no time")

    def practice(self, r: Json) -> Fraction:
        if "practice_hh" in r and r["skill"] is None:
            raise ValueError("it has practice, and no skill that it counts toward")
        return exact(r.get("practice_hh", 0))

    def left(self, r: Json) -> PersonId | None:
        who = self.crew_of(r).get("left")
        if who is not None and who not in self.src.targets.known.ids["person"]:
            raise ValueError(f"nobody is {who!r}")
        return None if who is None else PersonId(who)

    def stores(self, raw: Json) -> Mapping[StoreId, Fraction]:
        """A card's own days and hours stand among its inputs under their item's name, as the sheets have them."""
        unknown = set(raw) - self.src.targets.known.ids["store"]
        if unknown:
            raise ValueError(f"no store {sorted(unknown)}")
        return {StoreId(item): exact(n) for item, n in raw.items()}

    def standing(self, r: Json) -> Standing:
        def flow(key: str) -> tuple[tuple[StoreId, Fraction], ...]:
            return tuple(item for m in r.get(key, ()) for item in self.stores({m["what"]: m["amount"]}).items())
        out_of = self.counted(r["out_of"]) if "out_of" in r else None
        if out_of and not r.get("makes"):
            raise ValueError("out_of carries the first thing it makes, and it makes nothing")
        return Standing(flow("makes"), flow("takes"), None if r.get("by_itself") is None else exact(r["by_itself"]),
                        self.src.when(r["retired_by"]) if "retired_by" in r else None, self.pool(r.get("pool")),
                        self.src.cases(r["share_to"], "card", self.heir) if "share_to" in r else (),
                        tuple((StateId(name), int(exact(made))) for name, made in r.get("thins", {}).items()),
                        SaysLeft(self.src.when(left["when"]), left["word"]) if (left := r.get("says_left")) else None, out_of, self.load(r),
                        self.meets(r["meets"]) if "meets" in r else None)

    def meets(self, raw: Json) -> Meets:
        return Meets(raw["need"], tuple(Gives(exact(g["hours"]), self.src.when(g.get("when")), tuple(self.src.rate("", n) for n in g.get("lit", ())))
                                        for g in raw["gives"]))

    def load(self, r: Json) -> Fraction | None:
        if "load" not in r:
            return None
        if not r.get("by_itself") or not r.get("takes"):
            raise ValueError("a load is laid on what works by itself and takes something")
        return exact(r["load"])

    def counted(self, name: str) -> StoreId:
        if not any(r["id"] == name and r["kind"] == "count" and r.get("odd") for _, r in self.src.rows["states"]):
            raise ValueError(f"nothing is carried out of {name}, which is no count the game keeps")
        return StoreId(name)

    def heir(self, name: str) -> CardId:
        if all(name != r["id"] or r.get("kind") != "standing" for _, r in self.src.rows["play"]):
            raise ValueError(f"its share can't go to {name}, which is no standing card")
        return CardId(name)

    def pool(self, name: str | None) -> EffectId | None:
        if name is None:
            return None
        found = [i for i in self.effects if i == name or i.count("/") == 1 and i.endswith(f"/{name}")]
        if len(found) != 1:
            raise ValueError(f"pool {name} names {len(found)} rates")
        return found[0]

    def member(self, raw: str | Json) -> Member:
        name, when = (raw, ALWAYS) if isinstance(raw, str) else (raw["person"], self.src.when(raw["when"]))
        ids = self.src.targets.known.ids
        if name == "anyone":
            return Member(None, when)
        if name in ids["person"]:
            return Member(PersonTarget(PersonId(name)), when)
        if name in ids["crew"]:
            return Member(CrewTarget(CrewId(name)), when)
        if name in ids["state"]:
            return Member(StateTarget(StateId(name)), when)
        raise ValueError(f"nobody is {name!r}")

    def crew_of(self, r: Json) -> Json:
        return r.get("crew") or {"kind": "anyone"}

    def doer(self, r: Json) -> ByParty | ByCrew:
        if r.get("passes"):
            return ByCrew(None, None, None, ())
        who, crew = r["who"], self.crew_of(r)
        if is_record(who):
            return self.party(r, who)
        along: list[str | Json] = crew.get("with", [])
        kinds: dict[str, Who | None] = {"anyone": None, "player": PersonTarget(PLAYER)}
        lead = (CrewTarget(CrewId(crew["of"])) if crew["kind"] == "crew" else StateTarget(StateId(crew["of"]))
                if crew["kind"] == "state" else kinds[crew["kind"]])
        per: Target | None = self.src.targets.reach("per", crew["per"]).targets[0] if "per" in crew else None
        return ByCrew(lead, crew.get("slots"), per, tuple(self.member(m) for m in along))

    def party(self, r: Json, who: Json) -> ByParty:
        src = self.src
        out: list[Json] = who.get("leaves_out", [])
        walk = bool(r.get("crosses") or r.get("hours_out"))
        told = " ".join(m["when"] for m in out)
        named = [STANDS_IN[s] if s in STANDS_IN and STANDS_IN[s] in told else s for s in LAID_UP] if walk else []
        waits: Condition = src.when(who["waits"]) if "waits" in who else ALWAYS if r.get("outcomes") else NEVER
        return ByParty(src.cases(who["slots"], "slots", int), who.get("least", 1), people(who, "from"), people(who, "if_empty"),
                       waits, (*(self.member(m) for m in out), *(Member(StateTarget(StateId(s)), ALWAYS) for s in named)),
                       tuple(self.member(m) for m in who.get("with", ())), people(who, "alone"),
                       tuple(CardId(c) for c in who.get("party_of", ())), src.when(who["held"]) if "held" in who else None,
                       CrewId(who["fill"]) if "fill" in who else None)

    def crew(self, at: str, r: Json) -> Crew:
        size = r["size"]
        return Crew(CrewId(r["crew"]), self.src.opened(at, self.src.when(r["when"])), PersonId(r["lead"]) if r["lead"] else None,
                    tuple(self.member(m) for m in r["members"]), StateId(size) if isinstance(size, str) else size, people(r, "hold"),
                    StretchId(at), tuple(CardId(c) for c in r.get("works", [])),
                    r.get("open", False))

    def named(self, name: str) -> EffectId | CardId | OfferId:
        """A bill's `<stretch>/<id>`: an effect keeps its stretch, a card or a question has none."""
        if EffectId(name) in self.effects:
            return EffectId(name)
        _, _, bare = name.partition("/")
        if any(name == f"{at}/{r['id']}" for kind in ("play", "offers") for at, r in self.src.rows[kind]):
            return CardId(bare)
        raise ValueError(f"names nothing that is there: {name}")

    def act(self, name: str) -> EffectId | CardId:
        return EffectId(name) if EffectId(name) in self.effects else CardId(self.named(name))

    def bill(self, _: str, r: Json) -> BillLine:
        src, back = self.src, r["back"]
        unpaid: Json = r["unpaid"] or {}
        off: list[str] = unpaid.get("off", [])
        on: list[str] = unpaid.get("on", [])
        holds: list[str] = unpaid.get("holds", [])
        priced: list[str] = r["price"]
        price = tuple(self.named(i) for i in priced)
        again: Due | OfferId | tuple[EffectId | CardId, ...] | None = Due.TURN if back == "pay" else None
        if back == "answer":
            again = OfferId(price[0])
        elif isinstance(back, list):
            rebuilt: list[str] = r["back"]
            again = tuple(self.act(i) for i in rebuilt)
        return BillLine(BillId(r["id"]), price, src.when(r["joins"]), src.when(r["leaves"]) if r["leaves"] else None,
                        frozenset(r["seasons"]), frozenset(Due(p) for p in r["pays"]), r["order"], read_sets(r.get("sets", {})),
                        read_sets(unpaid.get("sets", {})), tuple(self.act(i) for i in off),
                        tuple(EffectId(self.named(i)) for i in on),
                        tuple(StateId(s) for s in holds), again, tuple(CardId(self.named(i)) for i in r.get("after", ())),
                        StateId(unpaid["lowers"]) if "lowers" in unpaid else None)


def abilities_of(src: Source, roster: Mapping[PersonId, object], cards: Iterable[Card],
                 effects: Iterable[Effect]) -> dict[PersonId, Cases[Bent]]:
    """Each person's rows, those with a `when` first: one that holds stands in place of the one without."""
    skills = {case.value for card in cards for case in card.skill}
    pacing = tuple(e for e in effects if e.on in (On.SPEED, On.YIELD))
    found: dict[PersonId, list[Case[Bent]]] = {}

    def row(_: str, r: Json) -> None:
        who = PersonId(r["person"])
        if who not in roster:
            raise ValueError("no such person")
        cant, slow, good = (tuple(SkillId(s) for s in r[key]) for key in ("cant", "slow", "good"))
        each = [*set(cant), *set(slow), *set(good)]
        if unknown := sorted(set(each) - skills):
            raise ValueError(f"no card has the skill {', '.join(unknown)}")
        if twice := sorted({s for s in each if each.count(s) > 1}):
            raise ValueError(f"{', '.join(twice)} is in two of `cant`, `slow` and `good`")
        rows = found.setdefault(who, [])
        when = src.when(r.get("when"))
        if when == ALWAYS and any(case.when == ALWAYS for case in rows):
            raise ValueError("a second row needs a `when`")
        named = tuple(e.id for e in pacing if PersonTarget(who) in (*e.reaches, *e.within))
        rows.insert(sum(case.when != ALWAYS for case in rows) if when != ALWAYS else len(rows), Case(when, Bent(cant, slow, good, named)))

    list(src.each("abilities", row))
    return {who: tuple(rows) for who, rows in found.items()}
