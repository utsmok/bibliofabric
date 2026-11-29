"""Client for the OpenAlex funders endpoint."""

from ..models import Funder
from .dialect import OpenAlexResource


class FundersResource(OpenAlexResource[Funder]):
    """Client for the ``/funders`` endpoint."""

    path = "funders"
    model = Funder
