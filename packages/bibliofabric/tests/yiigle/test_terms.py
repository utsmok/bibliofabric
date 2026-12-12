"""Term reduction tests for the Yiigle query language."""

import pytest

from bibliofabric.yiigle import search_terms


def test_plain_words_pass_through():
    assert search_terms("基层医疗 全科") == "基层医疗 全科"


def test_a_group_keeps_its_first_alternative():
    assert search_terms("(乡村 OR 农村) 医生") == "乡村 医生"


def test_a_top_level_or_keeps_both_words():
    # Without parentheses the query has no group to reduce; Yiigle ANDs
    # the words, which is the faithful reading of a bare list.
    assert search_terms("乡村 OR 农村") == "乡村 农村"


def test_nested_groups_keep_one_word_each():
    assert search_terms("((全科 OR 家庭) 医学) AND 培训") == "全科 医学 培训"


def test_not_drops_the_following_term():
    assert search_terms("医生 NOT 牙科") == "医生"


def test_not_in_a_group_drops_inside_and_recovers_after():
    assert search_terms("(医生 NOT 牙科) 全科") == "医生 全科"


def test_operators_alone_produce_nothing():
    with pytest.raises(ValueError, match="no searchable terms"):
        search_terms("AND OR NOT")


def test_quoted_phrases_keep_their_words():
    assert search_terms('"基层 医疗" 机构') == "基层 医疗 机构"


def test_duplicates_collapse():
    assert search_terms("全科 全科 医学") == "全科 医学"


def test_an_empty_query_raises():
    with pytest.raises(ValueError, match="no searchable terms"):
        search_terms("   ()")
