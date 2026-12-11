"""Client for the OSF ``/preprints`` endpoint and its sub-routes."""

from urllib.parse import quote

from bibliofabric import attached_request, validate_model

from ..dialect import OSF_MAX_PAGE_SIZE, PREPRINT_SORT_OPTIONS
from ..models import (
    OsfCitation,
    OsfContributor,
    OsfFile,
    OsfIdentifier,
    OsfInstitution,
    OsfPreprint,
    OsfReviewAction,
    OsfStyledCitation,
    OsfSubject,
)
from .resources import OsfResourceBase, _require_id


class _PreprintFiles(OsfResourceBase[OsfFile]):
    """The storage root folders of one preprint."""

    model = OsfFile
    batch_size = 0


class _PreprintContributors(OsfResourceBase[OsfContributor]):
    """The contributor entries of one preprint."""

    model = OsfContributor
    batch_size = 0


class _PreprintIdentifiers(OsfResourceBase[OsfIdentifier]):
    """The identifier records of one preprint."""

    model = OsfIdentifier
    batch_size = 0


class _PreprintSubjects(OsfResourceBase[OsfSubject]):
    """The subject records of one preprint."""

    model = OsfSubject
    batch_size = 0


class _PreprintInstitutions(OsfResourceBase[OsfInstitution]):
    """The affiliated institutions of one preprint."""

    model = OsfInstitution
    batch_size = 0


class _PreprintReviewActions(OsfResourceBase[OsfReviewAction]):
    """The review actions of one preprint; reads need a personal token."""

    model = OsfReviewAction
    batch_size = 0


class PreprintsResource(OsfResourceBase[OsfPreprint]):
    """Client for the ``/preprints/`` endpoint.

    ``search()``, ``iterate()``, ``count()``, and ``get()`` cover the list
    and detail routes. The sub-resource methods each walk their route to a
    full list; every one of them is small except where noted.
    """

    path = "preprints/"
    model = OsfPreprint
    batch_size = 0
    _sort_options = PREPRINT_SORT_OPTIONS

    def _scoped_path(self, id: str, suffix: str) -> str:
        """Return ``preprints/{id}/{suffix}/`` for one sub-route."""
        pid = _require_id(f"{type(self).__name__}", id)
        return f"preprints/{quote(pid, safe='')}/{suffix}/"

    async def files(self, id: str) -> list[OsfFile]:
        """Return the storage root folders of one preprint.

        The primary file record itself lives under ``storage_files()`` or
        the ``primary_file_id`` relationship.
        """
        scoped = _PreprintFiles(self._client, path=self._scoped_path(id, "files"))
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def storage_files(self, id: str) -> list[OsfFile]:
        """Return the files in the ``osfstorage`` root of one preprint.

        The primary file (``preprint.pdf`` and friends) appears here with
        its size, hashes, and version count.
        """
        scoped = _PreprintFiles(
            self._client, path=self._scoped_path(id, "files/osfstorage")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def citation(self, id: str) -> OsfCitation:
        """Return the citation facts of one preprint.

        For a rendered citation string in a specific style, use
        ``styled_citation()``.
        """
        pid = _require_id(f"{type(self).__name__}.citation", id)
        response = await self._client.request(
            "GET", f"preprints/{quote(pid, safe='')}/citation/"
        )
        body = self._client._parse_body(response)
        return validate_model(
            OsfCitation,
            self._unwrapper.item(body),
            request=attached_request(response),
            response=response,
        )

    async def styled_citation(self, id: str, style: str = "apa") -> OsfStyledCitation:
        """Return one preprint citation rendered in the given style id.

        ``style`` is a citation style id such as ``"apa"``; the ids a
        provider offers come from ``client.providers.citation_styles()``.
        """
        pid = _require_id(f"{type(self).__name__}.styled_citation", id)
        wanted = _require_id(f"{type(self).__name__}.styled_citation.style", style)
        response = await self._client.request(
            "GET", f"preprints/{quote(pid, safe='')}/citation/{quote(wanted, safe='')}/"
        )
        body = self._client._parse_body(response)
        return validate_model(
            OsfStyledCitation,
            self._unwrapper.item(body),
            request=attached_request(response),
            response=response,
        )

    async def contributors(self, id: str) -> list[OsfContributor]:
        """Return every contributor entry of one preprint."""
        scoped = _PreprintContributors(
            self._client, path=self._scoped_path(id, "contributors")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def bibliographic_contributors(self, id: str) -> list[OsfContributor]:
        """Return the bibliographic contributor entries of one preprint.

        Upstream serves the same records as ``contributors()`` for the
        preprints probed; the route exists separately for permission
        filtering.
        """
        scoped = _PreprintContributors(
            self._client, path=self._scoped_path(id, "bibliographic_contributors")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def identifiers(self, id: str) -> list[OsfIdentifier]:
        """Return the identifier records of one preprint.

        The collection stays empty until the preprint's DOI is registered;
        the ``doi`` attribute of the preprint carries the DOI either way.
        """
        scoped = _PreprintIdentifiers(
            self._client, path=self._scoped_path(id, "identifiers")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def subjects(self, id: str) -> list[OsfSubject]:
        """Return the subject records of one preprint."""
        scoped = _PreprintSubjects(self._client, path=self._scoped_path(id, "subjects"))
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def versions(self, id: str) -> list[OsfPreprint]:
        """Return every version record of one preprint, newest first.

        Each version is a full preprint record with its own id suffix
        (``muryv_v1``, ``muryv_v2``).
        """
        scoped = PreprintsResource(self._client, path=self._scoped_path(id, "versions"))
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def institutions(self, id: str) -> list[OsfInstitution]:
        """Return the affiliated institutions of one preprint.

        The collection is empty for the preprints probed.
        """
        scoped = _PreprintInstitutions(
            self._client, path=self._scoped_path(id, "institutions")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def review_actions(self, id: str) -> list[OsfReviewAction]:
        """Return the review actions of one preprint.

        Needs an ``api_key``; the route answers 401 without credentials.
        The attribute shape is unverified against a live answer.
        """
        scoped = _PreprintReviewActions(
            self._client, path=self._scoped_path(id, "review_actions")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)


__all__ = ["PreprintsResource"]
