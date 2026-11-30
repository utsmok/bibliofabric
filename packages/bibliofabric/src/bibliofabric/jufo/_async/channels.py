"""Client for the single-channel route of the JUFO API."""

import re
from typing import override

from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..dialect import KANAVA_PATH
from ..models import Channel
from .resources import JufoResource

_URL_TAIL_RE = re.compile(r"(?:https?://\S*/)?kanava/(\d+)/?$")
_DIGITS_RE = re.compile(r"^\d+$")


class ChannelsResource(JufoResource[Channel]):
    """Single-channel route: full records by JUFO id, plus cross-type search.

    The search methods stay on the base (``search``, ``iterate``,
    ``collect``, ``first``) and send no ``tyyppi``, so every channel type
    matches; :class:`ChannelFilters` carries the cross-type filters
    including the ``tyyppi`` restriction.
    """

    model = Channel

    @override
    def _normalize_id(self, value: str | int) -> str:
        """Return the bare digits of a JUFO id.

        ``64592``, ``"64592"``, ``64592`` as ``int``, and the record URL
        ``https://jufo-rest.csc.fi/v1.1/kanava/64592`` (the ``Link`` value
        of a hit) all become ``64592``.
        """
        text = str(value).strip()
        if _DIGITS_RE.fullmatch(text):
            return text
        match = _URL_TAIL_RE.fullmatch(text)
        if match:
            return match[1]
        raise ConfigurationError(
            f"{value!r} is not a JUFO id; pass the digits or the record URL."
        )

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the single-channel path for the id."""
        return f"{KANAVA_PATH}/{self._normalize_id(str(id))}"

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the channel exists; a miss returns ``False``.

        Uses ``GET`` so the client reads the miss from the body. A missing
        id answers 404 with an empty body; the empty-array answer of the
        search route is a miss too, and both surface as ``NotFoundError``.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True


__all__ = ["ChannelsResource"]
