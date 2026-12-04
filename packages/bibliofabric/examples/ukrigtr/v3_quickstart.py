"""Search Gateway to Research awards through the GTR-3 API.

Run: uv run python packages/bibliofabric/examples/ukrigtr/v3_quickstart.py
"""

import asyncio

from bibliofabric.ukrigtr import UkriGtrClient, V3AwardFilters


async def main() -> None:
    async with UkriGtrClient() as client:
        # A small award search. Facet filters combine with AND and the
        # values inside one filter combine with OR.
        page = await client.v3.awards.search(
            query="quantum",
            filters=V3AwardFilters(funder=["EPSRC"], status=["Active"]),
            page_size=20,
        )
        print("active EPSRC awards mentioning quantum:", page.total)
        award = page.results[0]
        print(
            award.project_title, f"({award.grant_ref_number}, {award.project_status})"
        )
        print(
            "lead:",
            award.lead_person_name.preferred_name if award.lead_person_name else None,
            award.lead_org_name,
        )

        # The award detail carries the abstract, scheme, and classifications.
        award_id = award.id or ""
        detail = await client.v3.awards.get(award_id)
        additional = detail.award_additional_data
        print("scheme:", additional.scheme if additional else None)

        # Find an award with outcomes on the same page and read them.
        for candidate in page.results:
            candidate_id = candidate.id or ""
            if candidate_id == award_id:
                continue
            candidate_detail = await client.v3.awards.get(candidate_id)
            additional = candidate_detail.award_additional_data
            if additional is not None and additional.has_outcomes:
                outcomes = await client.v3.awards.outcomes(candidate_id)
                print(
                    "outcomes of",
                    candidate.grant_ref_number,
                    ":",
                    len(outcomes.outcome_details),
                    "records",
                )
                break

        # The dataset metadata carries the last data refresh date.
        metadata = await client.v3.metadata()
        refresh = next(
            item for item in metadata.items if item.name == "lastDataRefreshDate"
        )
        value = refresh.value.value_string if refresh.value else None
        print("last data refresh:", value)


if __name__ == "__main__":
    asyncio.run(main())
