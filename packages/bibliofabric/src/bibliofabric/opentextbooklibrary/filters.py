"""Pydantic filter models for the Open Textbook Library API.

The textbook routes accept ``collection_id``, ``q``, ``language``,
``licenses[]``, ``formats[]``, and ``order_by``. ``licenses`` and
``formats`` repeat their key once per value (``licenses[]=Attribution``);
the API ignores a bare ``licenses=Attribution`` parameter, so the resource
layer always sends the ``[]`` form.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

_StrFilter = str | Sequence[str] | None

#: Dialect of the shared textbook filter model.
_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class TextbookFilters(BaseModel):
    """Filter model for the textbook routes.

    ``licenses`` takes one or more of the names in
    :data:`bibliofabric.opentextbooklibrary.dialect.LICENSE_VALUES`;
    ``formats`` one or more of ``FORMAT_VALUES``. ``language`` is a
    three-letter ISO 639 code (``eng``). ``collection_id`` is a collection
    slug; an unknown slug answers HTTP 404 with an HTML page.
    """

    model_config = _SharedConfig

    collection_id: _StrFilter = None
    language: _StrFilter = None
    licenses: _StrFilter = None
    formats: _StrFilter = None


__all__ = ["TextbookFilters"]
