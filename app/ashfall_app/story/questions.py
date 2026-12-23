"""The seam for item E8 (EN27 to EN33): what a visit does to the questions on screen. Until then it does nothing."""
from .reading import Working


def passed_over(work: Working) -> None:
    """Questions the player has gone past again are left (EN28). After coming home, before any scene."""


def asked(work: Working) -> None:
    """Questions that have opened go on screen, once the visit's scenes and talk are done."""
