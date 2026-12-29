"""Rates, `pays`, costs and gifts to Effect (EN3). The caller gives the parser of conditions."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ..engine.core.ids import CardId, OfferId, StoreId
from .conditions import ALWAYS, Atom, Condition, Fact, Join, Not, Op
from .effects import (Bound, CardTarget, Cause, Do, Effect, Meant, Measured, On, Per, PersonTarget, ShownAs, SkillTarget,
                      StoreTarget)
from .parts.kept import Holder, Laid
from .ids import EffectId, PersonId, StateId
from .parts.after import After
from .parts.cart_load import CartLoad
from .targets import Reach, Record, Targets, UnknownTarget, exact, names, top_of

type Parse = Callable[[str], Condition]
MEANT = {On.TIME: (Meant.BETWEEN, Meant.FLATS_AGAIN, Meant.LATE, Meant.WORK), On.SPEED: (Meant.LEARNING,)}


@dataclass(frozen=True)
class EffectCompiler:
    targets: Targets
    parse: Parse
    rates: Mapping[str, tuple[str, ...]]
    """Each rate id, with the stretches that have one (EN4)."""

    def rate(self, stretch: str, record: Record) -> Effect:
        made = self._acts(f"{stretch}/{record['id']}", record)
        assert made is not None, "a rate can't be `said`"
        after: Record | None = record.get("after")
        load: Record | None = record.get("load")
        if "cuts" in record and not (record["cuts"] and made.on is On.NEED and made.op is Do.TIMES):
            raise ValueError("`cuts` is a list of one rate or more, on a need's `times`")
        if "instead_of" in record and not (record["instead_of"] and made.on is On.NEED):
            raise ValueError("`instead_of` is a list of one store or more, on a need")
        if record.get("head_start") is not None and made.amount != 2:
            raise ValueError("a `head_start` is paid out an hour for an hour, so its `amount` is 2")
        pool, beside = (None if record.get(key) is None else self.rate_id(stretch, str(record[key])) for key in ("pool", "goes_out_with"))
        return replace(made, at_end=made.per is Per.EACH and record["acts"].get("for") != "load", when=self._waited(made.when, record), takes_over=tuple(self.rate_id(stretch, i) for i in names(record, "takes_over")),
                       cuts=tuple(self.rate_id(stretch, i) for i in names(record, "cuts")),
                       out_of=self._out_of(record), instead_of=tuple(StoreId(i) for i in names(record, "instead_of")), pool=pool, goes_out_with=beside, shown_as=_shown_as(record.get("shown_as")),
                       draws=_draws(record.get("draws")), no_cap=bool(record.get("no_cap", False)), past_floor=bool(record.get("past_floor", False)),
                       hurt=None if record.get("hurt") is None else Laid(record["hurt"]),
                       clears=None if record.get("clears") is None else StateId(str(record["clears"])),
                       in_place_of=None if record.get("in_place_of") is None else StateId(str(record["in_place_of"])),
                       first_waits_for=None if record.get("first_waits_for") is None else OfferId(str(record["first_waits_for"])),
                       out_as=None if record.get("out_as") is None else str(record["out_as"]),
                       but=tuple(PersonId(i) for i in names(record, "but")), cards=tuple(CardId(i) for i in names(record, "cards")),
                       claim_as=None if record.get("claim_as") is None else str(record["claim_as"]),
                       head_start=_whole(record.get("head_start")),
                       after=None if after is None else self._after(stretch, after),
                       load=None if load is None else CartLoad(*(self.rate_id(stretch, str(load[key])) for key in ("rate", "worth"))))

    def narrowed(self, at: str, record: Record) -> str | None:
        """A phrase of a rate's that adds a condition its `when` doesn't say, unless it is itself written as one."""
        own, acts = self._when(record, ()), record["acts"]
        for field in ("scope", "for"):
            if (word := acts.get(field)) is None:
                continue
            held = self._when({}, (self._word(field, acts, at),))
            if not _says(own, held) and self._written(str(word)) != held:
                return str(word)
        return None

    def _written(self, word: str) -> Condition | None:
        try:
            return self.parse(word)
        except ValueError:
            return None

    def _after(self, stretch: str, after: Record) -> After:
        days = int(exact(after["days"]))
        if "card" in after:
            return After(None, days, CardId(str(after["card"])))
        return After(self.rate_id(stretch, str(after["rate"])), days)

    def _waited(self, when: Condition, record: Record) -> Condition:
        """The rate's `when`, and that its card's wait is over. A save with no day for the card finished it before one was kept, and has
        waited. A rate that counts the card's stages waits by each instead (economy/settling/counts.py)."""
        after: Record | None = record.get("after")
        if after is None or "card" not in after or record["acts"].get("for") == "stage":
            return when
        over = Not(Atom(Fact.DAYS, str(after["card"]), Op.UNDER, int(exact(after["days"]))))
        return over if when == ALWAYS else Join(True, (when, over))

    def _out_of(self, record: Record) -> StoreId | None:
        """A `from` that names no store says what supplies an amount the game works out, in words for people."""
        source = record.get("from")
        if source is None:
            return None
        row = self.targets.rows.get(("of", str(source)), [{"kind": "store", "ids": [source]}])[0]
        try:
            store = self.targets.target("store", names(row, "ids")[0]) if row["kind"] == "store" else None
        except UnknownTarget:
            store = None
        if isinstance(store, StoreTarget):
            return store.store
        if record["amount"] != "game":
            raise ValueError(f"comes out of {source!r}, which is no store")
        return None

    def pays(self, card: str, n: int, record: Record) -> Effect | None:
        """None for `said`: something else does the work."""
        return self._acts(f"{card}/pays/{n}", record)

    def cost(self, answer: str, n: int, word: str, amount: object, when: str = "always") -> Effect:
        """`answer` is `<question>/<answer>`."""
        row = self.targets.row("cost", word)
        on = On(row["as"])
        unit = row.get("unit")
        return Effect(EffectId(f"{answer}/cost/{n}"), on, word, Do.TAKE, exact(amount), Per.ONCE, None,
                      self.targets.reach("cost", word).targets, when=self._when({"when": when}, ()),
                      unit=None if unit is None else str(unit))

    def gift(self, source: str, n: int, record: Record, takes: bool = False) -> Effect:
        """One entry of `gives` or `takes` whose amount is a number; any other word than a part's is a problem."""
        store = str(record["what"])
        row = self.targets.rows.get(("gift", store), [{"ids": [store]}])[0]
        return Effect(EffectId(f"{source}/{'takes' if takes else 'gives'}/{n}"), On.STORE, store, Do.TAKE if takes else Do.ADD,
                      exact(record["amount"]), Per.ONCE, None, (self.targets.target("store", names(row, "ids")[0]),),
                      when=self._when(record, ()), upto=_upto(row.get("upto")))

    def rate_id(self, stretch: str, name: str) -> EffectId:
        """A rate named by another record. A bare id is its own stretch's, or the only one there is."""
        if "/" in name:
            at, bare = name.split("/", 1)
            if at in self.rates.get(bare, ()):
                return EffectId(name)
            raise ValueError(f"names a rate that isn't there: {name}")
        found = self.rates.get(name, ())
        if len(found) > 1:
            raise ValueError(f"{name} is in {' and '.join(found)}: name its stretch")
        if not found:
            raise ValueError(f"names a rate that isn't there: {name}")
        return EffectId(f"{found[0]}/{name}")

    def _acts(self, at: str, record: Record) -> Effect | None:
        acts: Record = record["acts"]
        if acts["on"] == "said":
            return None
        on, of = On(acts["on"]), str(acts["of"])
        op, per = Do(acts["op"]), Per.STANDING if acts.get("per") is None else Per(acts["per"])
        unit = None if acts.get("unit") is None else str(acts["unit"])
        reaches = self.targets.reach("of", of, at, on.value).targets
        if not reaches and on is not On.SHOWN:
            raise ValueError(f"{of!r} reaches nothing")
        scope = self._word("scope", acts, at)
        if on is On.TOP and "scope" in acts:
            top = top_of(self.targets.row("scope", str(acts["scope"]), at))
            reaches = tuple(replace(t, top=top) if isinstance(t, SkillTarget) else t for t in reaches)
        if on in (On.NEED, On.LESSER_NEED) and unit in self.targets.known.ids["store"]:
            reaches = tuple(replace(t, item=StoreId(str(unit))) if isinstance(t, CardTarget) else t for t in reaches)
        each = self._word("for", acts, at)
        if per is Per.HAND_HOUR and not (on is On.STORE and op is Do.ADD and len(each.targets) == 1 and isinstance(each.targets[0], CardTarget)):
            raise ValueError("what comes by the `hand_hour` goes into a store, and `for` names its one card")
        skips = self.targets.skips(at)
        held_in, meant = _in(on, acts.get("in"))
        if on is On.TIME and of == "road_way" and meant is not Meant.WORK:
            raise ValueError('a time of `road_way` wants `"in": "work"`: without it no job in the town reads it')
        if "every" in acts and per is not Per.DAY:
            raise ValueError("`every` is only for what comes by the day")
        person = None if acts.get("person") is None else self.targets.target("person", str(acts["person"]))
        if person and not (each.targets and all(isinstance(t, CardTarget) for t in each.targets) and per is Per.EACH):
            raise ValueError("`person` is only for what comes with a trip")
        return Effect(EffectId(at), on, of, op, self._amount(at, record), per, acts.get("scope"), reaches, scope.targets,
                      self._when(record, (scope, each)), each=each.targets if "for" in acts or per is not Per.EACH else reaches, days=_whole(record.get("days")),
                      upto=_upto(record.get("upto")), sized_hh=_maybe(record.get("sized_hh")), same_pace=bool(record.get("same_pace", False)),
                      cart_days=_maybe(record.get("cart_days")), unit=unit,
                      skips=tuple(EffectId(i) for i in skips if "/" in i), as_they_leave=bool(record.get("as_they_leave", False)),
                      held_in=held_in, meant=meant, every=int(exact(acts.get("every", 1))),
                      leaves=None if "leaves" not in acts else exact(acts["leaves"]),
                      person=person.person if isinstance(person, PersonTarget) else None)

    def _word(self, field: str, acts: Record, at: str) -> Reach:
        word = acts.get(field)
        if word is None:
            return Reach()
        if self.targets.row(field, str(word), at)["kind"] == "top":
            return Reach()
        return self.targets.reach(field, str(word), at)

    def _when(self, record: Record, words: tuple[Reach, ...]) -> Condition:
        parts = [] if record.get("when", "always") == "always" else [self.parse(str(record["when"]))]
        for word in words:
            held = tuple(self.parse(c) for c in word.when)
            if held:
                parts.append(held[0] if len(held) == 1 else Join(False, held))
        return ALWAYS if not parts else parts[0] if len(parts) == 1 else Join(True, tuple(parts))

    def _amount(self, at: str, record: Record) -> Fraction | Measured:
        """`game` and `all` are worked out by the economy, under the effect's own id."""
        amount = record["amount"]
        return Measured(at) if amount in ("game", "all") else exact(amount)


