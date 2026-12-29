"""Base transport contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Dict, Iterator, Tuple

from pharos_sdk.config import ClientConfig, Segment
from pharos_sdk.version import __version__

USER_AGENT = f"pharos-sdk/{__version__}"


def build_url(base_url: str, path: str) -> str:
    """Join a base URL and a resource path into an absolute URL.

    Requests are addressed absolutely rather than through httpx's `base_url`,
    so an HTTP client supplied by the caller works without having to repeat our
    base URL on it.
    """
    root = base_url.rstrip("/")
    resource = path.lstrip("/")
    return f"{root}/{resource}"


# Segments picked with ``use_segment``, innermost last, each with the transport it was picked on.
# A context variable, so a thread or an asyncio task never changes the segment of another one.
_picked: ContextVar[Tuple[Tuple[object, Segment], ...]] = ContextVar("pharos_segments", default=())


class BaseTransport(ABC):
    """Common contract implemented by sync and async transports."""

    config: ClientConfig

    @property
    def segment(self) -> Segment:
        """The segment requests are sent to right now."""
        for transport, segment in reversed(_picked.get()):
            if transport is self:
                return segment
        return self.config.segment

    @contextmanager
    def use_segment(self, segment: Segment) -> Iterator[None]:
        """Send the requests made inside the block to another segment."""
        token = _picked.set(_picked.get() + ((self, segment),))
        try:
            yield
        finally:
            _picked.reset(token)

    def url(self, path: str) -> str:
        """Absolute URL of a resource in the current segment."""
        return build_url(base_url=f"{self.config.base_url}/{self.segment.path}", path=path)

    @abstractmethod
    def headers(self) -> Dict[str, str]:
        """Return request headers including authentication."""
