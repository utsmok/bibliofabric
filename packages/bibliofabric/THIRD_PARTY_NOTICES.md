# Third-party notices

`bibliofabric` is MIT licensed (see `LICENSE`). Parts of it are ported from
the projects below, under their own licences. Each ported file names its
source in its module docstring.

## fetchpdf

Files under `src/bibliofabric/`: `jats.py`, `decode.py`,
`core/_async/client.py`, `core/_sync/client.py`,
`crossref/models/work.py`, `datacite/_async/dois.py`,
`datacite/_sync/dois.py`, `openalex/_async/works.py`,
`openalex/_sync/works.py`.

Source: <https://github.com/The-Metascience-Observatory/fetchpdf>,
retrieved 2026-12-28.

```
MIT License

Copyright (c) 2026 Dan Elton

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Test fixtures captured with the help of fetchpdf

Fixtures under `tests/` that came from fetchpdf's fixture collection keep
the licence of the service that answered: the article XML and the JSON
records are CC BY or public metadata of their sources. Each test module
docstring names the record and the date of capture.
