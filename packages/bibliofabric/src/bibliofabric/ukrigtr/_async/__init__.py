"""Async Gateway to Research resource clients; the sync twins are generated."""

from .client import UkriGtrClient
from .configs import ConfigsResource
from .funds import FundsResource
from .organisations import OrganisationsResource
from .outcomes import OutcomesResource, OutcomeTypeResource
from .persons import PersonsResource
from .projects import ProjectsResource

__all__ = [
    "ConfigsResource",
    "FundsResource",
    "OrganisationsResource",
    "OutcomeTypeResource",
    "OutcomesResource",
    "PersonsResource",
    "ProjectsResource",
    "UkriGtrClient",
]
