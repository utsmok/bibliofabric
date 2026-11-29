from bibliofabric import Page


def test_page_iterates_and_counts_its_results() -> None:
    page = Page(results=["a", "b"], total=10, next_cursor="c", page=1)

    assert list(page) == ["a", "b"]
    assert len(page) == 2


def test_empty_page_is_falsy() -> None:
    assert not Page(results=[], total=0, next_cursor=None, page=None)
