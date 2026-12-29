"""Resource clients of the Internet Archive Scholar client."""

from .containers import ContainersResource
from .creators import CreatorsResource
from .files import FilesResource
from .releases import ReleasesResource
from .works import WorksResource

__all__ = [
    "ContainersResource",
    "CreatorsResource",
    "FilesResource",
    "ReleasesResource",
    "WorksResource",
]
