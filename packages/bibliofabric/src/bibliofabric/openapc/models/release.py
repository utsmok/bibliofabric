"""Models for one OpenAPC release on Zenodo."""

from typing import Any, Self

from pydantic import BaseModel, ConfigDict

from bibliofabric.types import SafeList, SafeStr
from bibliofabric.zenodo.models import ZenodoRecord


class OpenapcReleaseFile(BaseModel):
    """One file of a release record (``key``, ``size``, ``checksum``)."""

    key: SafeStr | None = None
    size: int | None = None
    checksum: SafeStr | None = None
    links: dict[str, Any] = {}

    model_config = ConfigDict(extra="allow")


class OpenapcRelease(BaseModel):
    """One versioned OpenAPC release.

    Built from a Zenodo record of the OpenAPC release family.
    ``record_id`` is the numeric id of the version record, ``version`` the
    release tag (``v5.17.1-0-0``), and ``date`` the release date.
    ``file_key`` names the release archive when the record carries exactly
    one file, which every release so far does (the repository zip); it is
    ``None`` for a record with several files, whose files are downloaded
    individually.
    """

    record_id: int
    concept_id: str | None = None
    version: str | None = None
    date: str | None = None
    doi: str | None = None
    title: str | None = None
    file_key: str | None = None
    file_size: int | None = None
    files: SafeList[OpenapcReleaseFile] = []

    model_config = ConfigDict(extra="allow")

    @classmethod
    def from_zenodo(cls, record: ZenodoRecord) -> Self:
        """Build a release from one Zenodo record of the release family."""
        files = [
            OpenapcReleaseFile(
                key=file.key or None,
                size=file.size,
                checksum=file.checksum or None,
                links=file.links,
            )
            for file in record.files
        ]
        single = files[0] if len(files) == 1 else None
        return cls(
            record_id=record.id,
            concept_id=record.concept_id,
            version=record.metadata.version if record.metadata else None,
            date=record.metadata.publication_date if record.metadata else None,
            doi=record.doi,
            title=record.title or None,
            file_key=single.key if single is not None else None,
            file_size=single.size if single is not None else None,
            files=files,
        )


__all__ = ["OpenapcRelease", "OpenapcReleaseFile"]
