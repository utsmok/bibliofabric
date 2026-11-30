from bibliofabric import Page, parse_link_header


def test_page_iterates_and_counts_its_results() -> None:
    page = Page(results=["a", "b"], total=10, next_cursor="c", page=1)

    assert list(page) == ["a", "b"]
    assert len(page) == 2


def test_empty_page_is_falsy() -> None:
    assert not Page(results=[], total=0, next_cursor=None, page=None)


def test_parse_link_header_maps_a_swh_style_next_entry() -> None:
    value = (
        "<https://archive.softwareheritage.org/api/1/origin/search/https/?page=2>; "
        'rel="next"'
    )
    assert parse_link_header(value) == {
        "next": "https://archive.softwareheritage.org/api/1/origin/search/https/?page=2"
    }


def test_parse_link_header_maps_every_token_of_multi_entry_headers() -> None:
    value = (
        '<https://a.test/2>; rel="next last", '
        "<https://a.test/3>; rel=last, "
        '<https://a.test/1>; rel="first"'
    )
    assert parse_link_header(value) == {
        "next": "https://a.test/2",
        "last": "https://a.test/2",
        "first": "https://a.test/1",
    }


def test_parse_link_header_ignores_entries_without_url_or_rel() -> None:
    assert parse_link_header("<https://a.test/2>; title=") == {}
    assert parse_link_header('garbage, <https://a.test/2>; rel="next"') == {
        "next": "https://a.test/2"
    }


def test_parse_link_header_none_and_unparsable_return_empty() -> None:
    assert parse_link_header(None) == {}
    assert parse_link_header("") == {}
    assert parse_link_header("   ") == {}
