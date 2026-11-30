"""Download and read a fiscal-year award export file.

Run: uv run python packages/bibliofabric/examples/nsfawards/export_years.py
"""

from bibliofabric.nsfawards import NsfAwardsSyncClient, iter_export_awards


def main() -> None:
    with NsfAwardsSyncClient() as client:
        files = client.exports.list_files()
        print("export files:", files.total_files)
        # The listing ends with timestamp.txt, which is not an export.
        zips = [item for item in files.files if (item.file_name or "").endswith(".zip")]
        oldest = zips[-1]
        print("oldest:", oldest.file_name, oldest.size, "bytes")

        # A historical year zip is a few kilobytes; recent years are over
        # 150 MB. Pick the smallest zip for the demo.
        zips = [item for item in files.files if (item.file_name or "").endswith(".zip")]
        smallest = min(zips, key=lambda item: item.size or 0)
        name = smallest.file_name or ""
        path = client.exports.download(name, name)
        awards = list(iter_export_awards(path))
        print(f"{smallest.file_name} holds {len(awards)} awards")
        for award in awards[:3]:
            institution = award.inst.inst_name if award.inst else None
            print(award.awd_id, award.awd_titl_txt, "-", institution)


if __name__ == "__main__":
    main()
