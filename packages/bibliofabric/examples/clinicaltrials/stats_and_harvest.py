"""Registry statistics and a bounded harvest with the sync client.

Reads the /stats routes, walks one cursor-paged search, and downloads a
small CSV result.

Run: uv run python packages/bibliofabric/examples/clinicaltrials/stats_and_harvest.py
"""

from pathlib import Path

from bibliofabric.clinicaltrials import ClinicalTrialsSyncClient


def main() -> None:
    with ClinicalTrialsSyncClient() as client:
        sizes = client.stats.sizes()
        print(
            "studies:", sizes.total_studies, "average JSON:", sizes.average_size_bytes
        )

        for stats in client.stats.field_values(fields=["Phase"], types=["ENUM"]):
            for value in (stats.top_values or [])[:5]:
                print(" ", value.value, value.studies_count)

        total = client.studies.count(filters={"query.cond": "melanoma"})
        print("melanoma studies:", total)

        harvested = list(
            client.studies.iterate(
                filters={"query.cond": "melanoma"}, page_size=1000, limit=2000
            )
        )
        print("harvested:", len(harvested))

        dest = Path("/tmp/clinicaltrials_csv_example.csv")
        result = client.studies.download_csv(dest, query="melanoma", page_size=1000)
        print("CSV written to", result)


if __name__ == "__main__":
    main()
