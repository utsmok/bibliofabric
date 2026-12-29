"""Pydantic model of the answer of the full-text lookup."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeStr

from ..wayback import capture_time, parse_capture, raw_capture_url


class FulltextCapture(BaseModel):
    """An archived copy of a release file that the Wayback Machine holds.

    ``capture_url`` is the ``Location`` of the lookup. ``timestamp`` and
    ``original_url`` are read from it when it is a Wayback capture URL;
    any other target leaves them ``None``.
    """

    capture_url: str
    timestamp: SafeStr | None = None
    original_url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")

    @classmethod
    def from_location(cls, location: str) -> "FulltextCapture":
        """Build the capture from a ``Location`` header value."""
        parsed = parse_capture(location)
        if parsed is None:
            return cls(capture_url=location)
        timestamp, original_url = parsed
        return cls(capture_url=location, timestamp=timestamp, original_url=original_url)

    @property
    def captured_at(self) -> datetime | None:
        """The capture time in UTC, or ``None`` for a target that is not a capture."""
        return capture_time(self.timestamp) if self.timestamp else None

    @property
    def raw_url(self) -> str:
        """The raw form of ``capture_url``, which serves the archived bytes."""
        return raw_capture_url(self.capture_url)
