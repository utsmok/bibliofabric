"""Pydantic model for NSSD literature records."""

import re

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

#: Affiliation suffixes such as ``[1]`` or ``［沈阳师范大学］`` inside ``creator``.
_AFFILIATION = re.compile(r"[\[［][^\]］]*[\]］]")

#: Prefix of a journal-article landing page. Other record kinds use other
#: ``type`` query values on the same page, and NSSD documents none of them,
#: so the helper builds the journal-article form that the search rows of
#: every kind open on the site.
ARTICLE_URL_TEMPLATE = (
    "https://www.ncpssd.cn/Literature/articleinfo?id={id}&type=journalArticle"
)


def article_url(id: str) -> str:
    """Return the NSSD landing page of one record id."""
    return ARTICLE_URL_TEMPLATE.format(id=id)


class NssdArticle(BaseModel):
    """One NSSD literature record, trimmed to the fields that carry data.

    The search rows carry about one hundred keys; most are highlight
    copies (``ik_*``), PDF paths, or site bookkeeping that stay in
    ``model_extra``. ``creator`` keeps the raw wire string, which appends
    the affiliation of each author in square brackets; use
    :attr:`authors` for the bare names. Every field is optional in the
    wire sense: rows answer ``null`` for anything a record kind lacks.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr = ""
    data_id: SafeStr = ""
    title: SafeStr = ""
    title_en: SafeStr = ""
    creator: SafeStr = ""
    institutions: SafeStr = ""
    journal: SafeStr = Field(default="", alias="cbw_name")
    years: SafeStr = ""
    date: SafeStr = ""
    issue: SafeStr = Field(default="", alias="num")
    volume: SafeStr = Field(default="", alias="volumn")
    first_page: SafeStr = Field(default="", alias="beginpage")
    last_page: SafeStr = Field(default="", alias="endpage")
    page_count: SafeStr = Field(default="", alias="pagecount")
    doi: SafeStr = ""
    issn: SafeStr = ""
    isbn: SafeStr = ""
    subject: SafeStr = ""
    subject_terms: SafeList[str] = Field(default_factory=list, alias="subject_auto")
    keywords_en: SafeStr = Field(default="", alias="keyword_en")
    author_en: SafeStr = ""
    abstract: SafeStr = Field(default="", alias="remark")
    abstract_en: SafeStr = Field(default="", alias="remark_en")
    language: SafeStr = ""
    article_type: SafeStr = Field(default="", alias="type")
    funding: SafeStr = Field(default="", alias="imburse")
    classification: SafeStr = ""
    range: SafeStr = ""

    @property
    def authors(self) -> list[str]:
        """The author names without their affiliation brackets.

        NSSD writes ``creator`` as one string whose authors are separated
        by semicolons or commas and whose affiliations trail in square
        brackets (``"姜孟琦[1];王明[2]"``). Duplicates collapse in order.
        """
        text = _AFFILIATION.sub("", self.creator)
        names = [name.strip() for name in re.split(r"[;；,，]", text) if name.strip()]
        return list(dict.fromkeys(names))

    @property
    def url(self) -> str:
        """The landing page of the record on the NSSD portal."""
        return article_url(self.id)


__all__ = ["NssdArticle", "article_url"]
