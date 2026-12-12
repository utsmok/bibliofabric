"""Pydantic models for DOAB books and chapters."""

from bibliofabric.dspace import DspaceWork


class DoabWork(DspaceWork):
    """One DOAB book or chapter: the shared DSpace field set.

    Fields the record does not carry stay ``None`` or empty. DOAB sets
    ``dc.type`` to ``book`` for monographs and ``chapter`` for chapters.
    """

    model_config = DspaceWork.model_config


__all__ = ["DoabWork"]
