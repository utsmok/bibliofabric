"""Pydantic models for ClinicalTrials.gov metadata, search areas, enums, and stats.

Generated from the ClinicalTrials.gov OpenAPI 3.0 document (https://clinicaltrials.gov/api/oas/v2); hand-tune in place, do not re-run a generator."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, RootModel

from bibliofabric import SafeList, SafeStr


class WebLink(BaseModel):
    """A labeled documentation link."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    label: SafeStr | None = None
    url: SafeStr | None = None


class FieldNode(BaseModel):
    """One field of the study data model."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    alt_piece_names: SafeList[str] = Field(default_factory=list, alias="altPieceNames")
    children: SafeList["FieldNode"] = Field(default_factory=list)
    ded_link: WebLink | None = Field(default=None, alias="dedLink")
    description: SafeStr | None = None
    historic_only: bool | None = Field(default=None, alias="historicOnly")
    indexed_only: bool | None = Field(default=None, alias="indexedOnly")
    is_enum: bool | None = Field(default=None, alias="isEnum")
    max_chars: int | None = Field(default=None, alias="maxChars")
    name: SafeStr | None = None
    nested: bool | None = None
    piece: SafeStr | None = None
    rules: SafeStr | None = None
    source_type: SafeStr | None = Field(default=None, alias="sourceType")
    synonyms: bool | None = None
    title: SafeStr | None = None
    type: SafeStr | None = None


class SearchPart(BaseModel):
    """One data piece a search area covers."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    is_enum: bool | None = Field(default=None, alias="isEnum")
    is_synonyms: bool | None = Field(default=None, alias="isSynonyms")
    pieces: SafeList[str] = Field(default_factory=list)
    type: SafeStr | None = None
    weight: float | None = None


class SearchArea(BaseModel):
    """One search area of a search document."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: SafeStr | None = None
    param: SafeStr | None = None
    parts: SafeList[SearchPart] = Field(default_factory=list)
    ui_label: SafeStr | None = Field(default=None, alias="uiLabel")


class SearchDocument(BaseModel):
    """One search document with its areas."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    areas: SafeList[SearchArea] = Field(default_factory=list)
    name: SafeStr | None = None


class EnumItem(BaseModel):
    """One value of an enum type."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    exceptions: dict[str, Any] | None = None
    legacy_value: SafeStr | None = Field(default=None, alias="legacyValue")
    value: SafeStr | None = None


class EnumInfo(BaseModel):
    """One enum type with all its values."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    pieces: SafeList[str] = Field(default_factory=list)
    type: SafeStr | None = None
    values: SafeList[EnumItem] = Field(default_factory=list)


class DistItem(BaseModel):
    """One size range of the study size distribution."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    size_range: SafeStr | None = Field(default=None, alias="sizeRange")
    studies_count: int | None = Field(default=None, alias="studiesCount")


class StudySize(BaseModel):
    """Size of one study JSON document."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    size_bytes: int | None = Field(default=None, alias="sizeBytes")


class GzipStats(BaseModel):
    """Statistics of study JSON sizes."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    average_size_bytes: int | None = Field(default=None, alias="averageSizeBytes")
    largest_studies: SafeList[StudySize] = Field(
        default_factory=list, alias="largestStudies"
    )
    percentiles: dict[str, Any] | None = None
    ranges: SafeList[DistItem] = Field(default_factory=list)
    total_studies: int | None = Field(default=None, alias="totalStudies")


class ListSize(BaseModel):
    """One list-size bucket."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    size: int | None = None
    studies_count: int | None = Field(default=None, alias="studiesCount")


class ListSizes(BaseModel):
    """Size statistics of one list field."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    field: SafeStr | None = None
    max_size: int | None = Field(default=None, alias="maxSize")
    min_size: int | None = Field(default=None, alias="minSize")
    piece: SafeStr | None = None
    top_sizes: SafeList[ListSize] = Field(default_factory=list, alias="topSizes")
    unique_sizes_count: int | None = Field(default=None, alias="uniqueSizesCount")


class ValueCount(BaseModel):
    """One value with the count of studies carrying it."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    studies_count: int | None = Field(default=None, alias="studiesCount")
    value: SafeStr | None = None


class LongestString(BaseModel):
    """The longest string value of one field."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    length: int | None = None
    nct_id: SafeStr | None = Field(default=None, alias="nctId")
    value: SafeStr | None = None


class FieldValuesStats(BaseModel):
    """Value statistics of one leaf field."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    field: SafeStr | None = None
    missing_studies_count: int | None = Field(default=None, alias="missingStudiesCount")
    piece: SafeStr | None = None
    top_values: SafeList[ValueCount] = Field(default_factory=list, alias="topValues")
    type: SafeStr | None = None
    unique_values_count: int | None = Field(default=None, alias="uniqueValuesCount")
    longest: LongestString | None = None
    formats: SafeList[str] = Field(default_factory=list)
    max: float | str | None = None
    min: float | str | None = None
    avg: float | None = None
    false_count: int | None = Field(default=None, alias="falseCount")
    true_count: int | None = Field(default=None, alias="trueCount")


class Version(BaseModel):
    """API and data versions."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    api_version: SafeStr | None = Field(default=None, alias="apiVersion")
    data_timestamp: SafeStr | None = Field(default=None, alias="dataTimestamp")


class FieldNodeList(RootModel[list["FieldNode"]]):
    """The field list of ``GET /studies/metadata``."""


class SearchDocumentList(RootModel[list[SearchDocument]]):
    """The search document list of ``GET /studies/search-areas``."""


class EnumInfoList(RootModel[list[EnumInfo]]):
    """The enum type list of ``GET /studies/enums``."""


class FieldValuesStatsList(RootModel[list[FieldValuesStats]]):
    """The answer list of ``GET /stats/field/values``."""


class ListSizesList(RootModel[list[ListSizes]]):
    """The answer list of ``GET /stats/field/sizes``."""
