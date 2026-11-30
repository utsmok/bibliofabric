"""Quick start against the ClinicalTrials.gov Data API v2.

Run: uv run python packages/bibliofabric/examples/clinicaltrials/quickstart.py
"""

import asyncio

from bibliofabric.clinicaltrials import ClinicalTrialsClient, StudyFilters


async def main() -> None:
    async with ClinicalTrialsClient() as client:
        record = await client.studies.get("NCT00841061")
        protocol = record.protocol_section
        assert protocol is not None
        identification = protocol.identification_module
        assert identification is not None
        print(identification.nct_id, "-", identification.brief_title)

        filters = StudyFilters(
            query_cond="lung cancer",
            filter_advanced="AREA[StudyType]INTERVENTIONAL",
        )
        page = await client.studies.search(filters, page_size=5)
        print(page.total, "lung cancer intervention studies")
        for study in page:
            protocol = study.protocol_section
            assert protocol is not None
            identification = protocol.identification_module
            status = protocol.status_module
            assert identification is not None
            print(
                " ",
                identification.nct_id,
                status.overall_status if status else None,
            )

        version = await client.version()
        print("API", version.api_version, "data", version.data_timestamp)


if __name__ == "__main__":
    asyncio.run(main())
