"""Clients for the INSPIRE collections without extra routes.

Each collection searches and fetches like the rest of the API; the classes
exist so that every collection is a named resource with its own record model.
"""

from ..models import (
    ConferenceRecord,
    DataRecord,
    ExperimentRecord,
    InstitutionRecord,
    JobRecord,
    JournalRecord,
    SeminarRecord,
)
from .resources import InspireHepResource


class InstitutionsResource(InspireHepResource[InstitutionRecord]):
    """Client for the ``/institutions`` collection."""

    path = "institutions"
    model = InstitutionRecord


class JournalsResource(InspireHepResource[JournalRecord]):
    """Client for the ``/journals`` collection."""

    path = "journals"
    model = JournalRecord


class JobsResource(InspireHepResource[JobRecord]):
    """Client for the ``/jobs`` collection."""

    path = "jobs"
    model = JobRecord


class SeminarsResource(InspireHepResource[SeminarRecord]):
    """Client for the ``/seminars`` collection.

    The collection accepts the ``start_date=upcoming`` filter through a plain
    ``filters`` mapping, and sorts with ``dateasc`` and ``datedesc``.
    """

    path = "seminars"
    model = SeminarRecord


class ConferencesResource(InspireHepResource[ConferenceRecord]):
    """Client for the ``/conferences`` collection.

    The collection sorts with ``dateasc`` and ``datedesc``.
    """

    path = "conferences"
    model = ConferenceRecord


class ExperimentsResource(InspireHepResource[ExperimentRecord]):
    """Client for the ``/experiments`` collection."""

    path = "experiments"
    model = ExperimentRecord


class DataResource(InspireHepResource[DataRecord]):
    """Client for the ``/data`` collection (HEPData and similar)."""

    path = "data"
    model = DataRecord


__all__ = [
    "ConferencesResource",
    "DataResource",
    "ExperimentsResource",
    "InstitutionsResource",
    "JobsResource",
    "JournalsResource",
    "SeminarsResource",
]
