"""Pydantic models of the PMC article identifiers, manifests, and objects."""

import re
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


def _number_as_text(value: Any) -> Any:
    """Return a JSON number as text; pmids arrive as numbers on both hosts."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return str(value)
    return value


_NumberAsText = Annotated[str, BeforeValidator(_number_as_text)]

_MD5 = re.compile(r"[0-9a-fA-F]{32}")


class ArticleVersion(BaseModel):
    """One version of an article in PMC (``versions=yes`` on the ID Converter).

    ``pmcid`` carries the version suffix (``PMC10000338.2``), ``current`` says
    which version PMC shows for the versionless PMCID, and ``mid`` is the
    manuscript id of an author manuscript version.
    """

    pmcid: SafeStr | None = None
    aiid: int | None = None
    doi: SafeStr | None = None
    mid: SafeStr | None = None
    current: bool | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class ArticleIds(BaseModel):
    """The identifiers of one article as the PMC ID Converter reports it.

    ``requested_id`` echoes the id that was asked for. ``pmid`` and ``doi``
    are absent when the article has none. ``versions`` is filled by
    ``versions=True`` and ``aiid`` by ``show_aiid=True``. A record that the
    converter could not resolve carries ``errmsg`` and ``status: error``;
    :meth:`ArticlesResource.batch_get` leaves such ids out and
    :meth:`ArticlesResource.get` raises for them.
    """

    requested_id: SafeStr | None = Field(default=None, alias="requested-id")
    pmcid: SafeStr | None = None
    pmid: _NumberAsText | None = None
    doi: SafeStr | None = None
    aiid: int | None = None
    errmsg: SafeStr | None = None
    status: SafeStr | None = None
    versions: list[ArticleVersion] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def current_version(self) -> ArticleVersion | None:
        """The version PMC shows for the versionless PMCID, or ``None``."""
        return next((version for version in self.versions if version.current), None)


class ArticleManifest(BaseModel):
    """The manifest of one article version in the Open Data bucket.

    ``pmcid`` has no version suffix and ``version`` is the number of the
    version the folder ``PMC<n>.<version>/`` holds. The URLs are
    ``s3://pmc-oa-opendata/<key>?md5=<hex>`` strings; ``pdf_url`` and
    ``media_urls`` are absent when the licence withholds those files.
    """

    pmcid: SafeStr | None = None
    version: int | None = None
    pmid: _NumberAsText | None = None
    doi: SafeStr | None = None
    mid: SafeStr | None = None
    title: SafeStr | None = None
    citation: SafeStr | None = None
    is_pmc_openaccess: bool | None = None
    is_manuscript: bool | None = None
    is_historical_ocr: bool | None = None
    is_retracted: bool | None = None
    license_code: SafeStr | None = None
    pdf_url: SafeStr | None = None
    text_url: SafeStr | None = None
    xml_url: SafeStr | None = None
    media_urls: SafeList[SafeStr] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def versioned_pmcid(self) -> str | None:
        """The PMCID with its version (``PMC1817752.1``), or ``None``."""
        if not self.pmcid or self.version is None:
            return None
        return f"{self.pmcid}.{self.version}"


class ObjectInfo(BaseModel):
    """One object of a ListObjectsV2 page.

    ``etag`` is the value S3 serves, in double quotes; ``last_modified`` is
    UTC. The other served fields (``ChecksumAlgorithm``, ``ChecksumType``,
    ``StorageClass``) stay in ``model_extra``.
    """

    key: str = Field(alias="Key")
    size: int = Field(alias="Size")
    last_modified: datetime | None = Field(default=None, alias="LastModified")
    etag: SafeStr | None = Field(default=None, alias="ETag")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def name(self) -> str:
        """The file name: the last path segment of the key."""
        return self.key.rsplit("/", 1)[-1]

    @property
    def md5(self) -> str | None:
        """The md5 the ``ETag`` holds, or ``None`` when it holds none."""
        etag = (self.etag or "").strip('"')
        return etag.lower() if _MD5.fullmatch(etag) else None


__all__ = [
    "ArticleIds",
    "ArticleManifest",
    "ArticleVersion",
    "_NumberAsText",
    "ObjectInfo",
]
