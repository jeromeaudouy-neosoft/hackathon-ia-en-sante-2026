"""Real-time events of the ward (D3).

Every mutating route of every track calls publier(), for example
publier({"type": "service.modifie"}) or publier({"type": "alerte.creee", "bedId": ..., "alertId": ...});
its signature is part of the shared contract (AGENTS.md). GET /api/evenements streams the
events to the browsers (text/event-stream), which re-read GET /api/service on each one.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

router = APIRouter()

# Seconds between two comment lines on an idle stream: keeps proxies from closing it.
INTERVALLE_VEILLE = 15.0
# Events a browser may leave unread before it is considered gone.
FILE_MAX = 100

Evenement = dict[str, Any]


class Diffuseur:
    """Fan-out of the events to the connected browsers: one queue per subscriber."""

    def __init__(self) -> None:
        self.abonnes: set[asyncio.Queue[Evenement | None]] = set()
        self.boucle: asyncio.AbstractEventLoop | None = None

    def demarrer(self, boucle: asyncio.AbstractEventLoop) -> None:
        """Called in the app lifespan: publier() hands its events to this loop."""
        self.boucle = boucle

    def arreter(self) -> None:
        """Called at shutdown, in the loop: ends every open stream."""
        for file in list(self.abonnes):
            self._deposer(file, None)
        self.abonnes.clear()
        self.boucle = None

    def abonner(self) -> asyncio.Queue[Evenement | None]:
        file: asyncio.Queue[Evenement | None] = asyncio.Queue(maxsize=FILE_MAX)
        self.abonnes.add(file)
        return file

    def desabonner(self, file: asyncio.Queue[Evenement | None]) -> None:
        self.abonnes.discard(file)

    def diffuser(self, event: Evenement) -> None:
        """Hand `event` to every subscriber. Runs in the loop."""
        for file in list(self.abonnes):
            self._deposer(file, event)

    def _deposer(self, file: asyncio.Queue[Evenement | None], event: Evenement | None) -> None:
        try:
            file.put_nowait(event)
        except asyncio.QueueFull:
            # A browser that no longer reads its stream: dropped, it reloads when it reconnects.
            self.abonnes.discard(file)

    def publier(self, event: Evenement) -> None:
        boucle = self.boucle
        if boucle is None or boucle.is_closed():
            return  # no server loop (scripts, tests without the app): nobody to tell
        boucle.call_soon_threadsafe(self.diffuser, event)


diffuseur = Diffuseur()


def publier(event: dict[str, Any]) -> None:
    """Send `event` to every connected browser. Callable from synchronous route handlers."""
    diffuseur.publier(event)


def ligne_sse(event: Evenement) -> str:
    """One event as a server-sent event: a single unnamed `data:` line holding its JSON."""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


async def flux(file: asyncio.Queue[Evenement | None], veille: float = INTERVALLE_VEILLE) -> AsyncIterator[str]:
    """The stream of one browser: its events as they come, a comment line when idle."""
    try:
        yield ": connecte\n\n"
        while True:
            try:
                event = await asyncio.wait_for(file.get(), veille)
            except TimeoutError:
                yield ": veille\n\n"
                continue
            if event is None:  # server shutdown
                return
            yield ligne_sse(event)
    finally:
        diffuseur.desabonner(file)


@router.get("/api/evenements")
async def evenements() -> StreamingResponse:
    return StreamingResponse(
        flux(diffuseur.abonner()),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
