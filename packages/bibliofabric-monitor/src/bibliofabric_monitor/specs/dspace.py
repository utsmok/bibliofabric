"""The DSpace 7 conformance battery and targeted probes.

The battery runs against MIT's public DSpace 7 installation
(``https://dspace.mit.edu/server/api``), which requires no credentials for
public item and bitstream reads. The client wraps single-item lookups
(``pid/find`` and ``core/items/{uuid}``) and HAL bundle/bitstream listings
rather than catalog search, so P1 to P4 are marked not applicable and the
battery exercises P5 (nonexistent UUID) and P6 (ordinary 200). Errors
arrive with HTTP statuses, so the convention is HTTP_STATUS. Repository
metadata carries mixed licenses, so body excerpts stay off.
"""

from collections.abc import Mapping

from bibliofabric.dspace import DspaceClient, DspaceSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

#: Public DSpace 7 installation used for contract monitoring.
INSTALLATION_URL = "https://dspace.mit.edu"
API_BASE_URL = f"{INSTALLATION_URL}/server/api"
ITEMS_URL = f"{API_BASE_URL}/core/items"
PID_FIND_URL = f"{API_BASE_URL}/pid/find"

#: Known MIT item handle and its resolved UUID (verified live 2026-12-29).
EXAMPLE_HANDLE = "hdl:1721.1/179826"
EXAMPLE_ITEM_UUID = "1bc875f2-9484-42aa-8bf3-6b9988dfb295"

#: Syntactically valid UUID that does not exist on the installation.
MISSING_ITEM_UUID = "00000000-0000-0000-0000-000000000000"
#: Syntactically valid handle that does not exist on the installation.
MISSING_HANDLE = "hdl:1/000000000"

HTTP_OK = 200
HTTP_FOUND = 302
HTTP_NOT_FOUND = 404
HTTP_METHOD_NOT_ALLOWED = 405


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _count(response: RecordedResponse) -> int | None:
    body = _json(response)
    if not isinstance(body, dict):
        return None
    page = body.get("page")
    if isinstance(page, dict) and isinstance(page.get("totalElements"), int):
        return page["totalElements"]
    if body.get("uuid") is not None:
        return 1
    return None


