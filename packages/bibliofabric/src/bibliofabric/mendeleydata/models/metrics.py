"""Pydantic models for the dataset metrics and the tenant of a dataset."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

_ModelConfig = ConfigDict(extra="allow", populate_by_name=True)


class MendeleyDataFileMetric(BaseModel):
    """Usage counts of one file; ``zip`` is the whole dataset as one archive."""

    model_config = _ModelConfig

    file_id: SafeStr | None = None
    file_views: int | None = None
    file_downloads: int | None = None


class MendeleyDataMetrics(BaseModel):
    """Usage counts of a dataset from ``GET /dataset_metrics/datasets/{id}``.

    The counts are cumulative over every version; the counts inside a
    dataset record start again at each version.
    """

    model_config = _ModelConfig

    dataset_id: SafeStr | None = None
    dataset_views: int | None = None
    dataset_file_views: int | None = None
    dataset_file_downloads: int | None = None
    file_metrics: SafeList[MendeleyDataFileMetric] = []


class MendeleyDataCustomerConfig(BaseModel):
    """Tenant settings that matter for datasets.

    ``doi_prefix`` is the DOI prefix the tenant registers under and
    ``dataset_size_limit`` the upload limit in bytes.
    """

    model_config = _ModelConfig

    doi_prefix: SafeStr | None = None
    repository_id: SafeStr | None = None
    dataset_size_limit: int | None = None
    institution_ror_id: SafeStr | None = None
    contact_email: SafeStr | None = None
    moderation_contact_address: SafeStr | None = Field(
        default=None, alias="moderationContactAddress"
    )
    moderation_notification_address: SafeStr | None = Field(
        default=None, alias="moderationNotificationAddress"
    )


class MendeleyDataCustomer(BaseModel):
    """The tenant (institutional repository or the public ``Mendeley Guests``)
    that owns a dataset.

    ``customer_id`` of a dataset record names it. The flags describe the
    caller, so an anonymous reader sees ``is_guest`` set and the other two
    unset.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    name: SafeStr | None = None
    chief_id: int | None = None
    config: MendeleyDataCustomerConfig | None = None
    customer_roles: SafeList[Any] = []
    is_guest: bool | None = None
    is_user_mendeley_admin: bool | None = None
    is_user_customer_moderator: bool | None = None


__all__ = [
    "MendeleyDataCustomer",
    "MendeleyDataCustomerConfig",
    "MendeleyDataFileMetric",
    "MendeleyDataMetrics",
]
