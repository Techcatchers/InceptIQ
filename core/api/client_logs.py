"""Errors in the browser, logged as ``ui.client_error`` (PRD 16 §6). The web app is a
static site, so this is the only way a page that broke reaches the logs.

What the browser sends isn't trusted: only a few fields, each of a fixed shape, and
never the error's message, which can quote a person's data (PRD 16 §5)."""

import re
from typing import Annotated

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

from core.api.auth.deps import CurrentAuth
from core.api.problems import INVALID, documented
from core.api.request_log import UNMATCHED
from core.cache import TTLCache
from core.logging import get_logger

PER_MINUTE = 30
"""Reports one person can send before a minute's pause, on each API process: a page
that breaks in a loop, or a script, can't fill the logs."""
PEOPLE = 1_000
ROUTE = re.compile(r"/(?:[a-z-]{1,40}/){0,4}")
"""The site's pages are lowercase words. Anything else is an address someone typed."""

FRAME = r"^/_next/[A-Za-z0-9_./~%-]{1,200}:\d{1,7}:\d{1,7}$"

log = get_logger("core.api.client_logs")


class ClientErrorIn(BaseModel):
    """One error, as ``web/lib/log.ts`` sends it."""

    model_config = ConfigDict(extra="forbid")

    kind: Annotated[str, Field(pattern=r"^[$A-Za-z0-9_]{1,64}$")]
    """The error's class, such as ``TypeError``."""
    where: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_./-]{0,63}$")]
    """The part of the app that caught it: our own label."""
    route: Annotated[str, Field(max_length=200)]
    """The page's path, without its query."""
    frames: Annotated[list[Annotated[str, Field(pattern=FRAME)]], Field(max_length=10)]
    """Where it happened in our own scripts, as ``file:line:column``."""


def make_client_logs_router() -> APIRouter:
    """The route, with its own count of who sent how many."""
    router = APIRouter(prefix="/api", tags=["client-logs"], responses=INVALID)
    sent: TTLCache[str, int] = TTLCache(maxsize=PEOPLE, ttl=60)

    @router.post(
        "/client-logs",
        operation_id="log_client_error",
        status_code=204,
        response_class=Response,
        responses=documented(429),
    )
    async def log_client_error(body: ClientErrorIn, auth: CurrentAuth) -> Response:
        """Log an error from the caller's browser. Any signed-in role may; 429 past
        the limit."""
        who = auth.user or ""
        count = sent.get(who, 0)
        if count >= PER_MINUTE:
            raise HTTPException(status_code=429, detail="Too many error reports")
        sent[who] = count + 1
        log.error(
            "ui.client_error",
            outcome="error",
            error={"kind": body.kind, "frames": body.frames},
            attrs={
                "where": body.where,
                "route": body.route if ROUTE.fullmatch(body.route) else UNMATCHED,
            },
        )
        return Response(status_code=204)

    return router
