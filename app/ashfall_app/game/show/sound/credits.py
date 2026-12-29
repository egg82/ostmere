"""Whose sounds and music are heard, for the settings' Credits (SC79). Names and licences alone go out, so nothing says what a
sound is or where it plays. A piece says who in `by`, a name each and a licence where there is one; `credit` is one text and isn't taken apart."""
from collections.abc import Mapping
from typing import TypeGuard

from ....design.catalogue import Catalogue
from ....design.sides import listed


def _is_who(value: object) -> TypeGuard[Mapping[str, str]]:
    return isinstance(value, Mapping)


def credits(catalogue: Catalogue) -> tuple[tuple[str, str | None], ...]:
    """Each name once, A to Z, with its licence if it has one. A piece of music is a sound too."""
    said = (who for s in catalogue.screens if s.kind == "pieces" and s.fields.get("kind") == "sound"
            for who in listed(s.fields.get("by")) if _is_who(who))
    found = {(who["name"], who.get("licence")) for who in said}
    return tuple(sorted(found, key=lambda pair: (pair[0].casefold(), pair[1] or "")))
