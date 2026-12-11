"""Covers URL builders and downloads."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.openlibrary import Edition, Work

from ..conftest import load_fixture


def test_by_isbn_normalizes_and_builds_the_url(client):
    url = client.covers.by_isbn("978-0-451-52493-5")
    assert (
        url == "https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg?default=false"
    )


def test_by_cover_id_edition_olid_and_author_id_build_their_urls(client):
    assert (
        client.covers.by_cover_id(12649317)
        == "https://covers.openlibrary.org/b/id/12649317-M.jpg?default=false"
    )
    assert (
        client.covers.by_edition_olid("/books/OL37509862M", size="L")
        == "https://covers.openlibrary.org/b/olid/OL37509862M-L.jpg?default=false"
    )
    assert (
        client.covers.by_author_id("OL31353A", size="S")
        == "https://covers.openlibrary.org/a/olid/OL31353A-S.jpg?default=false"
    )


def test_default_true_omits_the_flag_and_size_is_validated(client):
    assert (
        client.covers.by_isbn("9780451524935", default=True)
        == "https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg"
    )
    with pytest.raises(ConfigurationError):
        client.covers.by_isbn("9780451524935", size="XL")


def test_cover_url_prefers_the_cover_id_then_the_isbn(client):
    work = Work.model_validate(load_fixture("work.json"))
    assert client.covers.cover_url(work).startswith(
        "https://covers.openlibrary.org/b/id/"
    )
    edition = Edition.model_validate({"covers": [12649317]})
    assert (
        client.covers.cover_url(edition)
        == "https://covers.openlibrary.org/b/id/12649317-M.jpg?default=false"
    )
    edition = Edition.model_validate({"isbn_13": ["9780451524935"]})
    assert (
        client.covers.cover_url(edition)
        == "https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg?default=false"
    )
    with pytest.raises(ConfigurationError):
        client.covers.cover_url(Work.model_validate({}))


async def test_download_streams_to_dest(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=b"jpeg-bytes")
    dest = tmp_path / "cover.jpg"
    written = await client.covers.download(
        "https://covers.openlibrary.org/b/id/12649317-M.jpg?default=false", dest
    )
    assert written == dest
    assert dest.read_bytes() == b"jpeg-bytes"
    assert httpx_mock.get_requests()[-1].url.host == "covers.openlibrary.org"


async def test_download_raises_not_found_without_placeholder(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(status_code=404)
    with pytest.raises(NotFoundError):
        await client.covers.download(
            "https://covers.openlibrary.org/b/isbn/978000000000X-M.jpg?default=false",
            tmp_path / "missing.jpg",
        )


def test_cover_url_falls_back_to_the_isbn_10(client):
    """An edition with only an ISBN-10 still builds a cover URL."""
    edition = Edition.model_validate({"isbn_10": ["0451524934"]})
    assert (
        client.covers.cover_url(edition)
        == "https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg?default=false"
    )
