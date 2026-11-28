"""Parsers for the JSON-LD record nodes of the ISSN Portal.

``parse_issn_record`` and ``parse_issn_l`` validate one JSON-LD node into
the typed models and keep the untouched node on the ``raw`` attribute. A
body that is not one JSON-LD object raises :class:`ValidationError`; pass
the ``response`` to attach it to the error.
"""

from typing import Any

import httpx
from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import ValidationError
from bibliofabric.ids import normalize_issn

from .models import IssnLRecord, SeriatimRecord


def parse_issn_record(
    node: Any, *, response: httpx.Response | None = None
) -> SeriatimRecord:
    """Validate one ``/resource/ISSN`` JSON-LD node into a typed record.

    The node must be a single JSON object (the Portal answers one node, not
    an ``@graph`` array). ``record.raw`` holds the untouched node.
    """
    record = _validate_node(node, SeriatimRecord, response=response)
    record.raw = dict(node)
    return record


def parse_issn_l(node: Any, *, response: httpx.Response | None = None) -> IssnLRecord:
    """Validate one ``/resource/ISSN-L`` JSON-LD node into a typed record.

    ``record.raw`` holds the untouched node.
    """
    record = _validate_node(node, IssnLRecord, response=response)
    record.raw = dict(node)
    return record


def record_issn(record: SeriatimRecord) -> str:
    """Return the normalized ISSN of a record.

    Reads the ``#ISSN`` identifier node first and falls back to the
    ``identifier`` key, so cancelled records work too. Raises
    :class:`bibliofabric.exceptions.ValidationError` when the record carries
    no usable ISSN.
    """
    value = record.issn or record.identifier
    if not value:
        raise ValidationError(
            f"The record of {record.id or '<unknown>'} carries no ISSN value.",
            raw=record,
            error=ValueError("no ISSN value"),
            model_name=type(record).__name__,
        )
    return normalize_issn(value)


def _validate_node[M: SeriatimRecord | IssnLRecord](
    node: Any, model: type[M], *, response: httpx.Response | None = None
) -> M:
    """Validate one JSON-LD node against ``model`` with the HTTP context."""
    return validate_model(
        model, node, request=attached_request(response), response=response
    )


__all__ = ["parse_issn_l", "parse_issn_record", "record_issn"]
