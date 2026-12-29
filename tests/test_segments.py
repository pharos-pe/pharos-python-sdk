from __future__ import annotations

import asyncio
import threading
from typing import List

import httpx
import pytest

from pharos_sdk import AsyncPharosClient, PharosClient, Segment
from pharos_sdk.exceptions import ConfigurationError
from tests.fixtures import importer_list_payload

SEGMENTS_PAYLOAD = {
    "object": "list",
    "count": 2,
    "retrieved_at": "2026-12-28T23:59:00+00:00",
    "data": [
        {
            "object": "segment",
            "segment": "light_ice",
            "name": "Vehículos a combustión menores",
            "base_url": "https://app.pharos.pe/api/v1/light-ice",
        },
        {
            "object": "segment",
            "segment": "a_newer_one",
            "name": "Otro",
            "base_url": "https://app.pharos.pe/api/v1/a-newer-one",
        },
    ],
}


def recording(paths: List[str]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        segments = request.url.path.endswith("/segments")
        return httpx.Response(200, json=SEGMENTS_PAYLOAD if segments else importer_list_payload())

    return httpx.MockTransport(handler)


def client_for(paths: List[str], **options: object) -> PharosClient:
    http_client = httpx.Client(transport=recording(paths))
    return PharosClient("phk_live_secret", http_client=http_client, **options)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "options, path",
    [
        ({}, "/api/v1/light-ev/importers"),
        ({"segment": Segment.LIGHT_ICE}, "/api/v1/light-ice/importers"),
        ({"segment": "car-ice"}, "/api/v1/car-ice/importers"),
        ({"base_url": "https://app.pharos.pe/api/v1/light-ice/"}, "/api/v1/light-ice/importers"),
        (
            {"base_url": "https://app.pharos.pe/api/v1/light-ice", "segment": "car_ice"},
            "/api/v1/car-ice/importers",
        ),
    ],
)
def test_the_segment_is_part_of_the_address(options: object, path: str) -> None:
    paths: List[str] = []

    client_for(paths, **options).importers.list()  # type: ignore[arg-type]

    assert paths == [path]


def test_a_block_can_read_another_segment_and_gives_the_previous_one_back() -> None:
    paths: List[str] = []
    client = client_for(paths)
    other = client_for(paths)

    with client.use_segment(Segment.LIGHT_ICE):
        with client.use_segment("car_ice"):
            assert client.segment is Segment.CAR_ICE
            assert other.segment is Segment.LIGHT_EV
        client.importers.list()
    with pytest.raises(RuntimeError), client.use_segment(Segment.CAR_ICE):
        raise RuntimeError
    client.importers.list()

    assert paths == ["/api/v1/light-ice/importers", "/api/v1/light-ev/importers"]


def test_a_thread_does_not_see_the_segment_picked_in_another() -> None:
    client = client_for([])
    seen: List[Segment] = []

    with client.use_segment(Segment.LIGHT_ICE):
        thread = threading.Thread(target=lambda: seen.append(client.segment))
        thread.start()
        thread.join()

    assert seen == [Segment.LIGHT_EV]


def test_concurrent_tasks_keep_their_own_segment() -> None:
    paths: List[str] = []

    async def read(client: AsyncPharosClient, segment: Segment) -> None:
        with client.use_segment(segment):
            assert client.segment is segment
            await asyncio.sleep(0)
            await client.importers.list()

    async def run() -> None:
        http_client = httpx.AsyncClient(transport=recording(paths))
        client = AsyncPharosClient("phk_live_secret", http_client=http_client)
        await asyncio.gather(read(client, Segment.LIGHT_ICE), read(client, Segment.CAR_ICE))
        await http_client.aclose()

    asyncio.run(run())

    assert sorted(paths) == ["/api/v1/car-ice/importers", "/api/v1/light-ice/importers"]


def test_the_segments_of_the_account_are_listed_even_unknown_ones() -> None:
    result = client_for([]).segments.list()

    assert result.data[0].segment == Segment.LIGHT_ICE
    assert [access.segment for access in result.data] == ["light_ice", "a_newer_one"]


def test_the_async_client_lists_the_segments_too() -> None:
    async def run() -> int:
        http_client = httpx.AsyncClient(transport=recording([]))
        client = AsyncPharosClient("phk_live_secret", http_client=http_client)
        result = await client.segments.list()
        await http_client.aclose()
        return result.count

    assert asyncio.run(run()) == 2


def test_an_unknown_segment_is_refused_before_any_request() -> None:
    with pytest.raises(ConfigurationError):
        client_for([], segment="boats")
    with pytest.raises(ConfigurationError), client_for([]).use_segment("boats"):
        pass
