"""Clients for the HAL referential routes under ``/ref/``.

Every referential answers the Solr shape with ``docid`` as its unique key;
``get()`` and ``exists()`` therefore address a record by ``docid`` through a
one-row query, because the routes have no single-record path. The
``ref/instance`` index carries no ``docid`` field and pages by offset only.
"""

from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..models import (
    HalAuthor,
    HalDomain,
    HalInstance,
    HalJournal,
    HalMetadata,
    HalProject,
    HalStructure,
)
from .resources import HAL_DIALECT, HAL_INSTANCE_DIALECT, HalResource


class RefResource[E: BaseModel](HalResource[E]):
    """Base for the ``/ref/`` resources; ids are ``docid`` values."""

    def _require_docid(self, id: str | int) -> str:
        """Return the stripped ``docid``, raising on a blank one."""
        docid = self._normalize_id(str(id))
        if not docid:
            raise ConfigurationError(
                f"{type(self).__name__} requires a non-empty docid."
            )
        return docid

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Fetch one referential record by its ``docid``."""
        docid = self._require_docid(id)
        page = await self.search(
            query=f'docid:"{docid}"', select=select, page_size=1, params=params
        )
        if not page.results:
            raise NotFoundError(
                f"HAL has no {type(self).__name__} record for docid {id!r}."
            )
        return page.results[0]

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when a referential record has this ``docid``."""
        docid = self._require_docid(id)
        return await self.count(query=f'docid:"{docid}"') > 0


class StructuresResource(RefResource[HalStructure]):
    """Client for ``/ref/structure``, the research structures."""

    path = "ref/structure"
    model = HalStructure
    dialect = HAL_DIALECT
    default_fields = (
        "docid",
        "label_s",
        "name_s",
        "acronym_s",
        "type_s",
        "country_s",
        "address_s",
        "valid_s",
        "locked_bool",
        "parentDocid_i",
        "parentName_s",
        "parentAcronym_s",
        "parentType_s",
        "parentRor_s",
        "parentIsni_s",
        "parentIdref_s",
        "parentUrl_s",
        "parentCountry_s",
        "parentAddress_s",
        "updateDate_s",
    )


class JournalsResource(RefResource[HalJournal]):
    """Client for ``/ref/journal``, the journals."""

    path = "ref/journal"
    model = HalJournal
    dialect = HAL_DIALECT
    default_fields = (
        "docid",
        "title_s",
        "label_s",
        "issn_s",
        "eissn_s",
        "publisher_s",
        "url_s",
        "doiRoot_s",
        "valid_s",
        "aliasDocid_i",
        "updateDate_s",
    )


class AuthorsResource(RefResource[HalAuthor]):
    """Client for ``/ref/author``, the author references.

    A ``docid`` has the ``<form>-<person>`` form, for example ``164005-0``.
    """

    path = "ref/author"
    model = HalAuthor
    dialect = HAL_DIALECT
    default_fields = (
        "docid",
        "form_i",
        "firstName_s",
        "lastName_s",
        "fullName_s",
        "fullName_sci",
        "valid_s",
    )


class DomainsResource(RefResource[HalDomain]):
    """Client for ``/ref/domain``, the HAL domains."""

    path = "ref/domain"
    model = HalDomain
    dialect = HAL_DIALECT
    default_fields = (
        "docid",
        "code_s",
        "label_s",
        "en_domain_s",
        "fr_domain_s",
        "level_i",
        "parent_i",
        "haveNext_bool",
    )


class InstancesResource(RefResource[HalInstance]):
    """Client for ``/ref/instance``, the portal instances.

    This index has no ``docid`` field, so it pages by ``start`` offset and
    sorts on its own ``id`` field instead. The route ignores ``q`` and
    answers the full table for every query, so ``get()`` and ``exists()``
    match the requested ``id`` against that table on the client side. The
    match runs on ``iterate()``, so it finds an id beyond the first page if
    the route starts honoring ``rows`` and ``start``.
    """

    path = "ref/instance"
    model = HalInstance
    dialect = HAL_INSTANCE_DIALECT
    batch_field = "id"
    default_fields = ("id", "code", "name", "url", "deprecated")

    async def _find(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> HalInstance | None:
        """Return the table record whose ``id`` matches, or ``None``."""
        wanted = self._normalize_id(str(id))
        if not wanted:
            raise ConfigurationError(f"{type(self).__name__} requires a non-empty id.")
        async for record in self.iterate(query="*", select=select, params=params):
            if self._normalize_id(record.id) == wanted:
                return record
        return None

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> HalInstance:
        """Fetch one portal instance by its ``id``."""
        record = await self._find(id, select=select, params=params)
        if record is None:
            raise NotFoundError(f"HAL has no portal instance with id {id!r}.")
        return record

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when a portal instance has this ``id``."""
        return await self._find(id, select=["id"]) is not None


class ProjectsResource(RefResource[HalProject]):
    """Client for ``/ref/anrproject`` and ``/ref/europeanproject``.

    The client exposes the two routes as separate instances
    (``client.anr_projects`` and ``client.european_projects``); the class
    itself carries the ANR path.
    """

    path = "ref/anrproject"
    model = HalProject
    dialect = HAL_DIALECT
    default_fields = (
        "docid",
        "title_s",
        "acronym_s",
        "reference_s",
        "openaireId_s",
        "yearDate_s",
        "valid_s",
    )


class MetadatasResource(RefResource[HalMetadata]):
    """Client for ``/ref/metadatalist``, the metadata value tables."""

    path = "ref/metadatalist"
    model = HalMetadata
    dialect = HAL_DIALECT
    default_fields = (
        "docid",
        "metaName_s",
        "metaValue_s",
        "label_s",
        "metaLabel_s",
        "en_metaLabel_s",
        "fr_metaLabel_s",
    )


__all__ = [
    "AuthorsResource",
    "DomainsResource",
    "InstancesResource",
    "JournalsResource",
    "MetadatasResource",
    "ProjectsResource",
    "RefResource",
    "StructuresResource",
]
