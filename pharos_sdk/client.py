"""Synchronous Pharos Connect client."""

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
    DeclarationsResource,
    ImportersResource,
    SegmentsResource,
    VehiclesResource,
)
from pharos_sdk.transport import SyncTransport


class PharosClient(BaseClient):
    """Synchronous client for the Pharos Connect API."""

    def __init__(
        self,
        api_key: str,
        *,
        segment: Optional[SegmentInput] = None,
        base_url: str = BASE_URL,
        timeout: float = 10.0,
        headers: Optional[Dict[str, str]] = None,
        auth_scheme: AuthSchemeInput = AuthScheme.BEARER,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        """Create a synchronous Pharos Connect client."""
        config = make_config(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            headers=headers,
            auth_scheme=auth_scheme,
            segment=segment,
        )
        self.transport = SyncTransport(config, http_client=http_client)
        self.segments = SegmentsResource(self.transport)
        self.importers = ImportersResource(self.transport)
        self.vehicles = VehiclesResource(self.transport)
        self.declarations = DeclarationsResource(self.transport)

    @property
    def segment(self) -> Segment:
        """The segment requests are sent to right now."""
        return self.transport.segment

    @contextmanager
    def use_segment(self, segment: SegmentInput) -> Iterator[PharosClient]:
        """Send the requests made inside a ``with`` block to another segment."""
        with self.transport.use_segment(normalize_segment(segment)):
            yield self

    def close(self) -> None:
        """Close the underlying HTTP client if this SDK instance owns it."""
        self.transport.close()

    def is_closed(self) -> bool:
        """Return whether the underlying HTTP client is closed."""
        return bool(self.transport.client.is_closed)

    def __enter__(self) -> PharosClient:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()
