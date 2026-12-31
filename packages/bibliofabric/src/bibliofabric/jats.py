"""Read the front matter, the reference list and the declared files of a JATS article.

Europe PMC serves the full text of an open access article as JATS. The text
alone leaves every caller to parse authors, affiliations, references and
supplementary files by hand, and regexes lose the structured fields. This
module reads those parts into typed models with the stdlib ElementTree. It
leaves the body alone; :func:`text` flattens any element a caller reaches.

Element names are compared through :func:`localname`, because PMC article
sets and Europe PMC disagree on whether JATS carries a default namespace.

Email addresses are not modelled. They are personal data, and the
corresponding-author flag says who to write to without the address.

Ported from fetchpdf fetchpdf/retrieval/_util.py (MIT License, Copyright 2026 Dan Elton).
Ported from fetchpdf fetchpdf/retrieval/byline.py (MIT License, Copyright 2026 Dan Elton).
Ported from fetchpdf fetchpdf/retrieval/references.py (MIT License, Copyright 2026 Dan Elton).
Ported from fetchpdf fetchpdf/retrieval/supplement_pmc.py (MIT License, Copyright 2026 Dan Elton).
Ported from fetchpdf fetchpdf/retrieval/to_markdown.py (MIT License, Copyright 2026 Dan Elton).
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable
from dataclasses import dataclass
from xml.etree import ElementTree

from pydantic import BaseModel

from bibliofabric.exceptions import ValidationError
from bibliofabric.ids import is_doi, normalize_doi, normalize_orcid, normalize_ror
from bibliofabric.references.models import ReferenceInput, parse_citation

_XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# expat rejects a str that carries an XML declaration. The text of a response
# is already decoded, so the declaration carries nothing the parser needs.
_XML_DECLARATION = re.compile(r"^\s*<\?xml[^>]*\?>")

#: The citation elements a JATS ``ref`` may hold.
_CITATIONS = ("element-citation", "mixed-citation", "nlm-citation", "citation")

#: The publication date kinds that name the article year, most authoritative first.
_PUB_DATE_KINDS = ("ppub", "collection", "pub", "epub")

#: Elements inside a ``supplementary-material`` that carry a file link.
_SUPPLEMENT_LINKS = ("media", "graphic", "ext-link")

#: Elements whose subtree :func:`text` leaves out, by caller.
_NOTHING: frozenset[str] = frozenset()
_TITLE_SKIP: frozenset[str] = frozenset({"title"})
#: Subtrees left out of an affiliation or funding source text. An identifier
#: is read into ``institution_ids`` and an email address is not modelled.
_INSTITUTION_SKIP: frozenset[str] = frozenset(
    {"label", "sup", "institution-id", "email"}
)
_LABEL_SKIP: frozenset[str] = frozenset({"label"})
#: A MathML formula repeats itself in ``annotation`` (TeX) and
#: ``annotation-xml`` (Content MathML); only the rendered characters count.
_MATH_NOTATION: frozenset[str] = frozenset({"annotation", "annotation-xml"})
#: Block elements of prose. A space at each edge keeps ``</p><p>`` from
#: running two sentences together.
_BLOCKS: frozenset[str] = frozenset({"p", "sec", "title", "caption", "list-item"})

# Markup that arrives inside a title as escaped text, as Crossref returns it
# for Physical Review titles. Named tags only, so "p < 0.05" survives.
_MATH_EDGE_RE = re.compile(r"</?(?:mml:)?math\b[^>]*>", re.IGNORECASE)
_MATH_ANNOTATION_RE = re.compile(
    r"<((?:mml:)?annotation(?:-xml)?)\b[^>]*>.*?</\1\s*>", re.IGNORECASE | re.DOTALL
)
_TITLE_TAG_RE = re.compile(
    r"</?(?:mml:[a-z]+|jats:[a-z-]+"
    r"|m(?:i|n|o|s|row|text|space|sub|sup|subsup|under|over|underover|frac|sqrt"
    r"|root|style|error|padded|phantom|fenced|enclose|table|tr|td"
    r"|multiscripts|prescripts)|none|semantics"
    r"|i|b|u|em|strong|italic|bold|sub|sup|inf|sc|scp|tt|span|br)"
    r"(?:\s[^>]*)?/?>",
    re.IGNORECASE,
)


class JatsSection(BaseModel):
    """One titled part of an abstract.

    A structured abstract yields one section per ``sec``; an unstructured one
    yields a single section. ``title`` and ``lang`` are ``None`` when the
    markup gives neither.
    """

    title: str | None = None
    lang: str | None = None
    text: str = ""


class JatsAff(BaseModel):
    """One affiliation (``aff``).

    ``text`` leaves out the ``label``, ``sup``, ``institution-id`` and
    ``email`` subtrees. ``institution_ids`` maps each ``institution-id-type``
    to its value; a ``ror`` value is normalised to the bare id.
    """

    id: str | None = None
    label: str | None = None
    text: str = ""
    institution_ids: dict[str, str] = {}

    @property
    def ror(self) -> str | None:
        """The ROR id of the institution, when the markup declares one."""
        return self.institution_ids.get("ror")


class JatsContrib(BaseModel):
    """One contributor of any ``contrib-type``, for example ``author`` or ``editor``.

    ``text`` is the display string built from the name parts, or the
    ``collab`` name. ``orcid`` is normalised to the hyphenated form.
    ``corresponding`` is ``True`` for ``corresp="yes"`` and for an ``xref``
    whose ``ref-type`` is ``corresp``. ``affiliations`` holds the ``aff``
    elements that the ``aff`` xrefs point at, plus any ``aff`` written
    inside the contributor, in document order.
    """

    type: str = "author"
    given: str | None = None
    family: str | None = None
    prefix: str | None = None
    suffix: str | None = None
    text: str = ""
    orcid: str | None = None
    corresponding: bool = False
    affiliations: list[JatsAff] = []


class JatsFunding(BaseModel):
    """One ``award-group`` of a ``funding-group``.

    ``funding_source`` names the funder. ``institution_ids`` maps the
    ``institution-id-type`` of each identifier under the funding source, and
    ``country`` is the funder's country when the markup states it.
    """

    funding_source: str | None = None
    award_ids: list[str] = []
    institution_ids: dict[str, str] = {}
    country: str | None = None


class JatsSupplement(BaseModel):
    """One ``supplementary-material`` block that the article declares.

    ``href`` comes from the block itself or from a ``media``, ``graphic`` or
    ``ext-link`` inside it. LWW declares its supplements as an absolute
    ``links.lww.com`` ``ext-link`` with no ``media`` element. A PMC
    ``xlink:href`` is a bare filename that no public route serves as a file.
    ``mime_types`` lists the ``mimetype/mime-subtype`` pairs of the block and
    of its ``media`` elements.
    """

    id: str | None = None
    label: str | None = None
    href: str | None = None
    mime_types: list[str] = []
    text: str = ""


class JatsArticle(BaseModel):
    """The typed read of one JATS ``article``.

    ``article_ids`` maps each ``article-id`` ``pub-id-type`` to its value.
    ``abstract_sections`` covers every ``abstract`` and ``trans-abstract``,
    ``contributors`` every contrib type in document order, and
    ``affiliations`` every ``aff`` under the article meta and the contrib
    groups. ``year`` follows the ``ppub``, ``collection``, ``pub``, ``epub``
    order. ``has_body`` is ``True`` only when the document has both an
    ``article-meta`` and a ``body``: an abstract-only record declares no
    supplements, so its empty count means nothing.
    """

    article_ids: dict[str, str] = {}
    title: str | None = None
    abstract_sections: list[JatsSection] = []
    keywords: list[str] = []
    contributors: list[JatsContrib] = []
    affiliations: list[JatsAff] = []
    references: list[ReferenceInput] = []
    funding: list[JatsFunding] = []
    supplements: list[JatsSupplement] = []
    year: int | None = None
    has_body: bool = False

    @property
    def doi(self) -> str | None:
        """The DOI of the article, normalised, or ``None`` when absent."""
        value = self.article_ids.get("doi")
        return normalize_doi(value) if value else None

    @property
    def authors(self) -> list[JatsContrib]:
        """The contributors whose ``contrib-type`` is ``author``."""
        return [contrib for contrib in self.contributors if contrib.type == "author"]


def localname(tag: str) -> str:
    """Return an element tag without its namespace, in lower case."""
    return tag.rpartition("}")[2].lower()


def text(element: ElementTree.Element) -> str:
    """Return the inline-aware text of ``element``, with whitespace collapsed.

    A ``sup`` is bracketed (``<sup>a</sup>`` becomes ``[a]``) because the
    marker ties a value to its footnote. An ``xref`` is not bracketed: JATS
    prose supplies its own delimiters around a citation, and a second pair
    turned every reference into ``[[1]]``. A MathML ``math`` element is
    replaced by its ``alttext``, or by its rendered characters when the
    markup carries none.
    """
    return _inline_text(element, _NOTHING)


def parse_jats(xml: str | bytes) -> JatsArticle:
    """Parse a JATS ``article`` document into a :class:`JatsArticle`.

    The root must be an ``article``. A PMC ``pmc-articleset`` wrapper or any
    other root raises :class:`~bibliofabric.ValidationError` with the document
    attached, and so does malformed XML.
    """
    if isinstance(xml, str):
        xml = _XML_DECLARATION.sub("", xml, count=1)
    try:
        root = ElementTree.fromstring(xml)
    except (ElementTree.ParseError, ValueError) as error:
        raise ValidationError(
            f"Failed to validate JatsArticle: not well-formed XML ({error})",
            raw=xml,
            error=error,
            model_name="JatsArticle",
        ) from error
    if localname(root.tag) != "article":
        reason = f"root element is {localname(root.tag)!r}, not an article"
        raise ValidationError(
            f"Failed to validate JatsArticle: {reason}",
            raw=xml,
            error=ValueError(reason),
            model_name="JatsArticle",
        )
    index = _index_document(root)
    meta = _first(_first(root, "front"), "article-meta")
    affiliations = _affiliations(index.aff_containers)
    by_id = {aff.id: aff for aff in affiliations if aff.id}
    return JatsArticle(
        article_ids={
            element.get("pub-id-type") or "": _flat(element)
            for element in _children(meta, "article-id")
        },
        title=_heading(_first(_first(meta, "title-group"), "article-title")),
        abstract_sections=_abstract_sections(index.abstracts, root.get(_XML_LANG)),
        keywords=[value for kwd in index.keywords if (value := _flat(kwd))],
        contributors=[_contrib(element, by_id) for element in index.contribs],
        affiliations=affiliations,
        references=_references(index.ref_lists),
        funding=_funding(index.funding_groups),
        supplements=_supplements(index.supplements),
        year=_article_year(meta),
        has_body=index.has_article_meta and index.has_body,
    )


# -- element helpers ----------------------------------------------------------


@dataclass(slots=True)
class _DocumentIndex:
    """Elements bucketed in document order by a single ``root.iter()`` pass."""

    aff_containers: list[ElementTree.Element]
    abstracts: list[ElementTree.Element]
    keywords: list[ElementTree.Element]
    contribs: list[ElementTree.Element]
    ref_lists: list[ElementTree.Element]
    funding_groups: list[ElementTree.Element]
    supplements: list[ElementTree.Element]
    has_article_meta: bool
    has_body: bool


def _index_document(root: ElementTree.Element) -> _DocumentIndex:
    """Collect all required JATS elements in one document-order traversal."""
    aff_containers: list[ElementTree.Element] = []
    abstracts: list[ElementTree.Element] = []
    keywords: list[ElementTree.Element] = []
    contribs: list[ElementTree.Element] = []
    ref_lists: list[ElementTree.Element] = []
    funding_groups: list[ElementTree.Element] = []
    supplements: list[ElementTree.Element] = []
    has_article_meta = False
    has_body = False

    buckets: dict[str, list[ElementTree.Element]] = {
        "article-meta": aff_containers,
        "front-stub": aff_containers,
        "abstract": abstracts,
        "trans-abstract": abstracts,
        "kwd": keywords,
        "contrib": contribs,
        "ref-list": ref_lists,
        "funding-group": funding_groups,
        "supplementary-material": supplements,
    }
    tag_cache: dict[str, str] = {}
    tag_cache_get = tag_cache.get
    buckets_get = buckets.get

    for element in root.iter():
        raw_tag = element.tag
        tag = tag_cache_get(raw_tag)
        if tag is None:
            tag = localname(raw_tag)
            tag_cache[raw_tag] = tag
        bucket = buckets_get(tag)
        if bucket is not None:
            bucket.append(element)
            if tag == "article-meta":
                has_article_meta = True
        elif tag == "body":
            has_body = True

    return _DocumentIndex(
        aff_containers=aff_containers,
        abstracts=abstracts,
        keywords=keywords,
        contribs=contribs,
        ref_lists=ref_lists,
        funding_groups=funding_groups,
        supplements=supplements,
        has_article_meta=has_article_meta,
        has_body=has_body,
    )


def _named(root: ElementTree.Element, *names: str) -> list[ElementTree.Element]:
    """Return every descendant of ``root`` whose local name is in ``names``, in document order."""
    return [element for element in root.iter() if localname(element.tag) in names]


def _children(
    element: ElementTree.Element | None, name: str
) -> list[ElementTree.Element]:
    """Return the direct children of ``element`` whose local name is ``name``."""
    if element is None:
        return []
    return [child for child in element if localname(child.tag) == name]


def _first(
    element: ElementTree.Element | None, *names: str
) -> ElementTree.Element | None:
    """Return the first direct child of ``element`` whose local name is in ``names``.

    An element without children is falsy, so never combine two elements
    with ``or``: a childless one would be dropped.
    """
    if element is None:
        return None
    return next((child for child in element if localname(child.tag) in names), None)


def _first_text(
    element: ElementTree.Element, name: str, *, direct_only: bool = False
) -> str:
    """Return the flattened text of the first ``name`` child or descendant, or ``""``."""
    source: Iterable[ElementTree.Element] = (
        list(element) if direct_only else element.iter()
    )
    return next((_flat(found) for found in source if localname(found.tag) == name), "")


def _flat(element: ElementTree.Element) -> str:
    """Return the flattened text of ``element``, mixed markup included."""
    return " ".join("".join(element.itertext()).split())


def _clean(value: str) -> str:
    return " ".join(value.split())


def _href(element: ElementTree.Element) -> str | None:
    """Return the ``xlink:href`` of ``element``, or its plain ``href``.

    An answer that lost its namespace declarations keeps the attribute only
    as a plain name.
    """
    return element.get(_XLINK_HREF) or element.get("href")


# -- inline text --------------------------------------------------------------


def _inline_text(element: ElementTree.Element, skip: frozenset[str]) -> str:
    """Return the text of ``element``, leaving out the subtrees named in ``skip``.

    The tail of a skipped element is kept: it is the prose that continues
    after the element.
    """
    parts: list[str] = [element.text or ""]
    for child in element:
        _inline_node(child, parts, skip)
    return _clean("".join(parts))


def _inline_node(
    node: ElementTree.Element, parts: list[str], skip: frozenset[str]
) -> None:
    tag = localname(node.tag)
    block = tag in _BLOCKS
    parts.append(" " if block else "")
    if tag in skip:
        pass
    elif tag == "math":
        alttext = node.get("alttext")
        parts.append(alttext.strip() if alttext else _inline_text(node, _MATH_NOTATION))
    elif tag == "sup":
        parts.append(f"[{_inline_text(node, skip).strip()}]")
    elif tag == "xref":
        parts.append((node.text or "").strip())
        for child in node:
            _inline_node(child, parts, skip)
    else:
        parts.append(node.text or "")
        for child in node:
            _inline_node(child, parts, skip)
    if block:
        parts.append(" ")
    parts.append(node.tail or "")


def _heading(element: ElementTree.Element | None) -> str | None:
    """Return the inline-aware text of ``element`` as a title, or ``None`` when empty."""
    return _strip_title_markup(text(element)) or None if element is not None else None


def _strip_title_markup(title: str) -> str:
    """Return a title as a reader sees it: tags removed and entities resolved.

    A TeX annotation repeats the formula in a second notation, so it is
    dropped. A formula without ``alttext`` becomes a space, because its
    MathML token text reads as a run of symbols a page never prints.
    """
    value = html.unescape(str(title or ""))
    if "<" in value:
        value = _MATH_ANNOTATION_RE.sub("", value)
        # A word often touches the formula, so the edge becomes a space.
        value = _MATH_EDGE_RE.sub(" ", value)
        value = _TITLE_TAG_RE.sub("", value)
    return " ".join(value.split())


# -- article meta -------------------------------------------------------------


def _article_year(meta: ElementTree.Element | None) -> int | None:
    """Return the publication year by ``ppub``, ``collection``, ``pub``, ``epub`` order."""
    dates = _children(meta, "pub-date")
    for wanted in _PUB_DATE_KINDS:
        for date in dates:
            kinds = (date.get("pub-type") or date.get("date-type") or "").lower()
            if wanted in kinds.split():
                year = _int_or_none(_first_text(date, "year"))
                if year is not None:
                    return year
    return (
        next(
            year
            for year in (_int_or_none(_first_text(date, "year")) for date in dates)
            if year is not None
        )
        if dates
        else None
    )


def _abstract_sections(
    abstracts: Iterable[ElementTree.Element], default_lang: str | None
) -> list[JatsSection]:
    """Return one section per ``sec`` of every ``abstract`` and ``trans-abstract``.

    An abstract without ``sec`` children is one section under its own title.
    """
    return [
        JatsSection(
            title=_heading(_first(sec, "title")),
            lang=sec.get(_XML_LANG) or abstract.get(_XML_LANG) or default_lang,
            text=_inline_text(sec, _TITLE_SKIP),
        )
        for abstract in abstracts
        for sec in _children(abstract, "sec") or [abstract]
    ]


def _affiliations(containers: Iterable[ElementTree.Element]) -> list[JatsAff]:
    """Return every ``aff`` under an ``article-meta`` or ``front-stub``, in document order."""
    return [
        _aff(element)
        for container in containers
        for element in _aff_elements(container)
    ]


def _aff_elements(container: ElementTree.Element) -> list[ElementTree.Element]:
    """Return the ``aff`` elements of ``container``.

    An ``aff`` sits directly under the meta, under a contrib group, or inside
    a contributor. ``aff-alternatives`` holds several renditions of one
    affiliation, so only its first ``aff`` counts.
    """
    found: list[ElementTree.Element] = []
    for child in container:
        tag = localname(child.tag)
        if tag == "aff":
            found.append(child)
        elif tag == "aff-alternatives":
            found.extend(_children(child, "aff")[:1])
        elif tag in ("contrib-group", "contrib"):
            found.extend(_aff_elements(child))
    return found


def _aff(element: ElementTree.Element) -> JatsAff:
    """Read one ``aff``. Its label is the ``label`` child, or a leading ``sup`` marker."""
    label = _first_text(element, "label", direct_only=True) or _first_text(
        element, "sup", direct_only=True
    )
    return JatsAff(
        id=element.get("id"),
        label=label or None,
        text=_inline_text(element, _INSTITUTION_SKIP),
        institution_ids=_institution_ids(element),
    )


def _institution_ids(scope: ElementTree.Element) -> dict[str, str]:
    """Map every ``institution-id`` under ``scope`` by its ``institution-id-type``."""
    ids: dict[str, str] = {}
    for node in _named(scope, "institution-id"):
        kind = (node.get("institution-id-type") or "").strip().lower()
        value = _flat(node)
        if kind and value:
            ids[kind] = normalize_ror(value) if kind == "ror" else value
    return ids


def _contrib(element: ElementTree.Element, by_id: dict[str, JatsAff]) -> JatsContrib:
    """Read one ``contrib``. ``by_id`` resolves its ``aff`` xrefs."""
    given = family = prefix = suffix = None
    display = ""
    name = _name_element(element)
    if name is not None:
        if localname(name.tag) == "name":
            given = _part(name, "given-names")
            family = _part(name, "surname")
            prefix = _part(name, "prefix")
            suffix = _part(name, "suffix")
            display = " ".join(part for part in (prefix, given, family, suffix) if part)
        else:
            display = _flat(name)
    orcid: str | None = None
    corresponding = (element.get("corresp") or "").lower() == "yes"
    affiliations: list[JatsAff] = []
    for node in element.iter():
        tag = localname(node.tag)
        if tag == "contrib-id" and orcid is None:
            if (node.get("contrib-id-type") or "").lower() == "orcid":
                orcid = _orcid(_flat(node))
        elif tag == "aff":
            affiliations.append(_aff(node))
        elif tag == "xref":
            ref_type = (node.get("ref-type") or "").lower()
            rid = node.get("rid") or ""
            if ref_type == "corresp":
                corresponding = True
            elif ref_type == "aff" and rid in by_id:
                affiliations.append(by_id[rid])
    return JatsContrib(
        type=(element.get("contrib-type") or "author").lower(),
        given=given,
        family=family,
        prefix=prefix,
        suffix=suffix,
        text=display,
        orcid=orcid,
        corresponding=corresponding,
        affiliations=affiliations,
    )


def _name_element(contrib: ElementTree.Element) -> ElementTree.Element | None:
    """Return the ``name``, ``string-name`` or ``collab`` of ``contrib``, first of any alternatives."""
    for child in contrib:
        tag = localname(child.tag)
        if tag == "name-alternatives":
            alternative = _first(child, "name", "string-name")
            if alternative is not None:
                return alternative
        elif tag in ("name", "string-name", "collab"):
            return child
    return None


def _part(name: ElementTree.Element, part: str) -> str | None:
    """Return the text of one part of a ``name`` element, or ``None``."""
    element = _first(name, part)
    return _flat(element) if element is not None else None


def _orcid(value: str) -> str | None:
    """Return the normalised ORCID iD behind ``value``, or ``None``.

    A resolver URL with a doubled slash, seen in a publisher deposit, defeats
    the prefix strip of ``normalize_orcid``, so the last path segment is
    taken first.
    """
    return normalize_orcid(value.rpartition("/")[2].strip()) or None


# -- funding and supplements --------------------------------------------------


def _funding(groups: Iterable[ElementTree.Element]) -> list[JatsFunding]:
    """Return one entry per ``award-group`` of every ``funding-group``.

    A group without ``award-group`` that names a ``funding-source`` inside
    its statement, as ACS deposits do, yields one entry for the group. A
    statement that names no source yields nothing.
    """
    found: list[JatsFunding] = []
    for group in groups:
        for award in _children(group, "award-group") or [group]:
            sources = _named(award, "funding-source")
            names = [_inline_text(source, _INSTITUTION_SKIP) for source in sources]
            if not any(names):
                continue
            ids: dict[str, str] = {}
            for source in sources:
                ids.update(_institution_ids(source))
            country = next(iter(_named(award, "country")), None)
            found.append(
                JatsFunding(
                    funding_source=next(name for name in names if name),
                    award_ids=[
                        value
                        for element in _named(award, "award-id")
                        if (value := _flat(element))
                    ],
                    institution_ids=ids,
                    country=_flat(country) if country is not None else None,
                )
            )
    return found


def _supplements(blocks: Iterable[ElementTree.Element]) -> list[JatsSupplement]:
    """Return one entry per ``supplementary-material`` block of the document.

    A count of zero is only trustworthy from a document with ``has_body``.
    """
    found: list[JatsSupplement] = []
    for block in blocks:
        href: str | None = None
        mime_types: list[str] = []
        for element in block.iter():
            tag = localname(element.tag)
            if href is None and tag in ("supplementary-material", *_SUPPLEMENT_LINKS):
                href = _href(element)
            if tag in ("supplementary-material", "media"):
                mimetype = element.get("mimetype")
                subtype = element.get("mime-subtype")
                if mimetype and subtype:
                    mime_types.append(f"{mimetype}/{subtype}")
        title = _first_text(block, "title")
        found.append(
            JatsSupplement(
                id=block.get("id"),
                label=_first_text(block, "label", direct_only=True) or title or None,
                href=href,
                mime_types=mime_types,
                text=_inline_text(block, _LABEL_SKIP),
            )
        )
    return found


# -- references ---------------------------------------------------------------


def _references(ref_lists: Iterable[ElementTree.Element]) -> list[ReferenceInput]:
    """Return one :class:`ReferenceInput` per ``ref`` of every ``ref-list``.

    Each list contributes its direct ``ref`` children only, so a nested list
    is not read twice. A ``ref`` with neither a DOI nor a title falls back to
    :func:`~bibliofabric.references.models.parse_citation` on its text, and a
    ``ref`` that still has neither is skipped: the checker has nothing to
    match it by.
    """
    found: list[ReferenceInput] = []
    for container in ref_lists:
        for ref in _children(container, "ref"):
            reference = _reference(ref)
            if reference is not None:
                found.append(reference)
    return found


def _reference(ref: ElementTree.Element) -> ReferenceInput | None:
    """Read one ``ref``, or return ``None`` when it holds no DOI and no title."""
    citations = [child for child in ref if localname(child.tag) in _CITATIONS]
    # A ref with both kinds carries the citation twice; the typeset one wins.
    typeset = [citation for citation in citations if _is_typeset(citation)]
    chosen = typeset or [
        citation
        for citation in citations
        if localname(citation.tag) != "mixed-citation"
    ]
    if not chosen:
        return _fallback(_inline_text(ref, _LABEL_SKIP))
    citation = chosen[0]
    doi = _doi(citation)
    title = _reference_title(citation)
    if not doi and not title:
        return _fallback(text(citation))
    source = _first(citation, "source")
    volume = _first(citation, "volume")
    return ReferenceInput(
        doi=doi,
        title=title,
        authors=_person_names(citation),
        year=_int_or_none(_first_text(citation, "year")),
        venue=text(source) or None if source is not None else None,
        volume=text(volume) or None if volume is not None else None,
        pages=_pages(citation),
    )


def _fallback(citation_text: str) -> ReferenceInput | None:
    """Parse ``citation_text`` as a printed citation, or return ``None`` when it yields nothing."""
    try:
        return parse_citation(citation_text)
    except ValueError:
        return None


def _is_typeset(citation: ElementTree.Element) -> bool:
    """Return whether ``citation`` is a ``mixed-citation`` whose punctuation is in the XML.

    Some publishers tag a mixed-citation field by field with nothing between
    the fields; read verbatim, that runs ``SmithJ2020Title`` together.
    """
    if localname(citation.tag) != "mixed-citation":
        return False
    return bool((citation.text or "").strip()) or any(
        (child.tail or "").strip() for child in citation
    )


def _reference_title(citation: ElementTree.Element) -> str | None:
    """Return the article, chapter or part title without its trailing period."""
    element = next(
        iter(_named(citation, "article-title", "chapter-title", "part-title")), None
    )
    if element is None:
        return None
    return text(element).strip().removesuffix(".").strip() or None


def _doi(citation: ElementTree.Element) -> str | None:
    """Return the DOI of ``citation`` from its ``pub-id``, else from a link that holds one."""
    for element in _named(citation, "pub-id"):
        if (element.get("pub-id-type") or "").lower() == "doi":
            return normalize_doi(_flat(element)) or None
    for element in _named(citation, "ext-link", "uri"):
        href = _href(element)
        if href and is_doi(href):
            return normalize_doi(href)
    return None


def _person_names(citation: ElementTree.Element) -> tuple[str, ...]:
    """Return the authors of ``citation``; an editor group does not count."""
    groups = _named(citation, "person-group") or [citation]
    return tuple(
        value
        for group in groups
        if (group.get("person-group-type") or "author").lower() != "editor"
        for name in group
        if localname(name.tag) in ("name", "string-name", "collab", "name-alternatives")
        if (value := _person_name(name))
    )


def _person_name(name: ElementTree.Element) -> str:
    """Return one person as ``Family, Given Suffix``, or a group under its own name.

    The comma keeps initials such as ``SE`` out of the family name when the
    checker splits the string.
    """
    tag = localname(name.tag)
    if tag == "name-alternatives":
        first = _first(name, "name", "string-name")
        return _person_name(first) if first is not None else ""
    if tag != "name":
        return _flat(name)
    family = _part(name, "surname")
    given = _part(name, "given-names")
    value = ", ".join(part for part in (family, given) if part)
    suffix = _part(name, "suffix")
    return f"{value} {suffix}" if suffix else value


def _pages(citation: ElementTree.Element) -> str | None:
    """Return ``fpage-lpage`` as Crossref prints ``page``, or the ``elocation-id``.

    The checker compares page strings as they are, and Crossref joins the
    first and the last page with a hyphen.
    """
    first = _first_text(citation, "fpage")
    last = _first_text(citation, "lpage")
    if first and last and first != last:
        return f"{first}-{last}"
    return first or _first_text(citation, "elocation-id") or None


def _int_or_none(value: str) -> int | None:
    try:
        return int(value) if value else None
    except ValueError:
        return None


__all__ = [
    "JatsAff",
    "JatsArticle",
    "JatsContrib",
    "JatsFunding",
    "JatsSection",
    "JatsSupplement",
    "localname",
    "parse_jats",
    "text",
]