def _says(own: Condition, added: Condition) -> bool:
    """Whether `own` holds only where `added` does, as far as their shapes tell."""
    if added in (ALWAYS, own):
        return True
    if isinstance(added, Join) and added.every:
        return all(_says(own, part) for part in added.parts)
    if isinstance(own, Join):
        return (any if own.every else all)(_says(part, added) for part in own.parts)
    return isinstance(added, Join) and own in added.parts


def reaches_store(effect: Effect, store: str) -> bool:
    return any(isinstance(t, StoreTarget) and t.store == store for t in effect.reaches) or effect.unit == store


def cards(effect: Effect) -> tuple[CardId, ...]:
    """Every card an effect names, in any of its three places."""
    return tuple(t.card for t in (*effect.reaches, *effect.within, *effect.each) if isinstance(t, CardTarget))


def _draws(word: object) -> bool:
    if word not in (None, "new"):
        raise ValueError(f"`draws` is `new`, not {word!r}")
    return word == "new"


def _shown_as(named: Record | None) -> ShownAs | None:
    """That the name is there, and on the rates that have a row, is the sheets' own check (tools/reset_sheets/sheet_sources.py)."""
    if named is None:
        return None
    match dict(named):
        case {"card": str(card), **more} if not more:
            return CardTarget(CardId(card))
        case {"person": str(person), **more} if not more:
            return PersonTarget(PersonId(person))
        case {"word": str(word), **more} if not more:
            return Cause(word)
        case _:
            raise ValueError(f"can't be shown as {named}")


def _in(on: On, word: object) -> tuple[Holder | None, Meant | None]:
    if word is None:
        return None, None
    if on is On.CAP:
        return Holder(word), None
    if (meant := Meant(word)) not in MEANT.get(on, ()):
        raise ValueError(f"`in` {word} isn't for what is `on` {on.value}")
    return None, meant


def _maybe(value: object) -> Fraction | None:
    return None if value is None else exact(value)


def _whole(value: object) -> int | None:
    return None if value is None else int(exact(value))


def _upto(value: object) -> Bound | Fraction | None:
    return Bound(value) if value in ("room", "stock") else _maybe(value)
