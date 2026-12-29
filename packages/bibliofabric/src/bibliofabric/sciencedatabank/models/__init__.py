"""Pydantic models of a Science Data Bank dataset header, a file tree entry,
and the listing envelope."""

from datetime import datetime
from typing import Annotated, Any
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

from ..ids import listing_version


def _empty_as_none(value: Any) -> Any:
    """Return an empty string as ``None``; folders carry ``md5: ""``."""
    return None if value == "" else value


_OptionalText = Annotated[str | None, BeforeValidator(_empty_as_none)]


class DatasetTitle(BaseModel):
    """One title of a dataset as its DataCite record lists it."""

    title: SafeStr
    lang: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class DatasetHeader(BaseModel):
    """The header of a dataset, read from its DataCite record.

    ``url`` is the landing page, and its ``dataSetId`` query parameter is the
    id the file listing wants; ``dataset_id`` reads it. ``version`` is the
    text DataCite stores (``V3`` or ``1.0.0``) and ``listing_version`` its
    spelling for the listing (``V3`` or ``V1``). Creators keep the DataCite
    shape as dictionaries.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    doi: SafeStr
    url: SafeStr | None = None
    version: SafeStr | None = None
    titles: list[DatasetTitle] = Field(default_factory=list)
    publisher: SafeStr | None = None
    publication_year: int | None = Field(default=None, alias="publicationYear")
    sizes: SafeList[SafeStr] = Field(default_factory=list)
    creators: list[dict[str, Any]] = Field(default_factory=list)
    types: dict[str, Any] = Field(default_factory=dict)

    @property
    def title(self) -> str | None:
        """The first title, or ``None`` when the record carries none."""
        return self.titles[0].title if self.titles else None

    @property
    def dataset_id(self) -> str | None:
        """The dataSetId the landing URL names, or ``None`` when it names none."""
        if not self.url:
            return None
        ids = parse_qs(urlsplit(self.url).query).get("dataSetId") or []
        return ids[0] if ids else None

    @property
    def listing_version(self) -> str | None:
        """The version in the spelling the listing wants (``V1``), or ``None``."""
        return listing_version(self.version)


class FileEntry(BaseModel):
    """One entry of a dataset's file tree.

    A folder has ``dir`` set, an empty ``md5``, and ``size`` 0; its ``path``
    is the full path its own listing takes. A ``link`` entry points at an
    external resource under ``url`` instead of a stored file. ``md5`` and
    ``size`` are what the repository declares for a stored file.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    dataset_id: SafeStr | None = Field(default=None, alias="datasetId")
    version: SafeStr | None = None
    file_name: SafeStr | None = Field(default=None, alias="fileName")
    path: SafeStr | None = None
    md5: _OptionalText = None
    suffix: SafeStr | None = None
    size: int | None = None
    dir: bool | None = None
    link: bool | None = None
    url: SafeStr | None = None
    index: int | None = None
    parent_file_count: int | None = Field(default=None, alias="parentFileCount")
    create_time: datetime | None = Field(default=None, alias="createTime")
    modify_time: datetime | None = Field(default=None, alias="modifyTime")

    @property
    def name(self) -> str:
        """The file name: ``fileName``, or the last path segment when absent."""
        if self.file_name:
            return self.file_name
        return (self.path or "").rsplit("/", 1)[-1]

    @property
    def is_file(self) -> bool:
        """Whether the entry is a stored file (neither a folder nor a link)."""
        return not self.dir and not self.link

    @property
    def checksum(self) -> str | None:
        """The declared md5 as ``md5:<hex>``, or ``None``."""
        return f"md5:{self.md5}" if self.md5 else None


class ListingEnvelope(BaseModel):
    """The envelope of a listing page.

    ``code`` is 20000 on success; any other code is an error that
    :meth:`DatasetsResource.files` raises as ``APIError``. ``data`` is the
    page of entries, empty for a missing dataset, a wrong version, or an
    empty folder.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    code: int
    message: SafeStr | None = None
    message_en: SafeStr | None = Field(default=None, alias="messageEn")
    data: list[FileEntry] | None = None


__all__ = ["DatasetHeader", "DatasetTitle", "FileEntry", "ListingEnvelope"]
