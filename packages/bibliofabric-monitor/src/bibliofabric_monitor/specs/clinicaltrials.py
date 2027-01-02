"""The ClinicalTrials.gov battery and targeted probes.

The v2 API signals errors with HTTP statuses (400 with a JSON error body
for an invalid enum value, 404 for a missing NCT id), so the convention
is HTTP_STATUS and ``native_error`` always reports None. Answers carry
``totalCount`` for queries, the applied ``pageSize``, and a
``nextPageToken``; in CSV format the paging token and the total move into
the ``x-next-page-token`` and ``x-total-count`` headers. Every battery
request adds ``fields=NCTId`` so bodies stay small. The metadata is not
CC0, so body excerpts stay off.
"""

from collections.abc import Mapping

from bibliofabric.clinicaltrials import ClinicalTrialsClient
from bibliofabric.clinicaltrials.config import ClinicalTrialsSettings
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

#: HTTP status the battery treats as success.
HTTP_OK = 200
#: The id query matches exactly one study.
EXACTLY_ONE = 1

BASE_URL = "https://clinicaltrials.gov/api/v2"
STUDIES = f"{BASE_URL}/studies"

DOCUMENTED_PAGE_SIZE_MAX = 1000
#: One query can reach any page; the api has no total window.
WINDOW = None

#: The all-sections filter value the API answers with the count field.
FILTER_FIELDS = "NCTId"

#: A real study id (checked live 2026-12-06).
REAL_NCT_ID = "NCT03881761"
#: A well-formed NCT id that is not registered (checked live 2026-12-06).
MISSING_NCT_ID = "NCT99999999"

#: A query whose total comfortably exceeds one page (146662 live).
BROAD_QUERY = "cancer"


def _count(response: RecordedResponse) -> int | None:
    body = response.json()
    value = body.get("totalCount")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    studies = response.json().get("studies", [])
    return [
        str(
            study.get("protocolSection", {})
            .get("identificationModule", {})
            .get("nctId")
        )
        for study in studies
        if isinstance(study, dict)
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; the 400 body is a plain message."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = response.json().get("pageSize")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return "nextPageToken" in response.json()


def _client(credentials: Mapping[str, str]) -> ClinicalTrialsClient:
    return ClinicalTrialsClient(ClinicalTrialsSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        study = await client.studies.get(MISSING_NCT_ID)
    nct_id = None
    if study.protocol_section and study.protocol_section.identification_module:
        nct_id = study.protocol_section.identification_module.nct_id
    return ClientObservation(
        count=1,
        ids=[str(nct_id)],
        note=f"studies.get({MISSING_NCT_ID!r})",
    )


async def _empty_page_token_raw(context: ProbeContext) -> Observation:
    """Walk a broad query recording empty studies arrays with a live token."""
    pages: list[dict] = []
    token: str | None = None
    reproduced = False
    for page_number in range(4):
        params = {
            "query.term": BROAD_QUERY,
            "pageSize": "1000",
            "fields": FILTER_FIELDS,
            "countTotal": "true",
        }
        if token:
            params["pageToken"] = token
        outcome = await context.client.send(
            f"clinicaltrials.empty-page-token.raw-page{page_number}",
            Req(url=STUDIES, params=params),
        )
        if outcome.response is None or outcome.response.status_code != HTTP_OK:
            break
        body = outcome.response.json()
        token = body.get("nextPageToken")
        studies = body.get("studies", [])
        empty_with_token = not studies and bool(token)
        pages.append(
            {
                "page": page_number + 1,
                "studies": len(studies),
                "has_next_page_token": bool(token),
                "empty_with_token": empty_with_token,
            }
        )
        reproduced = reproduced or empty_with_token
        if not token:
            break
    return Observation(
        reproduced=reproduced,
        details={
            "pages": pages,
            "note": "a negative walk is inconclusive for this intermittent quirk",
        },
    )


async def _id_filter_ignored_raw(context: ProbeContext) -> Observation:
    """query.term with an NCT id: filter.overallStatus changes nothing."""
    plain = await context.client.send(
        "clinicaltrials.id-filter-ignored.raw-plain",
        Req(url=STUDIES, params={"query.term": REAL_NCT_ID, "fields": FILTER_FIELDS}),
    )
    filtered = await context.client.send(
        "clinicaltrials.id-filter-ignored.raw-filtered",
        Req(
            url=STUDIES,
            params={
                "query.term": REAL_NCT_ID,
                "filter.overallStatus": "RECRUITING",
                "fields": FILTER_FIELDS,
            },
        ),
    )
    if plain.response is None or filtered.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    ids_plain = _ids(plain.response)
    ids_filtered = _ids(filtered.response)
    return Observation(
        reproduced=(
            plain.response.status_code == HTTP_OK
            and filtered.response.status_code == HTTP_OK
            and len(ids_plain) == EXACTLY_ONE
            and ids_filtered == ids_plain
        ),
        details={
            "status_plain": plain.response.status_code,
            "count_plain": _count(plain.response),
            "ids_plain_count": len(ids_plain),
            "status_filtered": filtered.response.status_code,
            "count_filtered": _count(filtered.response),
            "ids_filtered_count": len(ids_filtered),
            "ids_equal": ids_filtered == ids_plain,
        },
    )


async def _id_filter_ignored_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.studies.search(
            query=REAL_NCT_ID,
            filters={"filter.overallStatus": "RECRUITING"},
            select=[FILTER_FIELDS],
        )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=len(page.results) == EXACTLY_ONE,
        ids=[
            str(
                study.protocol_section.identification_module.nct_id
                if study.protocol_section
                and study.protocol_section.identification_module
                else None
            )
            for study in page.results[:5]
        ],
        note="studies.search(query=NCT id, filters=overallStatus RECRUITING)",
    )


async def _csv_header_paging_raw(context: ProbeContext) -> Observation:
    """CSV answers: token and total only in headers, never in the body."""
    outcome = await context.client.send(
        "clinicaltrials.csv-header-paging.raw",
        Req(
            url=STUDIES,
            params={
                "format": "csv",
                "pageSize": "10",
                "query.term": BROAD_QUERY,
            },
        ),
    )
    if outcome.response is None or outcome.response.status_code != HTTP_OK:
        status = outcome.response.status_code if outcome.response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    response = outcome.response
    token = response.headers.get("x-next-page-token")
    total = response.headers.get("x-total-count")
    body_head = response.text()[:400]
    token_in_body = token in response.text() if token else False
    reproduced = bool(token) and not token_in_body
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "x_next_page_token_present": bool(token),
            "x_total_count": total,
            "token_in_body": token_in_body,
            "body_head": body_head[:120],
        },
    )


