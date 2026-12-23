"""What a rate is about when that isn't the town's own store, or the days that everybody has."""
from enum import Enum


class Holder(Enum):
    """What a cap is the cap of when that isn't the town's store. What such a thing holds is its own."""

    WALK_BAG = "walk_bag"
    POOL = "pool"
    CACHE = "cache"
    LAMP_CAN = "lamp_can"
    HEARTH_STACK = "hearth_stack"
    ROAD_END = "road_end"
    CELLAR = "cellar"
    """Room on top of the store's own."""


class Laid(Enum):
    """The days a rate counts are a hurt's: off their feet, or off some work once they are up."""

    BED = "bed"
    WORK = "work"
