"""The PubMed Central (PMC) ID Converter conformance battery.

The battery targets the public PMC ID Converter at
``https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/`` without
credentials. The converter looks up up to 200 comma-separated IDs per call
and has no search or paging routes. Errors arrive inside HTTP 200 JSON bodies
(``status: error`` or per-record ``errmsg``), so the convention is
AD_HOC_BODY. Body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.pmc import PmcClient, PmcSettings
from bibliofabric.pmc.dialect import DEFAULT_IDCONV_BASE_URL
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

IDCONV_URL = f"{DEFAULT_IDCONV_BASE_URL}/"

#: Known PMC article ID.
EXAMPLE_PMCID = "PMC1817752"
#: Syntactically valid PMCID that does not exist.
MISSING_PMCID = "PMC9999999999"


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    records = body.get("records")
    if not isinstance(records, list):
        return None
    valid = [rec for rec in records if isinstance(rec, dict) and not rec.get("errmsg")]
    return len(valid)


def _ids(response: RecordedResponse) -> list[str]:
    records = _body(response).get("records")
    if not isinstance(records, list):
        return []
    return [
        str(rec["pmcid"])
        for rec in records
        if isinstance(rec, dict) and rec.get("pmcid") and not rec.get("errmsg")
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    if body.get("status") == "error":
        errors = body.get("errors")
        if isinstance(errors, list) and errors:
            return "; ".join(str(e) for e in errors)
        return str(body.get("message") or "status=error")
    records = body.get("records")
    if isinstance(records, list) and records:
        errmsgs = [
            str(rec["errmsg"])
            for rec in records
            if isinstance(rec, dict) and rec.get("errmsg")
        ]
        if errmsgs and len(errmsgs) == len(records):
            return "; ".join(errmsgs)
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> PmcClient:
    return PmcClient(
        PmcSettings(_env_file=None, email=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        article = await client.articles.get(MISSING_PMCID)
    return ClientObservation(
        count=1,
        ids=[str(article.pmcid)] if article.pmcid is not None else [],
        note=f"articles.get({MISSING_PMCID!r})",
    )


BATTERY = ApiBattery(
    api="pmc",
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
                url=IDCONV_URL,
                params={
                    "ids": EXAMPLE_PMCID,
                    "idtype": "notatype",
                    "format": "json",
                    "tool": "bibliofabric",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=IDCONV_URL,
                    params={
                        "ids": EXAMPLE_PMCID,
                        "idtype": "pmcid",
                        "format": "json",
                        "tool": "bibliofabric",
                    },
                )
            },
            notes="Invalid idtype enum value on PMC ID Converter.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=IDCONV_URL,
                params={
                    "ids": EXAMPLE_PMCID,
                    "idtyp": "pmcid",
                    "format": "json",
                    "tool": "bibliofabric",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=IDCONV_URL,
                    params={
                        "ids": EXAMPLE_PMCID,
                        "idtype": "pmcid",
                        "format": "json",
                        "tool": "bibliofabric",
                    },
                )
            },
            notes="Misspelled query parameter idtyp instead of idtype.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=IDCONV_URL,
                params={"ids": EXAMPLE_PMCID, "format": "json", "tool": "bibliofabric"},
            ),
            na_reason="PMC ID Converter takes an explicit comma-separated id list "
            "(max 200) and has no page-size parameter.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=IDCONV_URL,
                params={"ids": EXAMPLE_PMCID, "format": "json", "tool": "bibliofabric"},
            ),
            na_reason="PMC ID Converter has no paging or offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=IDCONV_URL,
                params={
                    "ids": MISSING_PMCID,
                    "idtype": "pmcid",
                    "format": "json",
                    "tool": "bibliofabric",
                },
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent PMCID; converter answers HTTP 200 with errmsg and "
            "the client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=IDCONV_URL,
                params={
                    "ids": EXAMPLE_PMCID,
                    "idtype": "pmcid",
                    "format": "json",
                    "tool": "bibliofabric",
                },
            ),
            notes="Descriptive: quota headers on an ordinary 200 ID Converter lookup.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
