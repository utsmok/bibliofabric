"""Response unwrapper for the OSF Preprints API.

The API speaks JSON:API, but it puts the pagination total under
``links.meta.total`` instead of the usual ``meta.total``. The client
therefore subclasses :class:`bibliofabric.unwrap.JsonApiUnwrapper` to read
the total from where OSF serves it.
"""

from typing import Any

from bibliofabric.unwrap import JsonApiUnwrapper


class OsfUnwrapper(JsonApiUnwrapper):
    """Read an OSF JSON:API envelope (``data``, ``links`` with ``meta``)."""

    def total(self, body: Any) -> int | None:
        """Return ``links.meta.total`` when it is an integer.

        OSF list answers carry the pagination total inside the ``links``
        object (``{"links": {"meta": {"total": ..., "per_page": ...}}}``).
        Single-entity answers have no ``links`` object at the top level, so
        the total is ``None`` there.
        """
        links = body.get("links") if isinstance(body, dict) else None
        meta = links.get("meta") if isinstance(links, dict) else None
        total = meta.get("total") if isinstance(meta, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None


__all__ = ["OsfUnwrapper"]
