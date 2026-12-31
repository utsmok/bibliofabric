"""The Science Data Bank (scidb.cn) conformance battery.

Science Data Bank serves file-tree listings via anonymous POST requests to
``https://www.scidb.cn/api/gin-sdb-filetree/public/file/childrenFileListByPath``.
Responses arrive with HTTP 200 and an application status ``code`` (20000 for
success), so the convention is AD_HOC_BODY. A nonexistent dataset answers
``code: 20000`` with ``data: []``, which the client turns into
``NotFoundError`` when ``version=None``. Body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.sciencedatabank import (
    ScienceDataBankClient,
    ScienceDataBankSettings,
)
from bibliofabric.sciencedatabank.dialect import (
    DEFAULT_BASE_URL,
    LISTING_PATH,
    SUCCESS_CODE,
)
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)
from bibliofabric_monitor.transport import RecordedResponse

LISTING_URL = f"{DEFAULT_BASE_URL}{LISTING_PATH}"

#: Verified public dataset id on scidb.cn.
EXAMPLE_DATASET_ID = "eb551586f6154b4f9968eb4a6ad97dac"
#: Syntactically valid hex dataset id that does not exist.
MISSING_DATASET_ID = "00000000000000000000000000000000"


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    data = _body(response).get("data")
    if isinstance(data, list):
        return len(data)
    return None


def _ids(response: RecordedResponse) -> list[str]:
    data = _body(response).get("data")
    if not isinstance(data, list):
        return []
    return [
        str(entry["id"])
        for entry in data
        if isinstance(entry, dict) and entry.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    code = body.get("code")
    if isinstance(code, int) and code != SUCCESS_CODE:
        return str(body.get("messageEn") or body.get("message") or f"code={code}")
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _listing_body(
    *,
    dataset_id: str = EXAMPLE_DATASET_ID,
    path: str = "/V1",
    last_index: int = 0,
    page_size: int = 10,
) -> dict[str, Any]:
    return {
        "dataSetId": dataset_id,
        # The listing rejects a body without "version" with code 10002
        # (measured 2026-12-31); the path names the same version.
        "version": "V1",
        "path": path,
        "lastIndex": last_index,
        "pageSize": page_size,
    }


def _client(credentials: Mapping[str, str]) -> ScienceDataBankClient:
    return ScienceDataBankClient(
        ScienceDataBankSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        entries = await client.datasets.files(MISSING_DATASET_ID)
    return ClientObservation(
        count=len(entries),
        ids=[str(entry.id) for entry in entries[:10] if entry.id is not None],
        note=f"datasets.files({MISSING_DATASET_ID!r})",
    )


BATTERY = ApiBattery(
    api="sciencedatabank",
    error_convention=ErrorConvention.AD_HOC_BODY,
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
                url=LISTING_URL,
                method="POST",
                json=_listing_body(),
            ),
            na_reason="The ScienceDataBank client wraps per-dataset file-tree "
            "listings only and exposes no filtered search route.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=LISTING_URL,
                method="POST",
                json=_listing_body(),
            ),
            na_reason="The ScienceDataBank client exposes no filtered search route "
            "whose filter key can be misspelled.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=LISTING_URL,
                method="POST",
                json=_listing_body(),
            ),
            na_reason="Per-dataset file listings are small and there is no catalog "
            "search route whose total exceeds a 10x page-size probe.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=LISTING_URL,
                method="POST",
                json=_listing_body(),
            ),
            na_reason="Per-dataset file listings have no deep offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=LISTING_URL,
                method="POST",
                json=_listing_body(dataset_id=MISSING_DATASET_ID),
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent dataSetId; upstream answers code 20000 with empty data "
            "and the client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=LISTING_URL,
                method="POST",
                json=_listing_body(page_size=1),
            ),
            notes="Descriptive: quota headers on an ordinary 200 file-tree listing POST.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
