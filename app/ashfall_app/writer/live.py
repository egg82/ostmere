"""The live client: Claude answers a job through the Anthropic SDK. Any failure raises `LiveFailure`, so the Writer
plays the authored stand-in. The prompt is the brief: the moment, each fact as one tag of attributes, and this call's
lens with its ending. One logfmt line per call: kind, model, token counts, duration and outcome, never the key, the
prompt or the text."""

import json
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, NoReturn
from xml.sax.saxutils import quoteattr

import anthropic

from .. import logs
from .interface import Brief, Client
from .kinds import SHIPPED, Ending, load_kinds
from .service import Registry, Writer

log = logging.getLogger("ashfall.writer.live")
KEY_VAR = "ANTHROPIC_API_KEY"
_HERE = Path(__file__).parent


class LiveFailure(Exception):
    """The call gave no usable line; `reason` is the logged outcome."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class LiveConfig:
    models: Mapping[str, str]
    """Model id by job kind name; `default` answers a kind with no entry."""
    effort: Literal["low", "medium", "high", "xhigh", "max"]
    max_tokens: int
    timeout_s: float
    system: str
    endings: Mapping[Ending, str]
    """The instruction each lens ending adds to its call."""
    length: str
    """The length instruction; `{words}` is the kind's max_words."""

    def model(self, kind_name: str) -> str:
        return self.models.get(kind_name) or self.models["default"]


def load_config() -> LiveConfig:
    raw: dict[str, Any] = json.loads((_HERE / "live.json").read_text(encoding="utf-8"))
    system = (_HERE / "voice.txt").read_text(encoding="utf-8").strip()
    return LiveConfig(raw["models"], raw["effort"], raw["max_tokens"], raw["timeout_s"], system, raw["endings"],
                      raw["length"])


def render(brief: Brief, config: LiveConfig) -> str:
    """The user turn: the moment, the facts as attributes (no fact reaches the model as a finished phrase), and the
    ask with its ending and length. The kind's id and the stand-in never appear."""
    facts = "".join(f"<{name}{''.join(f' {a}={quoteattr(v)}' for a, v in attrs.items())}/>\n"
                    for name, attrs in brief.facts)
    ask = " ".join((brief.lens.ask, config.endings[brief.lens.ending],
                    config.length.format(words=brief.kind.max_words)))
    return f"<moment>{brief.kind.moment}</moment>\n<facts>\n{facts}</facts>\n<ask>{ask}</ask>"


class LiveClient:
    def __init__(self, sdk: anthropic.Anthropic, config: LiveConfig) -> None:
        self.sdk = sdk
        self.config = config

    def write(self, brief: Brief, stand_in: str) -> str:
        kind = brief.kind
        model = self.config.model(kind.name)
        t0 = time.perf_counter()
        fields: dict[str, object] = {"kind": kind.name, "model": model}
        try:
            msg = self._call(brief, model)
        except anthropic.APITimeoutError as e:
            self._fail("timeout", fields, t0, e)
        except anthropic.APIStatusError as e:
            self._fail("api_error", {**fields, "status": e.status_code}, t0, e)
        except anthropic.APIError as e:
            self._fail("api_error", fields, t0, e)
        usage = msg.usage
        fields |= {"in": usage.input_tokens, "out": usage.output_tokens,
                   "cache_read": usage.cache_read_input_tokens or 0}
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
        reason = {"refusal": "refused", "max_tokens": "truncated"}.get(str(msg.stop_reason)) or ("" if text else "empty")
        if reason:
            raise self._failure(reason, fields, t0)
        logs.info(log, "writer.live", outcome="ok", ms=_ms(t0), **fields)
        return text

    def _call(self, brief: Brief, model: str) -> anthropic.types.Message:
        c = self.config
        return self.sdk.with_options(timeout=c.timeout_s, max_retries=0).messages.create(
            model=model, max_tokens=c.max_tokens, output_config={"effort": c.effort},
            system=[{"type": "text", "text": c.system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": render(brief, c)}])

    def _fail(self, reason: str, fields: dict[str, object], t0: float, cause: Exception) -> NoReturn:
        raise self._failure(reason, fields, t0) from cause

    def _failure(self, reason: str, fields: dict[str, object], t0: float) -> LiveFailure:
        logs.warning(log, "writer.live", outcome=reason, ms=_ms(t0), **fields)
        return LiveFailure(reason)


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def build_writer(env: Mapping[str, str], sdk: anthropic.Anthropic | None = None) -> Writer:
    """The service locator's writer, knowing the game's kinds: live only when the key is in `env`, otherwise the Null
    Object's."""
    registry = Registry(load_kinds(SHIPPED))
    key = env.get(KEY_VAR, "").strip()
    if not key:
        return Writer(registry)
    client: Client = LiveClient(sdk or anthropic.Anthropic(api_key=key), load_config())
    return Writer(registry, client)
