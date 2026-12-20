"""CSV parser for the OA Forward Registry export."""

import csv
import io
from collections.abc import Iterator

import httpx

from bibliofabric.exceptions import validate_model

from .models import OaForwardAgreement


def iter_registry_rows(
    content: bytes,
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[OaForwardAgreement]:
    """Yield validated :class:`OaForwardAgreement` rows from raw CSV bytes."""
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    for raw in reader:
        cleaned = {
            (k.strip() if isinstance(k, str) else ""): (
                v.strip() if isinstance(v, str) else ""
            )
            for k, v in raw.items()
            if k is not None
        }
        if not any(cleaned.values()):
            continue
        yield validate_model(
            OaForwardAgreement,
            cleaned,
            request=request,
            response=response,
        )


__all__ = ["iter_registry_rows"]
