"""Whose sounds and music are heard, for the settings' Credits (SC79). Names and licences alone go out, so nothing says what a
sound is or where it plays. A piece says who in `by`, a name and a licence each; `credit` is one text and isn't taken apart."""
from collections.abc import Mapping
from typing import TypeGuard

from ....design.catalogue import Catalogue
from ....design.sides import listed


def _is_who(value: object) -> TypeGuard[Mapping[str, str]]:
    return isinstance(value, Mapping)


def credits(catalogue: Catalogue) -> tuple[tuple[str, str], ...]:
    """Each name under CC BY once, A to Z, with its licence. A piece of music is a sound too."""
    said = (who for s in catalogue.screens if s.kind == "pieces" and s.fields.get("kind") == "sound"
            for who in listed(s.fields.get("by")) if _is_who(who))
    found = {(who["name"], who["licence"]) for who in said if who["licence"].startswith("CC BY")}
    return tuple(sorted(found, key=lambda pair: (pair[0].casefold(), pair[1])))
