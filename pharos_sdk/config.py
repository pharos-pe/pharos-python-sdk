"""Client configuration for Pharos Connect."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, Tuple, Union

from pharos_sdk.exceptions import ConfigurationError


class AuthScheme(str, Enum):
    """Supported authentication header schemes."""

    BEARER = "bearer"
    API_KEY = "api_key"


class Segment(str, Enum):
    """Market segments of the platform, by the value the API reports in ``segment``."""

    LIGHT_EV = "light_ev"
    """Light electric vehicles. The segment used when none is asked for."""
    LIGHT_ICE = "light_ice"
    """Combustion motorcycles and other category L vehicles: two, three and four wheels."""
    CAR_ICE = "car_ice"
    """Combustion cars and pickups, hybrids included."""

    @property
    def path(self) -> str:
        """The segment as it appears in the address."""
        return self.value.replace("_", "-")


AuthSchemeInput = Union[AuthScheme, str]
SegmentInput = Union[Segment, str]
BASE_URL = "https://app.pharos.pe/api/v1"


@dataclass(frozen=True)
class ClientConfig:
    """Configuration shared by sync and async clients."""

    api_key: str
    base_url: str = BASE_URL
    timeout: float = 10.0
    headers: Dict[str, str] = field(default_factory=dict)
    auth_scheme: AuthScheme = AuthScheme.BEARER
    segment: Segment = Segment.LIGHT_EV

    def auth_headers(self) -> Dict[str, str]:
        """Return authentication headers for the configured scheme."""
        if self.auth_scheme == AuthScheme.BEARER:
            return {"Authorization": f"Bearer {self.api_key}"}
        elif self.auth_scheme == AuthScheme.API_KEY:
            return {"X-Pharos-Key": self.api_key}
        else:
            raise ValueError(f"Unsupported auth scheme: {self.auth_scheme}")


def normalize_auth_scheme(auth_scheme: AuthSchemeInput) -> AuthScheme:
    """Normalize a public auth scheme value into AuthScheme."""
    if isinstance(auth_scheme, AuthScheme):
        return auth_scheme
    try:
        return AuthScheme(auth_scheme)
    except ValueError as e:
        raise ValueError(f"Unsupported auth scheme: {auth_scheme}") from e


def normalize_segment(segment: SegmentInput) -> Segment:
    """Normalize ``light_ice``, ``light-ice`` or the enum member into a Segment."""
    try:
        return Segment(str(getattr(segment, "value", segment)).replace("-", "_"))
    except ValueError as e:
        options = ", ".join(repr(member.value) for member in Segment)
        raise ConfigurationError(f"segment must be one of {options}.") from e


def split_segment(base_url: str) -> Tuple[str, Optional[Segment]]:
    """Separate a base URL from the segment it may already end with."""
    root = base_url.rstrip("/")
    for segment in Segment:
        if root.endswith(f"/{segment.path}"):
            return root[: -len(segment.path) - 1], segment
    return root, None


def make_config(
    *,
    api_key: str,
    base_url: str,
    timeout: float,
    headers: Optional[Dict[str, str]],
    auth_scheme: AuthSchemeInput,
    segment: Optional[SegmentInput] = None,
) -> ClientConfig:
    """Validate client options and return a ClientConfig."""
    if not api_key:
        raise ConfigurationError("api_key is required.")
    try:
        normalized_auth_scheme = normalize_auth_scheme(auth_scheme)
    except ValueError as e:
        raise ConfigurationError("auth_scheme must be 'bearer' or 'api_key'.") from e
    else:
        root, segment_of_url = split_segment(base_url)
        if segment is None:
            segment = segment_of_url or Segment.LIGHT_EV
        return ClientConfig(
            api_key=api_key,
            base_url=root,
            segment=normalize_segment(segment),
            timeout=timeout,
            headers=headers or {},
            auth_scheme=normalized_auth_scheme,
        )
