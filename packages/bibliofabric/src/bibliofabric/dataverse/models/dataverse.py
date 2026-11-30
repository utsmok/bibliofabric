"""Pydantic models for Dataverse collections and their contents."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class DataverseContact(BaseModel):
    """One contact of a Dataverse collection."""

    model_config = _MODEL_CONFIG

    display_order: int | None = Field(None, alias="displayOrder")
    contact_email: str | None = Field(None, alias="contactEmail")


class Dataverse(BaseModel):
    """One Dataverse collection, as ``/dataverses/{id}`` answers it.

    ``id`` is the database id and ``alias`` the short name both routes
    accept. Collections carry their metadata block and facet
    configuration flags (``isMetadataBlockRoot``, ``isFacetRoot``).
    """

    model_config = _MODEL_CONFIG

    id: int
    alias: SafeStr | None = None
    name: SafeStr | None = None
    description: str | None = None
    affiliation: str | None = None
    dataverse_type: str | None = Field(None, alias="dataverseType")
    dataverse_contacts: SafeList[DataverseContact] = Field(
        default_factory=list, alias="dataverseContacts"
    )
    permission_root: bool | None = Field(None, alias="permissionRoot")
    is_released: bool | None = Field(None, alias="isReleased")
    is_metadata_block_root: bool | None = Field(None, alias="isMetadataBlockRoot")
    is_facet_root: bool | None = Field(None, alias="isFacetRoot")
    creation_date: str | None = Field(None, alias="creationDate")
    storage_driver_label: str | None = Field(None, alias="storageDriverLabel")
    guestbook_root: bool | None = Field(None, alias="guestbookRoot")
    input_levels: SafeList[dict[str, Any]] = Field(
        default_factory=list, alias="inputLevels"
    )
    theme: dict[str, Any] | None = None

    @property
    def contact_emails(self) -> list[str]:
        """The contact email addresses in display order."""
        return [
            str(contact.contact_email)
            for contact in self.dataverse_contacts
            if contact.contact_email
        ]


class DataverseContent(BaseModel):
    """One direct child of a Dataverse collection.

    The ``/dataverses/{id}/contents`` route answers one list with both
    kinds of children: dataset children carry ``identifier`` spelled as
    the DOI suffix (``DVN/DFKU8H``) and a ``publisher``; collection
    children carry a plain ``alias`` and a ``name``.
    """

    model_config = _MODEL_CONFIG

    id: int
    type: SafeStr | None = None
    identifier: SafeStr | None = None
    alias: SafeStr | None = None
    name: SafeStr | None = None
    persistent_url: str | None = Field(None, alias="persistentUrl")
    protocol: str | None = None
    authority: str | None = None
    separator: str | None = None
    publisher: str | None = None
    publication_date: str | None = Field(None, alias="publicationDate")
    storage_identifier: str | None = Field(None, alias="storageIdentifier")
    dataset_type: str | None = Field(None, alias="datasetType")
    is_released: bool | None = Field(None, alias="isReleased")
    is_metadata_block_root: bool | None = Field(None, alias="isMetadataBlockRoot")
    is_facet_root: bool | None = Field(None, alias="isFacetRoot")
    locks: SafeList[dict[str, Any]] = []

    @property
    def is_dataset(self) -> bool:
        """Whether the child is a dataset (as opposed to a collection)."""
        return self.type == "dataset"


class Facet(BaseModel):
    """One facet of a Dataverse collection, with its details.

    ``/dataverses/{id}/facets?returnDetails=true`` answers this shape;
    the plain route answers the ``name`` values only.
    """

    model_config = _MODEL_CONFIG

    id: SafeStr | None = None
    name: SafeStr | None = None
    display_name: str | None = Field(None, alias="displayName")


__all__ = ["Dataverse", "DataverseContact", "DataverseContent", "Facet"]
