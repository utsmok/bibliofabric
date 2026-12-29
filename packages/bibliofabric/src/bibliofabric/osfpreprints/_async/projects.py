"""Client for the OSF ``/nodes/`` routes: projects and their components.

OSF API v2 calls a project and a component a node. ``files()`` walks the
``osfstorage`` provider of a project and of its child nodes with the depth
and listing caps fetchpdf's ``retrieval/supplement_index.py`` used (4 and
200).
"""

from collections import deque
from urllib.parse import quote, urlsplit

from bibliofabric import BaseApiClient, attached_request
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ..dialect import OSF_MAX_PAGE_SIZE
from ..ids import osf_guid
from ..models import OsfFile, Project
from .resources import OsfResourceBase


class _Nodes(OsfResourceBase[Project]):
    """The ``/nodes/`` detail route: project and component records."""

    path = "nodes/"
    model = Project
    batch_size = 0


class _NodeChildren(OsfResourceBase[Project]):
    """The child nodes of one node (``/nodes/{id}/children/``)."""

    model = Project
    batch_size = 0


class _NodeFiles(OsfResourceBase[OsfFile]):
    """One ``osfstorage`` listing of a node: its storage root or a folder."""

    model = OsfFile
    batch_size = 0


class ProjectsResource:
    """Client for OSF projects and components (API ``nodes``).

    Both methods take a GUID in every spelling
    :func:`bibliofabric.osfpreprints.osf_guid` reads: a bare id, an
    ``osf.io`` URL, or a DOI under an OSF registrant.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource over an owning :class:`OsfPreprintsClient`."""
        self._client = client

    async def get(self, guid: str) -> Project:
        """Return the project or component node a GUID names.

        The GUID of a node is its node id, so the node route answers
        directly. When it answers 404, the GUID names something else, and
        ``/v2/guids/{guid}/`` is asked where it points: a node is
        returned, anything else (a preprint, a registration) raises
        :class:`NotFoundError` naming the referent.
        """
        node_id = osf_guid(guid)
        try:
            return await _Nodes(self._client).get(node_id)
        except NotFoundError:
            return await _Nodes(self._client).get(await self._resolved_id(node_id))

    async def files(
        self, guid: str, *, max_depth: int = 4, max_nodes: int = 200
    ) -> list[OsfFile]:
        """Return the ``osfstorage`` files of the project a GUID names.

        The walk covers the project first and then its child nodes in
        tree order (components, then their components), and follows folders
        ``max_depth`` levels below each storage root (``0`` lists only the
        root). ``max_nodes`` bounds the whole walk: the storage root of
        every visited node and every folder listing count against it, so
        one call sends at most that many listing requests, plus their
        pages and one child listing per node. Folder records are left out;
        every file record carries its ``materialized_path``.
        """
        if max_depth < 0:
            raise ConfigurationError(f"max_depth must be >= 0, got {max_depth}.")
        if max_nodes < 1:
            raise ConfigurationError(f"max_nodes must be >= 1, got {max_nodes}.")
        project = await self.get(guid)
        files: list[OsfFile] = []
        budget = max_nodes
        pending: deque[str] = deque([project.id])
        while pending and budget > 0:
            node_id = pending.popleft()
            found, budget = await self._node_files(
                node_id, max_depth=max_depth, budget=budget
            )
            files.extend(found)
            # Children are worth listing only once the queued nodes can
            # still leave budget for more.
            if len(pending) < budget:
                children = _NodeChildren(
                    self._client, path=f"nodes/{quote(node_id, safe='')}/children/"
                ).iterate(page_size=OSF_MAX_PAGE_SIZE, limit=budget - len(pending))
                async for child in children:
                    pending.append(child.id)
        return files

    async def _resolved_id(self, node_id: str) -> str:
        """Return the node id the guid route points ``node_id`` at.

        ``GET /v2/guids/{id}/`` answers 302 with an empty body and a
        ``Location`` on the referent's own route (``/v2/nodes/{id}/``,
        ``/v2/preprints/{id}/``); an unknown GUID answers 404.
        """
        response = await self._client.request(
            "GET", f"guids/{quote(node_id, safe='')}/", follow_redirects=False
        )
        head, slash, referent_id = (
            urlsplit(response.headers.get("location", ""))
            .path.strip("/")
            .rpartition("/")
        )
        kind = head.rsplit("/", 1)[-1]
        if not slash or not referent_id:
            raise APIError(
                f"The guid route answered {response.status_code} without a "
                "resource location.",
                request=attached_request(response),
                response=response,
            )
        if kind != "nodes":
            raise NotFoundError(
                f"GUID {node_id} names a {kind.removesuffix('s')}, not a project.",
                response=response,
            )
        return referent_id

    async def _node_files(
        self, node_id: str, *, max_depth: int, budget: int
    ) -> tuple[list[OsfFile], int]:
        """List the storage of one node through its folders, depth first.

        Returns the file records found and the budget left; every listing
        costs one budget unit and the walk stops at zero.
        """
        root = f"nodes/{quote(node_id, safe='')}/files/osfstorage/"
        files: list[OsfFile] = []
        stack: list[tuple[str, int]] = [("", 0)]
        while stack and budget > 0:
            folder_id, depth = stack.pop()
            budget -= 1
            path = f"{root}{quote(folder_id, safe='')}/" if folder_id else root
            entries = await _NodeFiles(self._client, path=path).collect(
                page_size=OSF_MAX_PAGE_SIZE
            )
            files.extend(entry for entry in entries if entry.kind != "folder")
            if depth < max_depth:
                # Reversed so the first folder pops first and files keep
                # the order the storage shows them in.
                stack.extend(
                    (entry.id, depth + 1)
                    for entry in reversed(entries)
                    if entry.kind == "folder"
                )
        return files, budget


__all__ = ["ProjectsResource"]
