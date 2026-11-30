"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin). The XML payloads are trimmed real v40 responses.
"""

import pytest

from bibliofabric.re3data import Re3dataSettings

BASE_URL = "https://www.re3data.org/api/v40"

#: A trimmed real list body (``/repositories?query=WDCC``), one entry
#: reduced to the fields a repository may omit.
LIST_XML = """<?xml version="1.0" encoding="UTF-8"?>
<list>
    <repository>
        <id>r3d100010299</id>
        <doi>https://doi.org/10.17616/R3989R</doi>
        <name>World Data Center for Climate</name>
        <link href="https://www.re3data.org/api/v40/repository/r3d100010299" rel="self" />
    </repository>
    <repository>
        <id>r3d100014169</id>
        <name>HCDC datasearch</name>
    </repository>
</list>
"""

#: A trimmed real detail body (``/repository/r3d100010468``, Zenodo), with
#: every repeated element reduced to one so the scalar-wrap paths run.
DETAIL_XML = """<?xml version="1.0" encoding="utf-8"?>
<r3d:re3data xmlns:r3d="http://www.re3data.org/schema/4-0">
    <r3d:repository>
        <r3d:identifiers>
            <r3d:re3data>r3d100010468</r3d:re3data>
            <r3d:doi>https://doi.org/10.17616/R3QP53</r3d:doi>
        </r3d:identifiers>
        <r3d:repositoryName language="eng">Zenodo</r3d:repositoryName>
        <r3d:additionalName language="fra">ZENODO</r3d:additionalName>
        <r3d:repositoryUrl>https://zenodo.org/</r3d:repositoryUrl>
        <r3d:syndication>
            <r3d:syndicationType>ATOM</r3d:syndicationType>
            <r3d:syndicationUrl>https://zenodo.org/feeds</r3d:syndicationUrl>
        </r3d:syndication>
        <r3d:repositoryIdentifier>
            <r3d:repositoryIdentifierType>FAIRsharing</r3d:repositoryIdentifierType>
            <r3d:repositoryIdentifierValue>10.25504/FAIRsharing.wy4egf</r3d:repositoryIdentifierValue>
        </r3d:repositoryIdentifier>
        <r3d:repositoryContact>
            <r3d:repositoryContactInformation>https://zenodo.org/support</r3d:repositoryContactInformation>
            <r3d:repositoryContactType>support</r3d:repositoryContactType>
        </r3d:repositoryContact>
        <r3d:type>other</r3d:type>
        <r3d:size>601.940 datasets; 6.461.333 total entries</r3d:size>
        <r3d:startDate>2013-05-08</r3d:startDate>
        <r3d:repositoryLanguage>eng</r3d:repositoryLanguage>
        <r3d:subject subjectScheme="DFG">
            <r3d:subjectId>4</r3d:subjectId>
            <r3d:subjectName>Engineering Sciences</r3d:subjectName>
        </r3d:subject>
        <r3d:missionStatementUrl>https://about.zenodo.org/</r3d:missionStatementUrl>
        <r3d:contentType contentTypeScheme="COAR">
            <r3d:contentTypeId>http://purl.org/coar/resource_type/c_ddb1</r3d:contentTypeId>
            <r3d:contentTypeName>dataset</r3d:contentTypeName>
        </r3d:contentType>
        <r3d:providerType>dataProvider</r3d:providerType>
        <r3d:keyword>FAIR</r3d:keyword>
        <r3d:institution>
            <r3d:institutionName language="eng">European Organization for Nuclear Research</r3d:institutionName>
            <r3d:institutionAdditionalName language="fra">CERN</r3d:institutionAdditionalName>
            <r3d:institutionCountry>EEC</r3d:institutionCountry>
            <r3d:responsibilityType>funding</r3d:responsibilityType>
            <r3d:institutionType>non-profit</r3d:institutionType>
            <r3d:institutionUrl>https://home.cern/</r3d:institutionUrl>
            <r3d:institutionIdentifier>
                <r3d:institutionIdentifierType>ROR</r3d:institutionIdentifierType>
                <r3d:institutionIdentifierUrl>https://ror.org/01ggx4157</r3d:institutionIdentifierUrl>
            </r3d:institutionIdentifier>
        </r3d:institution>
        <r3d:policy>
            <r3d:policyName>Policies</r3d:policyName>
            <r3d:policyUrl>https://about.zenodo.org/policies/</r3d:policyUrl>
        </r3d:policy>
        <r3d:fundingInformation>
            <r3d:funderName>Horizon 2020 Framework Programme</r3d:funderName>
            <r3d:funderIdentifier>
                <r3d:funderIdentifierType>CrossrefFunderID</r3d:funderIdentifierType>
                <r3d:funderIdentifierValue>100010661</r3d:funderIdentifierValue>
            </r3d:funderIdentifier>
        </r3d:fundingInformation>
        <r3d:databaseAccess>
            <r3d:databaseAccessType>open</r3d:databaseAccessType>
            <r3d:databaseAccessRestriction>registration</r3d:databaseAccessRestriction>
        </r3d:databaseAccess>
        <r3d:databaseLicense>
            <r3d:databaseLicenseName>CC0</r3d:databaseLicenseName>
            <r3d:databaseLicenseUrl>https://creativecommons.org/publicdomain/zero/1.0/</r3d:databaseLicenseUrl>
        </r3d:databaseLicense>
        <r3d:dataAccess>
            <r3d:dataAccessType>restricted</r3d:dataAccessType>
            <r3d:dataAccessRestriction>registration</r3d:dataAccessRestriction>
        </r3d:dataAccess>
        <r3d:dataLicense>
            <r3d:dataLicenseName>CC0</r3d:dataLicenseName>
            <r3d:dataLicenseUrl>https://creativecommons.org/publicdomain/zero/1.0/</r3d:dataLicenseUrl>
        </r3d:dataLicense>
        <r3d:dataUpload>
            <r3d:dataUploadType>restricted</r3d:dataUploadType>
            <r3d:dataUploadRestriction>registration</r3d:dataUploadRestriction>
        </r3d:dataUpload>
        <r3d:dataUploadLicense>
            <r3d:dataUploadLicenseName>Policies</r3d:dataUploadLicenseName>
            <r3d:dataUploadLicenseUrl>https://about.zenodo.org/policies/</r3d:dataUploadLicenseUrl>
        </r3d:dataUploadLicense>
        <r3d:software>InvenioRDM</r3d:software>
        <r3d:versioning>yes</r3d:versioning>
        <r3d:api>
            <r3d:apiType>OAI-PMH</r3d:apiType>
            <r3d:apiUrl>https://zenodo.org/oai2d?verb=Identify</r3d:apiUrl>
            <r3d:apiDocumentation>https://developers.zenodo.org/#oai-pmh</r3d:apiDocumentation>
        </r3d:api>
        <r3d:pidSystem>DOI</r3d:pidSystem>
        <r3d:metrics>Altmetric</r3d:metrics>
        <r3d:citationGuidelineUrl>https://about.zenodo.org/</r3d:citationGuidelineUrl>
        <r3d:aidSystem>ORCID</r3d:aidSystem>
        <r3d:enhancedPublication>yes</r3d:enhancedPublication>
        <r3d:metadataStandard>
            <r3d:metadataStandardName>DataCite Metadata Schema</r3d:metadataStandardName>
            <r3d:metadataStandardUrl>https://rdamsc.bath.ac.uk/msc/m11</r3d:metadataStandardUrl>
        </r3d:metadataStandard>
        <r3d:remarks>Zenodo uses Invenio repository software.</r3d:remarks>
        <r3d:entryDate>2013-06-13</r3d:entryDate>
        <r3d:lastUpdate>2026-05-07</r3d:lastUpdate>
    </r3d:repository>
</r3d:re3data>
"""

#: A detail body of a repository that carries almost nothing.
MINIMAL_XML = """<?xml version="1.0" encoding="utf-8"?>
<r3d:re3data xmlns:r3d="http://www.re3data.org/schema/4-0">
    <r3d:repository>
        <r3d:identifiers>
            <r3d:re3data>r3d100000001</r3d:re3data>
        </r3d:identifiers>
        <r3d:repositoryName>Odum Institute Archive Dataverse</r3d:repositoryName>
    </r3d:repository>
</r3d:re3data>
"""


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, and every
    optional field explicit so exported variables cannot leak in."""
    return Re3dataSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )
