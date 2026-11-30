"""One entry of the ``/object_ids`` CSV."""

from datetime import datetime

from bibliofabric import SafeStr

from .common import _Record


class ObjectIdEntry(_Record):
    """One ``id,date_modified`` row of an ``/object_ids`` response."""

    id: int
    date_modified: datetime | None = None
    date_text: SafeStr | None = None


__all__ = ["ObjectIdEntry"]
