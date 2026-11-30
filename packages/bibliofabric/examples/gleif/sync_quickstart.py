"""GLEIF quick start with the generated sync client."""

from bibliofabric.gleif import GleifSyncClient, LeiRecordFilters


def main() -> None:
    with GleifSyncClient() as client:
        record = client.lei_records.get("529900IYQRX2JSSIZA36")
        print(record.lei, "-", record.legal_name, f"({record.country})")

        page = client.lei_records.search(
            LeiRecordFilters(
                country="DE", registration_status="ISSUED", fulltext="bank"
            ),
            page_size=5,
        )
        print(f"{page.total} German bank records")

        csv_bytes = client.export_lei_records("csv", LeiRecordFilters(country="LI"))
        print(len(csv_bytes), "bytes of CSV export")


if __name__ == "__main__":
    main()
