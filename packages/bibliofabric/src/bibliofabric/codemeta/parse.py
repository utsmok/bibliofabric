"""Parse ``codemeta.json`` and ``CITATION.cff`` files into typed models.

The parsers are pure: they read text or mappings and validate them, and
never touch the network. Failures raise ``bibliofabric.ValidationError``.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from bibliofabric import validate_model
from bibliofabric.exceptions import ValidationError

from .models import CffRecord, CodemetaRecord


def parse_codemeta(source: Mapping[str, Any] | str | bytes) -> CodemetaRecord:
    """Parse a codemeta.json document from a mapping or JSON text.

    A document that is not a single JSON-LD node raises
    :class:`bibliofabric.ValidationError`; the flat ``@graph`` form is not
    supported, and a structured ``@context`` object raises too, while an
    ``@context`` array is accepted when one string entry names CodeMeta.
    Unknown terms raise too, so a document that carries a key
    outside the CodeMeta vocabulary fails instead of parsing.
    """
    data = _decode_json(source)
    if not isinstance(data, Mapping):
        raise ValidationError(
            "A codemeta.json document must be a JSON object.",
            raw=data,
            error=ValueError("not a JSON object"),
        )
    if "@graph" in data:
        raise ValidationError(
            "A codemeta.json document in @graph form is not supported; "
            "parse the single node of the graph instead.",
            raw=data,
            error=ValueError("@graph form"),
        )
    return validate_model(CodemetaRecord, data)


def parse_codemeta_file(path: Path | str) -> CodemetaRecord:
    """Read and parse a codemeta.json file."""
    return parse_codemeta(Path(path).read_text(encoding="utf-8"))


def parse_cff(source: Mapping[str, Any] | str | bytes) -> CffRecord:
    """Parse a CITATION.cff document from a mapping or YAML text.

    The file is validated against the published 1.2.0 schema shape, so
    keys the format does not define raise, while files that declare an
    older ``cff-version`` still parse when their keys fit.
    """
    data = _decode_yaml(source)
    if not isinstance(data, Mapping):
        raise ValidationError(
            "A CITATION.cff document must be a mapping.",
            raw=data,
            error=ValueError("not a mapping"),
        )
    return validate_model(CffRecord, data)


def parse_cff_file(path: Path | str) -> CffRecord:
    """Read and parse a CITATION.cff file."""
    return parse_cff(Path(path).read_text(encoding="utf-8"))


def _decode_json(source: Mapping[str, Any] | str | bytes) -> Any:
    """Return the parsed JSON of ``source``, mapping dicts through."""
    if isinstance(source, Mapping):
        return source
    try:
        return json.loads(source)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValidationError(
            f"The codemeta.json document is not valid JSON: {error}",
            raw=source,
            error=error,
        ) from error


def _decode_yaml(source: Mapping[str, Any] | str | bytes) -> Any:
    """Return the parsed YAML of ``source``, mapping dicts through."""
    if isinstance(source, Mapping):
        return source
    text = source.decode("utf-8") if isinstance(source, bytes) else source
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValidationError(
            f"The CITATION.cff document is not valid YAML: {error}",
            raw=source,
            error=error,
        ) from error


__all__ = [
    "parse_codemeta",
    "parse_codemeta_file",
    "parse_cff",
    "parse_cff_file",
]
