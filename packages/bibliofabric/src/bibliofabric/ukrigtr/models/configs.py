"""Pydantic models for the configs and examples metadata routes."""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList

from .common import GtrLink


class ConfigParameter(BaseModel):
    """One URL parameter of a resource (``configs/{resource}``)."""

    model_config = ConfigDict(extra="allow")

    value: str | None = None
    description: str | None = None


class ConfigParameterList(BaseModel):
    """The parameter list of a resource configuration (``parameters``)."""

    model_config = ConfigDict(extra="allow")

    parameter: SafeList[ConfigParameter] = Field(default_factory=list)


class ConfigField(BaseModel):
    """One searchable or sortable field of a resource."""

    model_config = ConfigDict(extra="allow")

    code: str | None = None
    description: str | None = None
    searchable: bool | None = None
    sortable: bool | None = None
    searched_by_default: bool | None = Field(None, alias="searchedByDefault")


class ConfigFieldList(BaseModel):
    """The field list of a resource configuration (``fields``)."""

    model_config = ConfigDict(extra="allow")

    field: SafeList[ConfigField] = Field(default_factory=list)


class ResourceConfig(BaseModel):
    """The query parameters and search fields of one resource."""

    model_config = ConfigDict(extra="allow")

    parameters: ConfigParameterList | None = None
    fields: ConfigFieldList | None = None


class EndpointExample(BaseModel):
    """One example request of an endpoint (the ``examples`` route)."""

    model_config = ConfigDict(extra="allow")

    description: str | None = None
    link: GtrLink | None = None


class EndpointExampleList(BaseModel):
    """The example list of one endpoint (``example``)."""

    model_config = ConfigDict(extra="allow")

    example: SafeList[EndpointExample] = Field(default_factory=list)


class Endpoint(BaseModel):
    """One endpoint of the API as listed by the ``examples`` route."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    description: str | None = None
    link: GtrLink | None = None
    example: SafeList[EndpointExample] = Field(default_factory=list)


class EndpointList(BaseModel):
    """The endpoint list of the ``examples`` route (``endpoints``)."""

    model_config = ConfigDict(extra="allow")

    endpoint: SafeList[Endpoint] = Field(default_factory=list)


__all__ = [
    "ConfigField",
    "ConfigFieldList",
    "ConfigParameter",
    "ConfigParameterList",
    "Endpoint",
    "EndpointExample",
    "EndpointExampleList",
    "EndpointList",
    "ResourceConfig",
]


class ExamplesResponse(BaseModel):
    """The whole ``examples`` body (``endpoints``)."""

    model_config = ConfigDict(extra="allow")

    endpoints: EndpointList = Field(default_factory=EndpointList)
