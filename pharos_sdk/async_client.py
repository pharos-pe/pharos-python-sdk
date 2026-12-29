"""Asynchronous Pharos Connect client."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Dict, Iterator, Optional

import httpx

from pharos_sdk.base import BaseClient
from pharos_sdk.config import (
    BASE_URL,
    AuthScheme,
    AuthSchemeInput,
    Segment,
    SegmentInput,
    make_config,
    normalize_segment,
)
from pharos_sdk.resources import (
    AsyncDeclarationsResource,
    AsyncImportersResource,
    AsyncSegmentsResource,
    AsyncVehiclesResource,
)
from pharos_sdk.transport import AsyncTransport


class AsyncPharosClient(BaseClient):
    """Asynchronous client for the Pharos Connect API."""

    def __init__(
        self,
        api_key: str,
        *,
        segment: Optional[SegmentInput] = None,
        base_url: str = BASE_URL,
        timeout: float = 10.0,
        headers: Optional[Dict[str, str]] = None,
        auth_scheme: AuthSchemeInput = AuthScheme.BEARER,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        """Create an asynchronous Pharos Connect client."""
        config = make_config(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            headers=headers,
            auth_scheme=auth_scheme,
            segment=segment,
        )
        self.transport = AsyncTransport(config, http_client=http_client)
        self.segments = AsyncSegmentsResource(self.transport)
        self.importers = AsyncImportersResource(self.transport)
        self.vehicles = AsyncVehiclesResource(self.transport)
        self.declarations = AsyncDeclarationsResource(self.transport)

    @property
    def segment(self) -> Segment:
        """The segment requests are sent to right now."""
        return self.transport.segment

    @contextmanager
    def use_segment(self, segment: SegmentInput) -> Iterator[AsyncPharosClient]:
        """Send the requests made inside a ``with`` block to another segment."""
        with self.transport.use_segment(normalize_segment(segment)):
            yield self

    async def close(self) -> None:
        """Close the underlying HTTP client if this SDK instance owns it."""
        await self.transport.close()

    def is_closed(self) -> bool:
        """Return whether the underlying HTTP client is closed."""
        return bool(self.transport.client.is_closed)

    async def __aenter__(self) -> AsyncPharosClient:
        return self

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        await self.close()
