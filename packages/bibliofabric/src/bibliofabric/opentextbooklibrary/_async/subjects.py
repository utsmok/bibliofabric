"""Client for the Open Textbook Library subject routes."""

from bibliofabric import unsupported_operation

from ..dialect import SUBJECTS_DIALECT
from ..models import Subject
from .resources import OpenTextbookLibraryResource


class SubjectsResource(OpenTextbookLibraryResource[Subject]):
    """Client for the ``/subjects.json`` route.

    The route serves all twelve top-level subjects, each with its children
    nested, in one response. ``search()`` and ``iterate()`` therefore cover
    the full list without paging. The API has no route that returns one
    subject; the route below ``/subjects/{id}.json`` returns that subject's
    textbooks, which lives on ``client.textbooks.by_subject``.
    """

    path = "subjects"
    model = Subject
    dialect = SUBJECTS_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="client.textbooks.by_subject(id)")
    count = unsupported_operation(
        "count", use="len() on the Page of search(); every subject arrives at once"
    )
    batch_get = unsupported_operation("batch_get")


__all__ = ["SubjectsResource"]
