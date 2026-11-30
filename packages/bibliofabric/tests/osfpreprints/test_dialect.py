"""Dialect constants of the OSF Preprints client."""

from bibliofabric.osfpreprints import (
    OSF_DIALECT,
    OSF_MAX_PAGE_SIZE,
    OSFPREPRINTS_API_BASE_URL,
    PREPRINT_SORT_OPTIONS,
    PROVIDERS_DIALECT,
    PROVIDERS_MAX_PAGE_SIZE,
)


def test_dialect_declares_numbered_paging():
    assert OSF_DIALECT.page_param == "page"
    assert OSF_DIALECT.page_size_param == "page[size]"
    assert OSF_DIALECT.cursor_param is None
    assert OSF_DIALECT.default_page_size == 10
    assert OSF_DIALECT.max_page_size == OSF_MAX_PAGE_SIZE == 100
    assert PROVIDERS_DIALECT.default_page_size == PROVIDERS_MAX_PAGE_SIZE == 1000
    assert OSFPREPRINTS_API_BASE_URL == "https://api.osf.io/v2/"


def test_sort_options_cover_the_verified_values():
    assert sorted(PREPRINT_SORT_OPTIONS) == [
        "-date_created",
        "-date_modified",
        "-date_published",
        "date_created",
        "date_modified",
        "date_published",
    ]
