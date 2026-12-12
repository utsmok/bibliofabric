"""Settings for the Wanfang Data client.

Loaded from environment variables prefixed with ``WANFANG_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings


class WanfangSettings(BaseApiSettings):
    """Wanfang-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`.

    The AppKey comes from the Wanfang open platform
    (`https://ai.wfdata.com`): log in, subscribe to the API, and read the
    key from "我的订阅". Set it as ``WANFANG_API_KEY`` or pass
    ``api_key=`` to the client.
    """

    model_config = SettingsConfigDict(
        env_prefix="WANFANG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_key: SecretStr | None = Field(default=None, repr=False)
    """The AppKey of your subscription; sent as the ``X-App-Key`` header."""


__all__ = ["WanfangSettings"]
