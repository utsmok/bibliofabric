"""Shared validation of record lists with ``on_error`` support."""

from collections.abc import Sequence
from typing import Any

import httpx
from pydantic import BaseModel

from bibliofabric import (
    OnError,
    ValidationError,
    validate_model,
)
from bibliofabric.exceptions import ConfigurationError


def _check_on_error(on_error: OnError) -> None:
    """Raise unless ``on_error`` is a supported policy."""
    if on_error not in ("raise", "skip"):
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


def validate_records[E: BaseModel](
    records: Sequence[Any],
    model: type[E],
    *,
    on_error: OnError,
    failures: list[ValidationError] | None,
    request: httpx.Request | None,
    response: httpx.Response | None,
) -> list[E]:
    """Validate ``records`` into ``model`` under an ``on_error`` policy.

    ``on_error="skip"`` drops records that fail validation and appends each
    failure to ``failures`` when the caller passed a list.
    """
    entities: list[E] = []
    for record in records:
        try:
            entities.append(
                validate_model(model, record, request=request, response=response)
            )
        except ValidationError as error:
            if on_error == "skip":
                if failures is not None:
                    failures.append(error)
                continue
            raise
    return entities


__all__ = ["_check_on_error", "validate_records"]
