"""The Software Heritage conformance battery and targeted probes.

The battery runs on the origin search (``/api/1/origin/search/``), the route
a harvest uses. The API reports errors by plain HTTP statuses, so the
battery uses HTTP_STATUS. The anonymous limit is 120 requests per hour, so
this battery and its targeted probe stay under 20 requests in total.
"""

from collections.abc import Mapping
from urllib.parse import quote

from bibliofabric.paging import Page
from bibliofabric.softwareheritage import (
    OriginSummary,
    Snapshot,
    SoftwareHeritageClient,
    SoftwareHeritageSettings,
)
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
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://archive.softwareheritage.org/api/1"
ORIGIN_SEARCH = f"{BASE_URL}/origin/search/github.com/"

#: The web API documents limit up to 1000 on the origin search.
DOCUMENTED_PER_PAGE_MAX = 1000

#: Origin URL that does not exist (checked live).
MISSING_ORIGIN = "https://nonexistent-g3.example.invalid/no-such-repo.git"

#: A large origin whose snapshot has more branches than one page holds.
BIG_ORIGIN = "https://github.com/torvalds/linux"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _origins(response: RecordedResponse) -> list[dict]:
    body = response.json()
    return (
        [item for item in body if isinstance(item, dict)]
        if isinstance(body, list)
        else []
    )


def _count(response: RecordedResponse) -> int | None:
    """The search route reports the total in the X-Total-Count header."""
    header = response.headers.get("x-total-count")
    if header is not None:
        try:
            return int(header)
        except ValueError:
            pass
    return len(_origins(response))


def _ids(response: RecordedResponse) -> list[str]:
    return [str(item.get("url")) for item in _origins(response) if item.get("url")]


def _native_error(response: RecordedResponse) -> None:
    """Software Heritage reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return 'rel="next"' in response.text()


def _client(credentials: Mapping[str, str]) -> SoftwareHeritageClient:
    """Build a SoftwareHeritageClient from the host credentials (none needed)."""
    return SoftwareHeritageClient(SoftwareHeritageSettings(_env_file=None))


async def _page_observation(note: str, page: Page[OriginSummary]) -> ClientObservation:
    ids = [str(origin.url) for origin in page.results]
    total = page.total
    return ClientObservation(
        count=total if isinstance(total, int) else len(ids), ids=ids, note=note
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    """The client maps the 404 of a missing origin to NotFoundError."""
    async with _client(context.credentials) as client:
        origin = await client.origins.get(MISSING_ORIGIN)
    return ClientObservation(
        count=1, ids=[str(origin.url)], note="origins.get(missing)"
    )


async def _snapshot_branch_pages_raw(context: ProbeContext) -> Observation:
    """Bare probe of snapshot branch pages behind the Link header (swh-09)."""
    visit = await context.client.send(
        "softwareheritage.snapshot-branch-pages.visit",
        Req(url=f"{BASE_URL}/origin/{quote(BIG_ORIGIN, safe='')}/visit/latest/"),
    )
    if visit.response is None or visit.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "problem": "visit_unavailable",
                "status": visit.response.status_code if visit.response else None,
            },
        )
    snapshot_id = visit.response.json().get("snapshot")
    if not snapshot_id:
        return Observation(reproduced=None, details={"problem": "no_snapshot"})
    page_one = await context.client.send(
        "softwareheritage.snapshot-branch-pages.page1",
        Req(url=f"{BASE_URL}/snapshot/{snapshot_id}/"),
    )
    if page_one.response is None or page_one.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "problem": "snapshot_unavailable",
                "status": page_one.response.status_code if page_one.response else None,
            },
        )
    branches = page_one.response.json().get("branches", {})
    if not isinstance(branches, dict) or not branches:
        return Observation(reproduced=None, details={"problem": "no_branches"})
    link = page_one.response.headers.get("link", "")
    if 'rel="next"' not in link:
        return Observation(
            reproduced=False,
            details={"count": len(branches), "link": None},
        )
    next_url = str(link).split("<", 1)[1].split(">", 1)[0]
    page_two = await context.client.send(
        "softwareheritage.snapshot-branch-pages.page2", Req(url=next_url)
    )
    if page_two.response is None or page_two.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={
                "count": len(branches),
                "link": link,
                "status_page2": page_two.response.status_code
                if page_two.response
                else None,
            },
        )
    more = page_two.response.json().get("branches", {})
    more = more if isinstance(more, dict) else {}
    new_names = len(set(more) - set(branches))
    reproduced = new_names > 0
    return Observation(
        reproduced=reproduced,
        details={"count": len(branches), "new_on_page2": new_names, "link": link},
    )


async def _snapshot_branch_pages_client(context: ProbeContext) -> ClientObservation:
    """origins.visit_latest plus snapshots.get() return the first branch page."""
    async with _client(context.credentials) as client:
        visit = await client.origins.visit_latest(BIG_ORIGIN)
        snapshot_id = getattr(visit, "snapshot", None) or BIG_ORIGIN
        snapshot: Snapshot = await client.snapshots.get(snapshot_id)
    return ClientObservation(
        count=len(snapshot.branches),
        ids=[str(name) for name in list(snapshot.branches)[:20]],
        note="visit_latest + snapshots.get(); first page plus next_branch",
    )


BATTERY = ApiBattery(
    api="softwareheritage",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # The archive admits 120 anonymous requests per hour; this battery and
    # the targeted probe together stay far below that.
    min_interval=1.0,
    # The web API terms state no CC0 dedication for the archive metadata.
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=ORIGIN_SEARCH, params={"with_visit": "notabool", "limit": "1"}
            ),
            baselines={"unfiltered": Req(url=ORIGIN_SEARCH, params={"limit": "1"})},
            client_call=None,
            notes="Invalid boolean value for the typed with_visit filter; the client would reject the value.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=ORIGIN_SEARCH,
                params={"with_vist": "true", "limit": "1"},
            ),
            baselines={
                "unfiltered": Req(url=ORIGIN_SEARCH, params={"limit": "1"}),
                "filtered": Req(
                    url=ORIGIN_SEARCH, params={"with_visit": "true", "limit": "1"}
                ),
            },
            client_call=None,
            notes="Misspelled with_visit key; unknown query params change nothing here.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=ORIGIN_SEARCH, params={"limit": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_PER_PAGE_MAX,
            client_call=None,
            notes="limit=10000 is 10x the documented cap of 1000; the client guards page_size before sending.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=ORIGIN_SEARCH),
            na_reason="Cursor-only Link-header paging; there is no offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{BASE_URL}/origin/{quote(MISSING_ORIGIN, safe='')}/get/"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Well-formed origin URL that does not exist (checked live).",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=ORIGIN_SEARCH, params={"limit": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="softwareheritage.snapshot-branch-pages",
        api="softwareheritage",
        item_ids=["softwareheritage-09"],
        description="A snapshot body lists one page of branches and points to the next with a Link header.",
        expected_upstream_defect=(
            "Branches beyond the first page are unreachable without walking "
            "the Link header; a consumer storing the first answer keeps a "
            "partial branch set with no in-body signal."
        ),
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        raw=_snapshot_branch_pages_raw,
        client=_snapshot_branch_pages_client,
    ),
]
