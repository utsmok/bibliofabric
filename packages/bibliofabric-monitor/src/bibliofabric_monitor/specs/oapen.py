"""The OAPEN Library OAI-PMH conformance battery.

OAPEN gates its REST API by source IP (datacenter addresses receive HTTP 403),
while its OAI-PMH 2.0 endpoint on the same host answers without credentials.
The battery targets ``https://library.oapen.org/oai/request`` under
``ErrorConvention.OAI_PMH``. OAPEN metadata is CC0, so body excerpts are
allowed.
"""

import xml.etree.ElementTree as ET
from collections.abc import Iterator, Mapping

from bibliofabric.oapen import OapenClient, OapenSettings
from bibliofabric.oapen.dialect import OAPEN_OAI_BASE_URL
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

OAI_URL = OAPEN_OAI_BASE_URL

#: Syntactically valid OAI identifier that does not exist in OAPEN.
MISSING_IDENTIFIER = "oai:library.oapen.org:20.500.12657/999999999"


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _elements(root: ET.Element, name: str) -> Iterator[ET.Element]:
    return (el for el in root.iter() if _local(el.tag) == name)


def _xml_root(response: RecordedResponse) -> ET.Element | None:
    try:
        return ET.fromstring(response.text())
    except ET.ParseError:
        return None


def _count(response: RecordedResponse) -> int | None:
    root = _xml_root(response)
    if root is None:
        return None
    for token in _elements(root, "resumptionToken"):
        complete = token.attrib.get("completeListSize")
        if complete is not None and complete.isdigit():
            return int(complete)
    headers = list(_elements(root, "header"))
    return len(headers)


def _ids(response: RecordedResponse) -> list[str]:
    root = _xml_root(response)
    if root is None:
        return []
    ids: list[str] = []
    for header in _elements(root, "header"):
        for child in header:
            if _local(child.tag) == "identifier" and child.text:
                ids.append(child.text.strip())
                break
    return ids


def _native_error(response: RecordedResponse) -> str | None:
    root = _xml_root(response)
    if root is None:
        return None
    errors: list[str] = []
    for err in _elements(root, "error"):
        code = err.attrib.get("code", "")
        text = (err.text or "").strip()
        errors.append(f"{code}: {text}".strip(": "))
    return "; ".join(errors) or None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    root = _xml_root(response)
    if root is None:
        return False
    return any(
        bool((token.text or "").strip()) for token in _elements(root, "resumptionToken")
    )


def _client(credentials: Mapping[str, str]) -> OapenClient:
    return OapenClient(
        OapenSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.oai.list_identifiers(
            metadata_prefix="oai_dc", from_="notadate"
        )
    return ClientObservation(
        count=len(page.headers),
        ids=[h.identifier for h in page.headers[:10] if h.identifier],
        note="oai.list_identifiers(metadata_prefix='oai_dc', from_='notadate')",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        rec = await client.oai.get_record(MISSING_IDENTIFIER, metadata_prefix="oai_dc")
    header = rec.record.header if rec.record is not None else None
    identifier = header.identifier if header is not None else None
    return ClientObservation(
        count=1,
        ids=[identifier] if identifier else [],
        note=f"oai.get_record({MISSING_IDENTIFIER!r}, metadata_prefix='oai_dc')",
    )


BATTERY = ApiBattery(
    api="oapen",
    error_convention=ErrorConvention.OAI_PMH,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=OAI_URL,
                params={
                    "verb": "ListIdentifiers",
                    "metadataPrefix": "oai_dc",
                    "from": "notadate",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=OAI_URL,
                    params={
                        "verb": "ListIdentifiers",
                        "metadataPrefix": "oai_dc",
                    },
                )
            },
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Invalid typed datestamp in OAI-PMH from parameter.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=OAI_URL,
                params={
                    "verb": "ListIdentifiers",
                    "metadataPrefix": "oai_dc",
                    "frm": "2024-01-01",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=OAI_URL,
                    params={
                        "verb": "ListIdentifiers",
                        "metadataPrefix": "oai_dc",
                    },
                ),
                "filtered": Req(
                    url=OAI_URL,
                    params={
                        "verb": "ListIdentifiers",
                        "metadataPrefix": "oai_dc",
                        "from": "2024-01-01",
                    },
                ),
            },
            notes="Misspelled OAI-PMH argument frm instead of from.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=OAI_URL,
                params={"verb": "ListIdentifiers", "metadataPrefix": "oai_dc"},
            ),
            na_reason="OAI-PMH does not define a client-controlled page-size parameter.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=OAI_URL,
                params={"verb": "ListIdentifiers", "metadataPrefix": "oai_dc"},
            ),
            na_reason="OAI-PMH pages with server-issued resumptionToken values rather than request-side offsets.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=OAI_URL,
                params={
                    "verb": "GetRecord",
                    "metadataPrefix": "oai_dc",
                    "identifier": MISSING_IDENTIFIER,
                },
            ),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent OAI identifier; OAI-PMH answers idDoesNotExist and client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=OAI_URL, params={"verb": "Identify"}),
            notes="Descriptive: quota headers on an ordinary 200 OAI-PMH Identify response.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []
