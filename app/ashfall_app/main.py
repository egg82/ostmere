"""Uvicorn's entry point: `ashfall_app.main:create_app`, the composition root: it loads the content, connects the
database, wires the systems into the service locator (services.py) and mounts the API and the page."""

import logging
import os
import time
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from dataclasses import replace
from pathlib import Path

from fastapi import FastAPI
from starlette.middleware.gzip import GZipMiddleware
from pydantic import BaseModel

from . import client_errors, logs, page_config
from .head import HeadAsGet
from .accounts.body_limit import BodyLimit
from .accounts.cookies import CookieMiddleware
from .accounts.csrf import CsrfMiddleware
from .accounts.service import PgAccounts
from .api.routes import PUBLIC_URL, routes as game_routes
from .api.service import Game
from .catalogue_file import CATALOGUE, EDGE, load_catalogue
from .build_header import name_every_answer
from .clock import Clock, system
from .db import engine as db
from .feedback.routes import routes as feedback_routes
from .feedback.service import PgFeedback
from .old_host import OldHostRedirect
from .rules.schema import load_opening
from .saves.builds.check import check
from .saves.interface import MAX_SAVES, Ruleset
from .saves.builds.manifest import registered
from .saves.ruleset import build_release, ruleset
from .saves.service import PgSaves
from .saves.towns.check import check as check_towns
from .saves.towns.interface import NullTowns, Towns
from .saves.towns.service import PgTowns
from .services import Services
from .web import page
from .writer.live import build_writer

HERE = Path(__file__).parent
CHANGES = HERE / "build" / "changes.txt"   # written by CI before the image build (.github/workflows/ci.yml); absent locally


class Health(BaseModel):
    status: str
    version: str


class Change(BaseModel):
    date: str
    subject: str


def read_changes(path: Path) -> list[Change]:
    """The recent commits CI wrote, one `YYYY-MM-DD subject` per line; none when the file is missing."""
    if not path.is_file():
        return []
    changes: list[Change] = []
    for line in path.read_text().splitlines():
        date, _, subject = line.partition(" ")
        if subject:
            changes.append(Change(date=date, subject=subject))
    return changes


def wire(database: db.Database | None, rs: Ruleset, clock: Clock) -> Services:
    """The systems on the database, after every live save and town is checked to be readable (a rebase drops what the rules
    lack, so only a corrupt save fails it: a build that cannot read one does not start, and the build before it keeps
    serving) and this build's manifest is stored; their nulls without a database."""
    if database is None:
        return Services()
    if check(database.engine, rs).failed:
        database.close()
        raise RuntimeError("saves.check: a live save cannot be read")
    if check_towns(database.engine).bars:
        database.close()
        raise RuntimeError("towns.check: a town's save cannot be read")
    rs = registered(database.engine, rs)
    key = rate_key()
    accounts = PgAccounts(database.engine, clock, key, join_key(os.environ), max_saves=MAX_SAVES, arrivals=rs.arrivals)
    return Services(accounts=accounts, saves=PgSaves(database.engine, rs, clock),
                    towns=towns_on(database, clock), writer=build_writer(os.environ))


def towns_on(database: db.Database, clock: Clock, path: Path = CATALOGUE) -> Towns:
    """The new game, or its null in a checkout, which has no compiled catalogue. The image can't be built without one."""
    log = logging.getLogger("ashfall.app")
    if not path.is_file():
        logs.warning(log, "app.catalogue", state="missing")
        return NullTowns()
    began = time.perf_counter()
    catalogue = load_catalogue(path, EDGE)
    logs.info(log, "app.catalogue", state="ok", digest=catalogue.digest, ms=int((time.perf_counter() - began) * 1000))
    return PgTowns(database.engine, catalogue, clock)


def join_key(env: Mapping[str, str]) -> bytes | None:
    """ASHFALL_JOIN_KEY, 32 bytes as 64 hex characters; None (codes, words and joins refused) when it is missing or
    not that, logged by its state only."""
    raw = env.get("ASHFALL_JOIN_KEY", "").strip()
    try:
        key = bytes.fromhex(raw)
    except ValueError:
        key = b""
    state = "ok" if len(key) == 32 else ("missing" if not raw else "invalid")
    (logs.info if state == "ok" else logs.warning)(logging.getLogger("ashfall.app"), "app.join_key", state=state)
    return key if state == "ok" else None


def rate_key() -> bytes | None:
    return os.environ.get("ASHFALL_RATE_KEY", "").encode() or None


def create_app(clock: Clock = system) -> FastAPI:
    logs.setup()
    opening = load_opening()
    rs = ruleset(opening, os.environ.get("BUILD_VERSION", "dev"), build_release())
    game = Game(opening, rs)
    rs = replace(rs, mix_marks=game.mixes.marks)
    logs.info(logging.getLogger("ashfall.app"), "app.start", rules=rs.digest, version=rs.build, release=rs.release)
    database = db.from_env(os.environ)
    services = wire(database, rs, clock)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        yield
        if database is not None:
            database.close()

    app = FastAPI(title="Ashfall", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.db = database   # None without DATABASE_URL: the systems are their nulls
    app.state.services = services
    app.add_middleware(GZipMiddleware, minimum_size=page.GZIP_MIN)
    app.add_middleware(HeadAsGet)
    app.add_middleware(logs.RequestClock)
    app.add_middleware(CookieMiddleware)
    app.add_middleware(BodyLimit)
    app.add_middleware(CsrfMiddleware)
    app.add_middleware(OldHostRedirect)   # outermost: the old host never reaches a route
    version = rs.build
    name_every_answer(app, version, "app")
    app.include_router(game_routes(game, os.environ.get("ASHFALL_PUBLIC_URL", "") or PUBLIC_URL))
    app.include_router(page_config.routes())
    app.include_router(client_errors.routes())
    sink = None if database is None else PgFeedback(database.engine, clock, rs.build, rs.release, rate_key())
    app.include_router(feedback_routes(sink))
    changes = read_changes(CHANGES)
    page.serve_bundle(app, version)

    @app.get("/healthz", response_model=Health, tags=["ops"])
    def healthz() -> Health:
        return Health(status="ok", version=version)

    @app.get("/changes", response_model=list[Change], tags=["ops"])
    def recent_changes() -> list[Change]:
        return changes

    page.serve_shell(app, version)
    return app