BATTERY = ApiBattery(
    api="clinicaltrials",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=STUDIES,
                params={
                    "query.term": BROAD_QUERY,
                    "filter.overallStatus": "notastatus",
                    "fields": FILTER_FIELDS,
                    "countTotal": "true",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=STUDIES,
                    params={
                        "query.term": BROAD_QUERY,
                        "fields": FILTER_FIELDS,
                        "pageSize": "1",
                        "countTotal": "true",
                    },
                )
            },
            notes="Invalid value for the typed enum filter overallStatus; "
            "live check answered 400 with a JSON error body naming the valid "
            "values.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=STUDIES,
                params={
                    "query.term": BROAD_QUERY,
                    "pageSzie": "10",
                    "fields": FILTER_FIELDS,
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=STUDIES,
                    params={"query.term": BROAD_QUERY, "fields": FILTER_FIELDS},
                ),
                "filtered": Req(
                    url=STUDIES,
                    params={
                        "query.term": BROAD_QUERY,
                        "pageSize": "10",
                        "fields": FILTER_FIELDS,
                        "countTotal": "true",
                    },
                ),
            },
            notes="Typo of the pageSize key on the broad cancer query.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=STUDIES,
                params={
                    "query.term": BROAD_QUERY,
                    "pageSize": "10000",
                    "fields": FILTER_FIELDS,
                    "countTotal": "true",
                },
            ),
            requested_size=10000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            notes="Ten times the 1000-record page-size maximum on the broad "
            "cancer query whose total (146662) exceeds the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=STUDIES, params={"query.term": BROAD_QUERY}),
            na_reason="No paging window exists: page walking is unbounded and "
            "the API documents no total cap, so there is no window edge to "
            "page past.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{STUDIES}/{MISSING_NCT_ID}"),
            client_call=_p5_client,
            notes="Well-formed NCT id that is not registered on the study "
            "route; live check answered 404 with the message 'NCT number "
            "NCT99999999 not found', so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=STUDIES,
                params={
                    "query.term": BROAD_QUERY,
                    "fields": FILTER_FIELDS,
                    "pageSize": "1",
                },
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="clinicaltrials.empty-page-token",
        api="clinicaltrials",
        item_ids=["clinicaltrials-03"],
        description=(
            "A page may hold an empty studies array while the walk continues "
            "on nextPageToken, so a walker that stops at the first empty page "
            "loses the remainder. The quirk is intermittent, so a clean walk "
            "is inconclusive rather than a refutation."
        ),
        expected_upstream_defect=(
            "Using emptiness as the end-of-walk signal silently truncates a study set."
        ),
        raw=_empty_page_token_raw,
        client=None,
        expected_client_outcome=None,
        repeats=3,
    ),
    TargetedProbe(
        probe_id="clinicaltrials.id-filter-ignored",
        api="clinicaltrials",
        item_ids=["clinicaltrials-06"],
        description=(
            "When every query parameter holds only NCT ids, filter.* "
            "parameters are silently ignored: the id-only query and the same "
            "query with filter.overallStatus=rec answer the identical result "
            "set. The client avoids this: it sends the ids as filter.ids when "
            "the request also has filters."
        ),
        expected_upstream_defect=(
            "An id-only lookup silently drops its filters and answers the "
            "unfiltered id set; nothing in the response signals the drop."
        ),
        raw=_id_filter_ignored_raw,
        client=_id_filter_ignored_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="clinicaltrials.csv-header-paging",
        api="clinicaltrials",
        item_ids=["clinicaltrials-07"],
        description=(
            "In CSV format the paging token travels only in the "
            "x-next-page-token header and the total in x-total-count; the "
            "body carries neither, so a body-only reader stops after one "
            "page."
        ),
        expected_upstream_defect=(
            "A body-only consumer stores one page as the whole answer because "
            "the paging state moved out of the body into headers."
        ),
        raw=_csv_header_paging_raw,
        client=None,
        expected_client_outcome=None,
    ),
]
