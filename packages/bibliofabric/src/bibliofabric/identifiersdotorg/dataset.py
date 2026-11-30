"""Reader for the downloaded resolver dataset
(``resolutionApi/getResolverDataset``)."""

import json
from collections.abc import Iterator
from pathlib import Path

from bibliofabric.exceptions import validate_model

from .models import Namespace


def iter_resolver_dataset(path: Path | str) -> Iterator[Namespace]:
    """Yield one :class:`Namespace` per namespace of a downloaded dataset.

    The dataset file is the JSON answer of
    ``https://registry.api.identifiers.org/resolutionApi/getResolverDataset``
    (about 2 MB): every namespace of the registry with its nested
    resources. Namespaces validate lazily, one at a time; a record that
    does not match the model raises
    :class:`bibliofabric.ValidationError`. The top-level ``apiVersion`` and
    ``errorMessage`` keys of the envelope are not returned; an envelope
    without a ``payload.namespaces`` list raises ``ValueError``.
    """
    body = json.loads(Path(path).read_text(encoding="utf-8"))
    payload = body.get("payload") if isinstance(body, dict) else None
    namespaces = payload.get("namespaces") if isinstance(payload, dict) else None
    if not isinstance(namespaces, list):
        raise ValueError(
            "not a resolver dataset: no payload.namespaces list in the JSON body."
        )
    for record in namespaces:
        yield validate_model(Namespace, record)


__all__ = ["iter_resolver_dataset"]
