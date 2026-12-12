"""Pydantic models for Open Textbook Library textbook records.

Every field is optional because the API leaves fields empty on some
records, and ``extra="allow"`` absorbs keys the upstream adds. Field names
follow the live API where it differs from the OpenAPI document: the API
serves ``accessibility_statement`` (not ``accessibility_summary``) and the
format entries carry their kind in ``type`` (not ``format``).
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict

from bibliofabric import SafeInt, SafeList, SafeStr

_Config = ConfigDict(extra="allow")


def _number_to_str(value: object) -> object:
    """Render a JSON number as the string the field declares.

    The API serves ``TextbookPublisher.year`` as an integer on some records
    and as a string on others.
    """
    if isinstance(value, int | float) and not isinstance(value, bool):
        return str(value)
    return value


_StrOrNumber = Annotated[str | None, BeforeValidator(_number_to_str)]


class FormatPrice(BaseModel):
    """Price of one format of a textbook."""

    cents: SafeInt | None = None
    currency_iso: SafeStr | None = None

    model_config = _Config


class TextbookFormat(BaseModel):
    """One format a textbook is available in.

    ``type`` is one of the names in
    :data:`bibliofabric.opentextbooklibrary.dialect.FORMAT_VALUES` (the
    OpenAPI document calls this field ``format``). ``price`` is ``None``
    for free formats too, not only for paid ones.
    """

    id: SafeInt | None = None
    type: SafeStr | None = None
    url: SafeStr | None = None
    price: FormatPrice | None = None
    isbn: SafeStr | None = None

    model_config = _Config


class TextbookContributor(BaseModel):
    """One person or group credited on a textbook.

    ``contribution`` is ``Author`` or ``Editor``. A corporate contributor
    sets ``corporate`` to ``True`` and carries its name in ``first_name``
    and ``last_name``.
    """

    id: SafeInt | None = None
    contribution: SafeStr | None = None
    primary: bool | None = None
    corporate: bool | None = None
    title: SafeStr | None = None
    first_name: SafeStr | None = None
    middle_name: SafeStr | None = None
    last_name: SafeStr | None = None
    location: SafeStr | None = None
    background_text: SafeStr | None = None

    model_config = _Config


class TextbookSubject(BaseModel):
    """One subject entry of a textbook.

    The API serves ``visible_textbooks_count`` here; the subject list route
    counts the same books under ``textbooks_count``.
    """

    id: SafeInt | None = None
    name: SafeStr | None = None
    parent_subject_id: SafeInt | None = None
    call_number: SafeStr | None = None
    visible_textbooks_count: SafeInt | None = None
    url: SafeStr | None = None

    model_config = _Config


class TextbookPublisher(BaseModel):
    """One publisher of a textbook."""

    id: SafeInt | None = None
    name: SafeStr | None = None
    url: SafeStr | None = None
    year: _StrOrNumber = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = _Config


class TextbookReview(BaseModel):
    """One instructor review of a textbook.

    The nine category ratings run from 1 to 5. ``overall_rating`` runs from
    5 to 10 because the API stores it in half stars doubled: 7 means 3.5
    stars.
    """

    id: SafeInt | None = None
    first_name: SafeStr | None = None
    last_name: SafeStr | None = None
    position: SafeStr | None = None
    institution_name: SafeStr | None = None
    comprehensiveness_rating: SafeInt | None = None
    comprehensiveness_review: SafeStr | None = None
    accuracy_rating: SafeInt | None = None
    accuracy_review: SafeStr | None = None
    relevance_rating: SafeInt | None = None
    relevance_review: SafeStr | None = None
    clarity_rating: SafeInt | None = None
    clarity_review: SafeStr | None = None
    consistency_rating: SafeInt | None = None
    consistency_review: SafeStr | None = None
    modularity_rating: SafeInt | None = None
    modularity_review: SafeStr | None = None
    organization_rating: SafeInt | None = None
    organization_review: SafeStr | None = None
    interface_rating: SafeInt | None = None
    interface_review: SafeStr | None = None
    grammatical_rating: SafeInt | None = None
    grammatical_review: SafeStr | None = None
    cultural_rating: SafeInt | None = None
    cultural_review: SafeStr | None = None
    overall_rating: SafeInt | None = None
    overall_review: SafeStr | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = _Config


class Textbook(BaseModel):
    """One textbook of the Open Textbook Library.

    List records and detail records carry the same fields. ``rating`` is
    the average review rating as a decimal string (``"4.5"``), and
    ``textbook_reviews_count`` is the number of reviews as an integer (the
    OpenAPI document declares it a string).
    """

    id: SafeInt | None = None
    title: SafeStr | None = None
    edition_statement: SafeStr | None = None
    volume: SafeStr | None = None
    copyright_year: SafeInt | None = None
    accessibility_statement: SafeStr | None = None
    accessibility_features: SafeList[str] = []
    isbn10: SafeStr | None = None
    isbn13: SafeStr | None = None
    license: SafeStr | None = None
    language: SafeStr | None = None
    description: SafeStr | None = None
    contributors: list[TextbookContributor] = []
    subjects: list[TextbookSubject] = []
    publishers: list[TextbookPublisher] = []
    formats: list[TextbookFormat] = []
    rating: SafeStr | None = None
    textbook_reviews_count: SafeInt | None = None
    reviews: list[TextbookReview] = []
    url: SafeStr | None = None
    updated_at: datetime | None = None

    model_config = _Config


__all__ = [
    "FormatPrice",
    "Textbook",
    "TextbookContributor",
    "TextbookFormat",
    "TextbookPublisher",
    "TextbookReview",
    "TextbookSubject",
]
