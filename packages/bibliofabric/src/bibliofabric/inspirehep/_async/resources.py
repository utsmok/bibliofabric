"""Resource base shared by the INSPIRE resources.

INSPIRE searches take ``q``, ``sort``, ``size``, ``page``, and ``fields``
parameters, page from 1, and answer an Invenio ``hits`` envelope, which the
shared dialect and unwrapper express. Record ids are bare numeric recids,
accepted as ``str`` or ``int``.
"""

from collections.abc import Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import Resource

from ..dialect import INSPIREHEP_DIALECT


class InspireHepResource[E: BaseModel](Resource[E]):
    """Base client for INSPIRE resources: dialect and id normalization."""

    dialect = INSPIREHEP_DIALECT

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare record id. ``https://inspirehep.net/api/literature/451647``
        and ``451647`` both become ``451647``."""
        normalized = str(value).strip()
        normalized = normalized.removeprefix("https://inspirehep.net/api/")
        normalized = normalized.removeprefix("http://inspirehep.net/api/")
        return normalized.rstrip("/").split("/")[-1]

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """OR the ids of one chunk into ``q``.

        INSPIRE has no batch route; a search over ``control_number:x OR
        control_number:y`` fetches a chunk. The ``id`` field maps to the
        ``control_number`` clause INSPIRE answers on every collection.
        """
        clause = "control_number" if field == "id" else field
        return {"q": " OR ".join(f"{clause}:{value}" for value in values)}


__all__ = ["InspireHepResource"]