def _ids(response: RecordedResponse) -> list[str]:
    body = _json(response)
    if not isinstance(body, dict):
        return []
    embedded = body.get("_embedded")
    if isinstance(embedded, dict):
        values: list[str] = []
        for entries in embedded.values():
            if isinstance(entries, list):
                values.extend(
                    str(entry["uuid"])
                    for entry in entries
                    if isinstance(entry, dict) and entry.get("uuid") is not None
                )
        if values:
            return values
    if body.get("uuid") is not None:
        return [str(body["uuid"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; there is no in-body error convention."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    body = _json(response)
    if isinstance(body, dict):
        page = body.get("page")
        if isinstance(page, dict) and isinstance(page.get("size"), int):
            return page["size"]
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    body = _json(response)
    if isinstance(body, dict):
        links = body.get("_links")
        if isinstance(links, dict):
            return links.get("next") is not None
    return False


def _client(credentials: Mapping[str, str]) -> DspaceClient:
    """Build a DspaceClient targeting MIT's public DSpace 7 installation."""
    return DspaceClient(
        DspaceSettings(_env_file=None, base_url=INSTALLATION_URL),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing item UUID to NotFoundError."""
    async with _client(context.credentials) as client:
        item = await client.items.get(MISSING_ITEM_UUID)
    return ClientObservation(
        count=1,
        ids=[str(item.uuid)] if item.uuid else [],
        note=f"items.get({MISSING_ITEM_UUID!r})",
    )


async def _pid_find_redirect_raw(context: ProbeContext) -> Observation:
    """Bare probe of the 302 redirect on pid/find."""
    outcome = await context.client.send(
        "dspace.pid-find-redirect.raw",
        Req(url=PID_FIND_URL, params={"id": EXAMPLE_HANDLE}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    location = outcome.response.headers.get("location")
    if status not in (HTTP_OK, HTTP_FOUND):
        return Observation(
            reproduced=None,
            details={"status": status, "location": location},
        )
    reproduced = status == HTTP_FOUND and bool(location and "/core/items/" in location)
    return Observation(
        reproduced=reproduced,
        details={"status": status, "location": location},
    )


async def _pid_find_redirect_client(context: ProbeContext) -> ClientObservation:
    """The client follows the pid/find redirect and returns the resolved item."""
    async with _client(context.credentials) as client:
        item = await client.items.find(EXAMPLE_HANDLE)
    return ClientObservation(
        count=1,
        ids=[str(item.uuid)] if item.uuid else [],
        returned_silent=False,
        note=f"items.find({EXAMPLE_HANDLE!r})",
    )


async def _missing_handle_empty_404_raw(context: ProbeContext) -> Observation:
    """Bare probe of the empty-body 404 on an unknown handle."""
    outcome = await context.client.send(
        "dspace.missing-handle-empty-404.raw",
        Req(url=PID_FIND_URL, params={"id": MISSING_HANDLE}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    body_size = len(outcome.response.body)
    if status_unobserved(status) or status == HTTP_METHOD_NOT_ALLOWED:
        return Observation(
            reproduced=None,
            details={"status": status, "size": body_size},
        )
    return Observation(
        reproduced=status == HTTP_NOT_FOUND and body_size == 0,
        details={"status": status, "size": body_size},
    )


async def _missing_handle_empty_404_client(context: ProbeContext) -> ClientObservation:
    """The client maps the empty-body 404 from pid/find to NotFoundError."""
    async with _client(context.credentials) as client:
        item = await client.items.find(MISSING_HANDLE)
    return ClientObservation(
        count=1,
        ids=[str(item.uuid)] if item.uuid else [],
        note=f"items.find({MISSING_HANDLE!r})",
    )


BATTERY = ApiBattery(
    api="dspace",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # MIT sits behind AWS WAF, which answers some networks with a CAPTCHA
    # (HTTP 405) on every request; those runs are inconclusive.
    min_interval=1.0,
    license_allows_excerpt=False,
    follow_redirects=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=f"{ITEMS_URL}/{EXAMPLE_ITEM_UUID}"),
            na_reason="The Dspace client wraps item lookup and HAL bundle/bitstream "
            "listings only; it exposes no filtered search route.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=f"{ITEMS_URL}/{EXAMPLE_ITEM_UUID}"),
            na_reason="The Dspace client exposes no filtered search route whose "
            "filter key can be misspelled.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=f"{ITEMS_URL}/{EXAMPLE_ITEM_UUID}/bundles"),
            na_reason="The Dspace client walks HAL listings with server-chosen "
            "page sizes and exposes no catalog search route with a large total.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=f"{ITEMS_URL}/{EXAMPLE_ITEM_UUID}/bundles"),
            na_reason="The Dspace client follows _links.next on small per-item "
            "HAL listings and has no deep offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{ITEMS_URL}/{MISSING_ITEM_UUID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid UUID that does not exist; upstream answers "
            "HTTP 404 with a JSON error body and the client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=f"{ITEMS_URL}/{EXAMPLE_ITEM_UUID}"),
            notes="Descriptive: quota headers on an ordinary 200 item read.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="dspace.pid-find-redirect",
        api="dspace",
        description="pid/find answers HTTP 302 with an absolute Location header "
        "pointing at /core/items/{uuid} instead of returning the item directly.",
        expected_upstream_defect=(
            "Callers that do not follow redirects receive an empty 302 body "
            "instead of the item JSON."
        ),
        raw=_pid_find_redirect_raw,
        client=_pid_find_redirect_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="dspace.missing-handle-empty-404",
        api="dspace",
        description="pid/find answers HTTP 404 with an empty body and no "
        "content-type for an unknown handle, unlike core/items/{uuid} which "
        "answers a JSON 404 body.",
        expected_upstream_defect=(
            "JSON parsers that unconditionally decode 404 bodies fail on "
            "pid/find's empty 404 response."
        ),
        raw=_missing_handle_empty_404_raw,
        client=_missing_handle_empty_404_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]
