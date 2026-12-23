"""No worked-out state reads itself by any road (EN8), and no two scenes wait for each other (EN23). One pass over the
design: a state with a rule reads what its rules' `when`s read, and `waits:` a beat reads what that beat's `when` reads."""
from collections.abc import Mapping

from .conditions import Cases, Condition, Fact, Name, Value
from .evaluate import reads


def circles(rules: Mapping[str, Cases[Value]], whens: Mapping[str, Condition]) -> list[tuple[Name, ...]]:
    """Each circle found, as the names along it, the first repeated at the end. `rules` by state id, `whens` by beat id."""
    graph: dict[Name, frozenset[Name]] = {
        (Fact.STATE, state): frozenset[Name]().union(*(reads(case.when) for case in rule)) for state, rule in rules.items()}
    graph |= {(Fact.WAITS, beat): reads(when) for beat, when in whens.items()}
    done, path, found = set[Name](), list[Name](), list[tuple[Name, ...]]()

    def visit(name: Name) -> None:
        if name in path:
            found.append((*path[path.index(name):], name))
        elif name not in done:
            path.append(name)
            for after in sorted(graph.get(name, ()), key=lambda n: (n[0].value, n[1])):
                visit(after)
            path.pop()
            done.add(name)

    for name in graph:
        visit(name)
    return found
