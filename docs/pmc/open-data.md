---
title: "PMC Open Data bucket"
---

# Open Data bucket

The Open Data bucket `pmc-oa-opendata` is the cloud copy of the PMC Open
Access Subset. It is a plain S3 bucket that answers anonymous HTTPS requests
at `https://pmc-oa-opendata.s3.amazonaws.com`; no account, key, or AWS CLI
is needed. Its layout, as the `README.txt` at the bucket root describes it
(last modified 2026-09-01):

```text
PMC11370360.1/                 one folder per article version
  PMC11370360.1.json           the manifest
  PMC11370360.1.pdf            the PDF, when the licence allows it
  PMC11370360.1.txt            plain text
  PMC11370360.1.xml            JATS XML
  <media files>                images and supplementary files
metadata/PMC11370360.1.json    every manifest, collected under one prefix
inventory-reports/             a daily CSV inventory of the manifests
README.txt
```

`client.opendata` wraps the per-record routes: the versions of one article,
the objects of one version, its manifest, and downloads. It does not wrap
the inventory or the bucket-wide listings; see
[Upstream quirks](upstream-quirks.md) for what they hold.

## Versions, objects, and manifest

```python
async with PmcClient() as client:
    versions = await client.opendata.versions("PMC11370360")  # [1, 2]
    objects = await client.opendata.objects("PMC11370360")  # highest version
    manifest = await client.opendata.manifest("PMC11370360", version=1)
    for info in objects:
        print(info.name, info.size, info.md5)
    print(manifest.license_code, manifest.is_manuscript)
```

`versions()` returns the version numbers in ascending order and an empty
list for an article the bucket does not hold. An article can have several
versions: an author manuscript and the published version carry different
files and, as the README notes, a version can be removed in rare cases.

`objects()` returns every object of a version as `ObjectInfo` records: the
key, the size in bytes, the modification time (UTC), and the ETag S3 serves,
which is the md5 for these objects. A listing with more than 1000 objects is
paged; the method follows the pages.

`manifest()` returns the `ArticleManifest` of one version: the ids, title and
citation, the flags, the licence code, and the URLs of the XML, text, PDF,
and media with their md5. With `version=None` both methods first list the
versions and take the highest; that costs one extra request. A version the
bucket does not hold raises `NotFoundError`.

## Downloads

```python
from pathlib import Path

path = await client.opendata.download(manifest.pdf_url, Path("article.pdf"))
path = await client.opendata.download(objects[0], Path("article.xml"))
```

`download()` takes a manifest URL (`s3://pmc-oa-opendata/<key>?md5=<hex>`),
the same object as an HTTPS URL of the bucket, a bare object key, or an
`ObjectInfo`. It streams the object to the file and
creates parent directories; an interrupted download leaves no partial file.
When the source declares an md5, the method compares it with the downloaded
file, removes a file that does not match, and raises `APIError`. To fetch a
whole version, download the XML, text, and PDF URLs of its manifest and each
entry of `media_urls`.

## Licences

The manifest says what may be redistributed. Read the table in the
[index](index.md#the-open-access-subset-and-its-licences) before you serve
the files of a version to others; author manuscripts (`TDM`) and versions
without a licence code are not open data.
