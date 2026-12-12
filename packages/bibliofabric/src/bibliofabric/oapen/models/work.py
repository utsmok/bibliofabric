"""Pydantic models for OAPEN books and chapters."""

from bibliofabric.dspace import DspaceWork


class OapenWork(DspaceWork):
    """One OAPEN book or chapter: the shared DSpace field set.

    Fields the record does not carry stay ``None`` or empty. OAPEN sets
    ``dc.type`` to ``book`` for monographs and ``chapter`` for chapters.
    """

    model_config = DspaceWork.model_config


__all__ = ["OapenWork"]
