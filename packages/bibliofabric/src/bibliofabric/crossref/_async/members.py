"""Members resource: ``/members`` and the ``/members/{id}/works`` scope."""

from urllib.parse import quote

from ..models import Member
from .dialect import CrossrefResource
from .works import WorksResource, scoped_works


class MembersResource(CrossrefResource[Member]):
    """Typed client for the Crossref ``/members`` routes.

    Accepts plain ``query`` plus the member-specific filters (``prefix``,
    ``backfile-doi-count``, ``current-doi-count``).
    """

    path = "members"
    model = Member
    supports_filter = True

    def works(self, member_id: str | int) -> WorksResource:
        """Return a works resource bound to ``members/{id}/works``.

        Repeated calls with the same member id return the same object.
        """
        member_id = quote(str(member_id).strip(), safe="")
        return scoped_works(
            self,
            f"members/{member_id}/works",
            lambda: WorksResource(self._client, path=f"members/{member_id}/works"),
        )
