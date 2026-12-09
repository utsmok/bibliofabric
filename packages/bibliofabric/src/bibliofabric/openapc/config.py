"""Settings for the OpenAPC release client.

Loaded from environment variables prefixed with ``OPENAPC_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.zenodo import ZenodoSettings

#: The concept record of the OpenAPC release family on Zenodo
#: (``10.5281/zenodo.6883472``); every version record of the family
#: carries it as ``conceptrecid``.
DEFAULT_CONCEPT_ID = 6883472


class OpenapcSettings(ZenodoSettings):
    """Settings for the OpenAPC release client.

    The releases are served by Zenodo, so the settings extend
    :class:`bibliofabric.zenodo.ZenodoSettings`: the transport defaults
    (2 requests per second, concurrency 5, and a ``search`` class at one
    request every 2 seconds) and the optional API token carry over, read
    from ``OPENAPC_``-prefixed environment variables. The one
    OpenAPC-specific field is the concept record id of the release family.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENAPC_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    concept_id: int = Field(default=DEFAULT_CONCEPT_ID, gt=0)
    """Zenodo concept record id of the OpenAPC release family."""


__all__ = ["DEFAULT_CONCEPT_ID", "OpenapcSettings"]
