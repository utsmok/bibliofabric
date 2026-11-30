"""Pydantic models for the Figshare vocabulary routes."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeStr


class FigshareLicense(BaseModel):
    """One license of the ``/licenses`` route and of every item."""

    value: int | None = None
    name: SafeStr | None = None
    url: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareCategory(BaseModel):
    """One category of the ``/categories`` route or of an item."""

    id: int | None = None
    title: SafeStr | None = None
    parent_id: int | None = None
    path: str | None = None
    source_id: SafeStr | None = None
    taxonomy_id: int | None = None
    is_selectable: bool | None = None
    has_children: bool | None = None

    model_config = ConfigDict(extra="allow")


class FigshareItemType(BaseModel):
    """One item type of the ``/item_types`` route (``figure``, ``dataset``...)."""

    id: int | None = None
    name: SafeStr | None = None
    string_id: SafeStr | None = None
    icon: str | None = None
    public_description: str | None = None
    is_selectable: bool | None = None
    url_name: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareAltmetricInstitution(BaseModel):
    """One institution of the ``/altmetric/institutions`` route."""

    id: int | None = None
    name: SafeStr | None = None
    custom_domain: str | None = None

    model_config = ConfigDict(extra="allow")


__all__ = [
    "FigshareAltmetricInstitution",
    "FigshareCategory",
    "FigshareItemType",
    "FigshareLicense",
]
