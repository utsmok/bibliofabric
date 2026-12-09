"""Client for the OpenAPC releases of the Zenodo record family."""

from typing import Any

from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.paging import Page
from bibliofabric.zenodo import ZenodoClient

from ..models import OpenapcRelease


class ReleasesResource:
    """The versioned OpenAPC releases of one Zenodo record family.

    Reads the release family through the Zenodo records resource: the
    concept record answers the newest version, and the ``versions`` route
    pages through every published release (970 of them on 2026-12-09,
    newest first). Each release becomes an
    :class:`bibliofabric.openapc.OpenapcRelease`.
    """

    def __init__(self, zenodo: ZenodoClient, concept_id: int) -> None:
        """Read the family behind ``concept_id`` through the Zenodo client."""
        self._records = zenodo.records
        self._concept_id = concept_id
        self._anchor: int | None = None

    async def _anchor_record_id(self) -> int:
        """Return a version record id of the family, cached across calls.

        The Zenodo ``versions`` route needs a version id; a concept id
        answers 404. The concept record redirects to the newest version,
        which is the anchor of the walk.
        """
        if self._anchor is None:
            newest = await self._records.get(self._concept_id)
            self._anchor = newest.id
        return self._anchor

    async def latest(self) -> OpenapcRelease:
        """Return the newest release of the family.

        The concept record follows Zenodo's redirect to the newest version.
        """
        record = await self._records.get(self._concept_id)
        return OpenapcRelease.from_zenodo(record)

    async def list(
        self, *, page: int | None = None, page_size: int | None = None
    ) -> Page[OpenapcRelease]:
        """Return one page of the release list, newest first.

        Zenodo pages the ``versions`` route like a search (25 per page
        without a token) and reports the family size in ``Page.total``.
        Two requests are made: one to anchor the walk on a version id,
        then the page itself.
        """
        anchor = await self._anchor_record_id()
        versions = await self._records.versions(anchor, page=page, page_size=page_size)
        return Page(
            results=[OpenapcRelease.from_zenodo(record) for record in versions.results],
            total=versions.total,
            next_cursor=None,
            page=versions.page,
            meta=versions.meta,
        )

    async def resolve(
        self,
        *,
        version: str | None = None,
        record_id: int | str | None = None,
    ) -> OpenapcRelease:
        """Return one release: the pinned one, or the newest.

        Give exactly one of ``version`` (the release tag, ``v5.17.1-0-0``)
        and ``record_id`` (a version record id of the family). With
        neither, the newest release is returned. A version is matched
        exactly; when no release carries the string, a unique prefix match
        wins (``v5.17.1`` pins ``v5.17.1-0-0``), and the leading ``v`` is
        optional. The walk goes through the version pages, newest first, so
        an old pin can take a few dozen requests.

        Raises:
            ConfigurationError: both of ``version`` and ``record_id`` are
                given; ``record_id`` belongs to another record family; or a
                version prefix matches several releases.
            NotFoundError: no release of the family carries the version or
                a single extension of it.
        """
        if version is not None and record_id is not None:
            raise ConfigurationError(
                "resolve takes exactly one of version= or record_id=."
            )
        if record_id is not None:
            record = await self._records.get(record_id)
            self._require_family(record)
            return OpenapcRelease.from_zenodo(record)
        if version is None:
            return await self.latest()
        return await self._resolve_version(version)

    def _require_family(self, record: Any) -> None:
        """Raise unless the record belongs to the configured family."""
        if record.concept_id is None:
            raise ConfigurationError(
                f"Zenodo record {record.id} carries no concept id, so it "
                "cannot be checked against the release family "
                f"{self._concept_id}."
            )
        if str(self._concept_id) != record.concept_id:
            raise ConfigurationError(
                f"Zenodo record {record.id} belongs to record family "
                f"{record.concept_id}, not to the OpenAPC family "
                f"{self._concept_id}; set concept_id in the settings to "
                "read another family."
            )

    async def _resolve_version(self, version: str) -> OpenapcRelease:
        """Walk the version pages for one release tag, exact before prefix."""
        wanted = {version, version if version.startswith("v") else f"v{version}"}
        anchor = await self._anchor_record_id()
        prefix_hits: list[OpenapcRelease] = []
        page = 1
        seen = 0
        while True:
            versions = await self._records.versions(anchor, page=page)
            for record in versions.results:
                release = OpenapcRelease.from_zenodo(record)
                if release.version in wanted:
                    return release
                if release.version is not None and any(
                    release.version.startswith(wanted_version)
                    for wanted_version in wanted
                ):
                    prefix_hits.append(release)
            seen += len(versions.results)
            if not versions.results or (
                versions.total is not None and seen >= versions.total
            ):
                break
            page += 1
        if len(prefix_hits) == 1:
            return prefix_hits[0]
        if prefix_hits:
            names = sorted({hit.version or "" for hit in prefix_hits})
            raise ConfigurationError(
                f"version {version!r} is ambiguous; it prefixes "
                f"{', '.join(names)} — use the full tag."
            )
        raise NotFoundError(
            f"No release of family {self._concept_id} carries version "
            f"{version!r} or a single extension of it."
        )


__all__ = ["ReleasesResource"]
