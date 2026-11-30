"""Walk provider taxonomies and preprint versions with the sync client.

The generated sync twin works without an event loop.

Run: uv run python packages/bibliofabric/examples/osfpreprints/preprints_sync.py
"""

from bibliofabric.osfpreprints import OsfPreprintsSyncClient, PreprintFilters


def main() -> None:
    with OsfPreprintsSyncClient() as client:
        versions = client.preprints.versions("muryv_v2")
        print("versions of muryv_v2:", [v.id for v in versions])

        subjects = client.preprints.subjects("muryv_v2")
        print("subjects:", [(s.text, s.parent_id) for s in subjects])

        licenses = client.providers.licenses("psyarxiv")
        print("psyarxiv licenses:", [item.name for item in licenses])

        total = client.providers.count()
        print(f"{total} preprint providers registered")

        page = client.providers.preprints(
            "osf", filters=PreprintFilters(is_published=True), page_size=5
        )
        print("osf provider preprints:", page.total)


if __name__ == "__main__":
    main()
