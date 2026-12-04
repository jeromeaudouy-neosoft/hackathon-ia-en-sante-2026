import asyncio
import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./.test-veille.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

import main
from main import app
from service.evenements import FILE_MAX, Diffuseur, diffuseur, flux, ligne_sse


def test_broadcaster_delivers_to_two_subscribers_and_drops_a_closed_one():
    async def scenario() -> None:
        d = Diffuseur()
        first, second = d.abonner(), d.abonner()

        d.diffuser({"type": "service.modifie"})
        assert first.get_nowait() == {"type": "service.modifie"}
        assert second.get_nowait() == {"type": "service.modifie"}

        d.desabonner(second)
        d.diffuser({"type": "alerte.creee", "bedId": "bed-201-a", "alertId": 1})
        assert first.get_nowait() == {"type": "alerte.creee", "bedId": "bed-201-a", "alertId": 1}
        assert second.empty()
        assert d.abonnes == {first}

    asyncio.run(scenario())


def test_broadcaster_drops_a_subscriber_that_no_longer_reads():
    async def scenario() -> None:
        d = Diffuseur()
        stuck, reader = d.abonner(), d.abonner()
        for _ in range(FILE_MAX + 1):
            d.diffuser({"type": "service.modifie"})
            reader.get_nowait()
        assert stuck not in d.abonnes
        assert reader in d.abonnes

    asyncio.run(scenario())


def test_publier_from_a_thread_reaches_the_subscribers():
    async def scenario() -> None:
        d = Diffuseur()
        d.publier({"type": "plan.modifie"})  # no loop yet: ignored, no error

        d.demarrer(asyncio.get_running_loop())
        file = d.abonner()
        await asyncio.to_thread(d.publier, {"type": "plan.modifie"})
        assert await asyncio.wait_for(file.get(), 1) == {"type": "plan.modifie"}

        d.arreter()
        assert await asyncio.wait_for(file.get(), 1) is None  # open streams are told to end
        assert d.boucle is None and not d.abonnes

    asyncio.run(scenario())


def test_stream_sends_events_keeps_alive_and_ends_at_shutdown():
    async def scenario() -> None:
        file = diffuseur.abonner()
        stream = flux(file, veille=0.01)

        assert (await anext(stream)).startswith(":")
        diffuseur.diffuser({"type": "alerte.resolue", "alertId": 3})
        assert await anext(stream) == 'data: {"type": "alerte.resolue", "alertId": 3}\n\n'
        assert await anext(stream) == ": veille\n\n"

        file.put_nowait(None)
        with pytest.raises(StopAsyncIteration):
            await anext(stream)
        assert file not in diffuseur.abonnes

    asyncio.run(scenario())


def test_event_line_keeps_accents():
    assert ligne_sse({"type": "service.modifie", "nom": "Étage 2"}) == (
        'data: {"type": "service.modifie", "nom": "Étage 2"}\n\n'
    )


def test_stream_route_is_registered():
    assert "get" in app.openapi()["paths"]["/api/evenements"]


def test_demo_reset_publishes_service_modifie(monkeypatch: pytest.MonkeyPatch):
    published: list[dict] = []
    monkeypatch.setattr(main, "publier", published.append)
    with TestClient(app) as client:
        assert client.post("/api/demo/reset").status_code == 200
    assert published == [{"type": "service.modifie"}]


def test_lifespan_starts_and_stops_the_broadcaster():
    with TestClient(app):
        assert diffuseur.boucle is not None
    assert diffuseur.boucle is None
