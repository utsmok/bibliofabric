"""Pydantic model for Yiigle literature records."""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeInt, SafeList, SafeStr

#: Landing page of one article on rs.yiigle.com.
ARTICLE_URL_TEMPLATE = "https://rs.yiigle.com/cmaid/{id}"


def article_url(id: str | int) -> str:
    """Return the Yiigle landing page of one article id."""
    return ARTICLE_URL_TEMPLATE.format(id=id)


class YiigleArticle(BaseModel):
    """One Yiigle article record, trimmed to the fields that carry data.

    The search rows carry about one hundred and thirty keys; scoring,
    personalization, and e-commerce keys stay in ``model_extra``. Titles
    and abstracts arrive with light HTML and newlines inside; the model
    keeps them as the API writes them. Every field is optional in the
    wire sense: rows answer ``null`` for anything an article lacks.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeInt = Field(default=0, alias="artId")
    unified_id: SafeInt = Field(default=0, alias="unifiedId")
    title: SafeStr = Field(default="", alias="artTitle")
    title_en: SafeStr = Field(default="", alias="artTitleEn")
    journal: SafeStr = Field(default="", alias="journalCn")
    journal_en: SafeStr = Field(default="", alias="journalEn")
    pub_year: SafeInt = Field(default=0, alias="artPubYear")
    pub_date: SafeStr = Field(default="", alias="artPubDate")
    volume: SafeStr = Field(default="", alias="vol")
    issue: SafeStr = ""
    first_page: SafeStr = Field(default="", alias="startPage")
    last_page: SafeStr = Field(default="", alias="endPage")
    doi: SafeStr = Field(default="", alias="artDoi")
    issn: SafeStr = ""
    cited_by_count: SafeInt = Field(default=0, alias="citationNum")
    impact_factor: float | None = Field(default=None, alias="citationFactor")
    authors: SafeList[str] = Field(default_factory=list, alias="authorNames")
    author_ids: SafeList[str] = Field(default_factory=list, alias="authors")
    keywords: SafeList[str] = Field(default_factory=list, alias="artificialKeywords")
    doc_type: SafeStr = Field(default="", alias="docType")
    abstract: SafeStr = Field(default="", alias="artAbstract")
    abstract_en: SafeStr = Field(default="", alias="artAbstractEn")
    column: SafeStr = Field(default="", alias="columnCn")
    oa_mode: SafeStr = Field(default="", alias="oaMode")
    url: SafeStr = Field(default="", alias="artUrl")
    download_num: SafeInt = Field(default=0, alias="downloadNum")
    read_num: SafeInt = Field(default=0, alias="readNum")

    @property
    def landing_url(self) -> str:
        """The article page; built from the id when the row omits ``artUrl``."""
        return self.url or article_url(self.id)


__all__ = ["YiigleArticle", "article_url"]
