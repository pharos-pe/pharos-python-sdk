"""Parsers for segment schemas."""

from __future__ import annotations

from pharos_sdk.models import SegmentAccess
from pharos_sdk.parsers.primitives import as_object, field_string
from pharos_sdk.types import JSONValue


def parse_segment_access_value(value: JSONValue, path: str) -> SegmentAccess:
    """Parse a SegmentAccess value from a list envelope."""
    payload = as_object(value, path=path)
    return SegmentAccess(
        object=field_string(payload, key="object", path=path),
        segment=field_string(payload, key="segment", path=path),
        name=field_string(payload, key="name", path=path),
        base_url=field_string(payload, key="base_url", path=path),
    )
