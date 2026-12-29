"""Segment resources."""

from __future__ import annotations

from pharos_sdk.models import ListEnvelope, SegmentAccess
from pharos_sdk.parsers import parse_list_envelope, parse_segment_access_value
from pharos_sdk.transport import AsyncTransport, SyncTransport


class SegmentsResource:
    """Synchronous segment operations."""

    def __init__(self, transport: SyncTransport) -> None:
        self.transport = transport

    def list(self) -> ListEnvelope[SegmentAccess]:
        """List the segments this account has access to."""
        payload = self.transport.get(path="/segments")
        return parse_list_envelope(payload, item_parser=parse_segment_access_value)


class AsyncSegmentsResource:
    """Asynchronous segment operations."""

    def __init__(self, transport: AsyncTransport) -> None:
        self.transport = transport

    async def list(self) -> ListEnvelope[SegmentAccess]:
        """List the segments this account has access to."""
        payload = await self.transport.get(path="/segments")
        return parse_list_envelope(payload, item_parser=parse_segment_access_value)
