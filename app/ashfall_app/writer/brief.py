"""What one call is asked: the lens and the pool items, each the job's draw from a seeded shuffle bag
(engine/cards/rotation.bagged, the bag chips' off lines use) keyed by the save, the kind and the bag. A lens sits in its
bag once per unit of weight, so a round gives each lens exactly its share; a pool's bag gives every item once before
any repeats, and never the same item twice in a row."""

from ..engine.cards.rotation import bagged
from .interface import Brief, Job
from .kinds import JobKind, is_word


class BadFacts(ValueError):
    """A job's facts are not its kind's: a programming error in the caller, never a runtime condition."""


def assemble(kind: JobKind, job: Job) -> Brief:
    if set(job.facts) != set(kind.facts):
        raise BadFacts(f"{kind.name}: facts {sorted(job.facts)}, the kind takes {sorted(kind.facts)}")
    if bad := [a for attrs in job.facts.values() for a in attrs if not is_word(a)]:
        raise BadFacts(f"{kind.name}: attribute names must be single lowercase words: {bad}")
    key = f"{job.save_id}|{kind.name}"
    slots = [lens.id for lens in kind.lenses for _ in range(lens.weight)]
    lens_id = bagged(f"{key}|lens", slots, job.draw)
    lens = next(lens for lens in kind.lenses if lens.id == lens_id)
    drawn = tuple((name, items[int(bagged(f"{key}|pool|{name}", [str(i) for i in range(len(items))], job.draw))])
                  for name, items in kind.pools.items())
    return Brief(kind, lens, tuple((name, job.facts[name]) for name in kind.facts) + drawn)
