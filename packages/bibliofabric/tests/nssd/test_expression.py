"""Expression builder tests for the NSSD query language."""

import pytest

from bibliofabric.nssd import is_expression, search_expression


def test_one_term_covers_three_fields():
    assert search_expression("乡村振兴") == (
        '(IKTE="乡村振兴" OR IKST="乡村振兴" OR IKSE="乡村振兴")'
    )


def test_and_joins_two_terms():
    assert search_expression("乡村振兴 AND 数字治理") == (
        '(IKTE="乡村振兴" OR IKST="乡村振兴" OR IKSE="乡村振兴") AND '
        '(IKTE="数字治理" OR IKST="数字治理" OR IKSE="数字治理")'
    )


def test_adjacent_terms_are_anded():
    assert search_expression("乡村振兴 数字治理") == (
        '(IKTE="乡村振兴" OR IKST="乡村振兴" OR IKSE="乡村振兴") AND '
        '(IKTE="数字治理" OR IKST="数字治理" OR IKSE="数字治理")'
    )


def test_or_and_parentheses_pass_through():
    assert search_expression("(乡村振兴 OR 农村振兴) AND 数字治理") == (
        '((IKTE="乡村振兴" OR IKST="乡村振兴" OR IKSE="乡村振兴") OR '
        '(IKTE="农村振兴" OR IKST="农村振兴" OR IKSE="农村振兴")) AND '
        '(IKTE="数字治理" OR IKST="数字治理" OR IKSE="数字治理")'
    )


def test_not_gets_an_and_before_it():
    assert search_expression("治理 NOT 乡村") == (
        '(IKTE="治理" OR IKST="治理" OR IKSE="治理") AND NOT '
        '(IKTE="乡村" OR IKST="乡村" OR IKSE="乡村")'
    )


def test_quoted_phrases_keep_their_words():
    assert search_expression('"数字 治理"') == (
        '(IKTE="数字 治理" OR IKST="数字 治理" OR IKSE="数字 治理")'
    )


def test_an_existing_expression_passes_through():
    expression = '(IKTE="数字治理" OR IKST="数字治理") AND (IKTE="乡村")'
    assert search_expression(expression) == expression


def test_is_expression_detects_field_codes():
    assert is_expression('(IKTE="乡村")')
    assert not is_expression('plain "quoted" words')


def test_empty_query_raises():
    with pytest.raises(ValueError, match="empty"):
        search_expression("   ")


def test_a_query_without_terms_raises():
    with pytest.raises(ValueError, match="no searchable terms"):
        search_expression("()")
