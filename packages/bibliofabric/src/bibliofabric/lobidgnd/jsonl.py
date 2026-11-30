"""Reader for the JSON lines bulk format of the lobid-gnd search route."""

import json
from collections.abc import Iterator
from pathlib import Path

from bibliofabric.exceptions import APIError

from .models import GndResource


def iter_gnd_jsonl(path: Path | str) -> Iterator[GndResource]:
    """Yield one :class:`GndResource` per line of a downloaded JSONL file.

    Write the file with
    :meth:`bibliofabric.lobidgnd.AuthoritiesResource.download_jsonl`. The
    file is read line by line, so memory use stays flat. An empty file
    yields nothing; a line that is not a JSON object, or a record with no
    ``gndIdentifier``, raises :class:`bibliofabric.APIError` with the line
    number.
    """
    with Path(path).open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError as error:
                raise APIError(f"line {number} is not valid JSON: {error}") from error
            if not isinstance(record, dict):
                raise APIError(f"line {number} is not a JSON object")
            try:
                yield GndResource.model_validate(record)
            except ValueError as error:
                raise APIError(
                    f"line {number} does not validate as GndResource: {error}"
                ) from error


__all__ = ["iter_gnd_jsonl"]
