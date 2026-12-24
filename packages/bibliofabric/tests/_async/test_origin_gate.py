"""Origin gates: how ``shared_pacing`` clients of different sources share one host.

The two client classes stand in for two sources on one host, such as Europe
PMC and OLS on ``www.ebi.ac.uk``. Each test freezes the pacing clock, as the
limiter tests do, so the time of a send is the slot its client reserved.
"""

import httpx
import pytest

from bibliofabric import AuthStrategy, BaseApiClient, HeaderAuth
from bibliofabric._async import _concurrency

from .conftest import FakeSettings


def freeze_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Freeze the pacing clock. Each requested sleep advances it by its length."""
    now = [0.0]

    async def fake_sleep(seconds: float) -> None:
        now[0] += seconds

    monkeypatch.setattr(_concurrency, "_now", lambda: now[0])
    monkeypatch.setattr(_concurrency, "sleep", fake_sleep)


class _OlsClient(BaseApiClient):
    """Stand-in for a first source on a shared host."""


class _EuropePmcClient(BaseApiClient):
    """Stand-in for a second source on the same host."""


def _client(
    cls: type[BaseApiClient],
    url: str,
    sent: list[float],
    *,
    shared: bool = True,
    rate: float | None = None,
    auth: AuthStrategy | None = None,
) -> BaseApiClient:
    """Build a client on ``url`` that appends the time of each send to ``sent``."""

    def record(_request: httpx.Request) -> httpx.Response:
        sent.append(_concurrency._now())
        return httpx.Response(200, json={})

    return cls(
        base_url=url,
        settings=FakeSettings(
            max_retries=0, shared_pacing=shared, max_requests_per_second=rate
        ),
        auth=auth,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(record)),
    )


def _gaps(sent: list[float]) -> list[float]:
    """Return the seconds between each send and the next one."""
    return [later - earlier for earlier, later in zip(sent, sent[1:], strict=False)]


@pytest.mark.parametrize(
    ("host", "rates"),
    [("slow-first.test", (50.0, 100.0)), ("fast-first.test", (100.0, 50.0))],
)
async def test_two_sources_on_one_host_are_spaced_by_the_slowest_rate(
    monkeypatch, host, rates
):
    freeze_clock(monkeypatch)
    # Whichever client registers the gate first, it ends at the slower 1/50 s.
    sent: list[float] = []
    url = f"https://{host}/api"
    ols = _client(_OlsClient, url, sent, rate=rates[0])
    europepmc = _client(_EuropePmcClient, url, sent, rate=rates[1])
    for _ in range(3):
        await ols.request("GET", "ols")
        await europepmc.request("GET", "europepmc")
    assert _gaps(sent) == pytest.approx([1 / 50] * 5)


async def test_clients_with_different_credentials_get_separate_gates(monkeypatch):
    freeze_clock(monkeypatch)
    sent: list[float] = []
    url = "https://credentials.test/api"
    one = _client(_OlsClient, url, sent, rate=5.0, auth=HeaderAuth("X-Key", "one"))
    two = _client(
        _EuropePmcClient, url, sent, rate=5.0, auth=HeaderAuth("X-Key", "two")
    )
    await one.request("GET", "one")
    await two.request("GET", "two")
    # One gate for both would hold the second send 0.2 s behind the first.
    assert _gaps(sent) == [0.0]


async def test_a_client_without_shared_pacing_ignores_the_gate(monkeypatch):
    freeze_clock(monkeypatch)
    sent: list[float] = []
    url = "https://unshared.test/api"
    paced = _client(_OlsClient, url, sent, rate=5.0)
    alone = _client(_EuropePmcClient, url, sent, shared=False)
    await paced.request("GET", "paced")
    for _ in range(3):
        await alone.request("GET", "alone")
    # Waiting behind the 1/5 s gate would space each send by 0.2 s.
    assert _gaps(sent) == [0.0, 0.0, 0.0]


async def test_an_absolute_url_joins_the_gate_of_that_origin(monkeypatch):
    freeze_clock(monkeypatch)
    sent: list[float] = []
    zenodo = _client(_OlsClient, "https://zenodo.test/api", sent, rate=20.0)
    ror = _client(_EuropePmcClient, "https://ror.test/api", sent)
    await zenodo.request("GET", "depositions")
    for record in (1, 2):
        await ror.request("GET", f"https://zenodo.test/api/depositions/{record}")
    assert _gaps(sent) == pytest.approx([1 / 20] * 2)


def test_clients_of_one_class_with_equal_settings_share_a_limiter():
    url = "https://one-class.test/api"
    first = _client(BaseApiClient, url, [], rate=50.0)
    second = _client(BaseApiClient, url, [], rate=50.0)
    slower = _client(BaseApiClient, url, [], rate=20.0)
    other = _client(BaseApiClient, url, [], rate=50.0, auth=HeaderAuth("X-Key", "key"))
    assert first._limiter is second._limiter
    assert first._origin_gate is second._origin_gate is slower._origin_gate
    assert other._limiter is not first._limiter
    assert other._origin_gate is not first._origin_gate
