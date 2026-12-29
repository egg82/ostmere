"""The contract as one OpenAPI document of its own, beside the old game's: both have a View, a Card and a Mix, and one document
would rename the old ones.

`python -m ashfall_app.api.game.spec` (in app/) prints it."""
import json

from fastapi import FastAPI
from pydantic import TypeAdapter
from pydantic.json_schema import GenerateJsonSchema

from ..routes import town_routes
from .answers import BookReply, DayShown, Glance, PartyReply, PreviewReply, Problem, Reply, TimesReply
from .picture import Credits
from .requests import ActRequest, BeginRequest, DayRequest, LookRequest, OpenRequest, PartyRequest, PreviewRequest, TimesRequest

ROOTS: tuple[tuple[str, object], ...] = (
    ("Reply", Reply), ("PartyReply", PartyReply), ("PreviewReply", PreviewReply), ("TimesReply", TimesReply), ("BookReply", BookReply), ("DayShown", DayShown), ("Glance", Glance),
    ("Credits", Credits),
    ("ActRequest", ActRequest), ("PartyRequest", PartyRequest), ("PreviewRequest", PreviewRequest), ("TimesRequest", TimesRequest), ("LookRequest", LookRequest),
    ("BeginRequest", BeginRequest), ("OpenRequest", OpenRequest), ("DayRequest", DayRequest), ("Problem", Problem),
)


def _paths() -> dict[str, object]:
    app = FastAPI(separate_input_output_schemas=False)
    app.include_router(town_routes("/api"))
    return app.openapi()["paths"]


def document() -> dict[str, object]:
    _, schema = TypeAdapter.json_schemas(
        [(name, "validation", TypeAdapter[object](root)) for name, root in ROOTS],
        ref_template="#/components/schemas/{model}", schema_generator=GenerateJsonSchema,
    )
    return {
        "openapi": "3.1.0", "info": {"title": "Ostmere", "version": "0"}, "paths": _paths(),
        "components": {"schemas": dict(sorted(schema["$defs"].items()))},
    }


if __name__ == "__main__":
    print(json.dumps(document(), indent=2, ensure_ascii=False))
