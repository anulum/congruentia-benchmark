# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — units-and-windows catalogue
"""Verify a units-and-windows catalogue and the records that cite its rows.

Each domain states, in its own words, the observables, unit of independence, nesting,
validity window, invalidating conditions, reference kinds, denominators, uncertainty
and rights of its case kinds. The catalogue keeps every statement verbatim as one row
with a stable ``row_id`` and the digest of its text and source. A record cites rows by
id under the catalogue's digest. A record that restates a row's text, or carries any
other content in its citation, is refused: the domain decides and the record only
points.

The catalogue file must be its own RFC 8785 serialisation, so the file digest and the
catalogue digest are one identity.

Examples
--------
A catalogue with one signed-off domain and one row, written in its canonical form:

>>> import hashlib, json
>>> text = "Energy per site, in J."
>>> row = {
...     "row_id": "alpha/lattice-sweep/observables",
...     "domain": "alpha",
...     "case_kind": "Lattice sweep",
...     "field": "observables",
...     "field_label": "**observables**",
...     "text": text,
...     "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
...     "source": {"sha256": "5" * 64, "line": 1},
... }
>>> document = {
...     "schema": SCHEMA_ID,
...     "catalogue_id": "units-and-windows",
...     "edition": "0.1.0",
...     "domains": [{"domain": "alpha", "status": "signed_off", "evidence_sha256": "e" * 64}],
...     "rows": [row],
... }
>>> data = json.dumps(document, sort_keys=True, separators=(",", ":")).encode()
>>> catalogue = parse_catalogue(data)
>>> catalogue.catalogue_sha256 == hashlib.sha256(data).hexdigest()
True
>>> catalogue.row("alpha/lattice-sweep/observables").text
'Energy per site, in J.'

A record cites the row by its id under the catalogue's digest, and restating the row's
text in the citation is refused:

>>> block = {"catalogue_sha256": catalogue.catalogue_sha256, "row_ids": [row["row_id"]]}
>>> [cited.row_id for cited in verify_citation(catalogue, block).rows]
['alpha/lattice-sweep/observables']
>>> verify_citation(catalogue, {**block, "text": text})
Traceback (most recent call last):
...
congruentia_benchmark.catalogue.CatalogueError: row_restated: the citation restates a catalogue row

The same bytes read from a file, and verified by the command:

>>> import io, tempfile
>>> from pathlib import Path
>>> with tempfile.TemporaryDirectory() as folder:
...     path = Path(folder) / "catalogue.json"
...     size = path.write_bytes(data)
...     loaded = load_catalogue(path)
...     report = io.StringIO()
...     code = main(["verify", str(path)], output=report)
>>> loaded == catalogue, code, json.loads(report.getvalue())["status"]
(True, 0, 'verified')
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import stat
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TextIO

from congruentia_benchmark._strict_json import (
    JsonValue,
    StrictJsonCode,
    StrictJsonError,
    canonical_bytes,
    parse_strict,
)

__all__ = [
    "Catalogue",
    "CatalogueError",
    "CatalogueRow",
    "Citation",
    "DomainSignOff",
    "SourceReference",
    "case_kind_slug",
    "load_catalogue",
    "main",
    "parse_catalogue",
    "verify_citation",
]

SCHEMA_ID = "congruentia_benchmark.units_and_windows_catalogue.v1"
MAX_CATALOGUE_BYTES = 4 * 1024 * 1024
MAX_CITATION_BYTES = 1024 * 1024
MAX_SLUG_LENGTH = 60
FIELDS = frozenset(
    {
        "calibration_unit",
        "denominators",
        "invalidating_conditions",
        "nesting",
        "nominal_coverage_level",
        "observables",
        "rank_rule",
        "reference_kinds",
        "rights",
        "source_authority",
        "uncertainty",
        "unit_of_independence",
        "validity_window",
    }
)

_HEX64 = re.compile(r"[0-9a-f]{64}")
_NAME = re.compile(r"[a-z][a-z0-9-]{0,63}")
_EDITION = re.compile(r"(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})")
_SLUG_SEPARATOR = re.compile(r"[^a-z0-9]+")
# The JSON Schema asks for the same. ``str.lower`` turns U+212A and U+0130 into an ASCII letter, so a
# label of these alone would have a slug and still be refused by the schema.
_SLUG_CHARACTER = re.compile(r"[A-Za-z0-9]")
# The characters that count as blank in a row's text and field label: the union of what Python's
# ``str.isspace`` and ECMAScript's ``\s`` treat as white space. The JSON Schema uses the same class,
# so the verifier and the schema agree on which text is blank.
BLANK_CHARACTERS = (
    "\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005"
    "\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)
_NOT_BLANK = re.compile("[^" + re.escape(BLANK_CHARACTERS) + "]")

type RefusalCode = (
    StrictJsonCode
    | Literal[
        "catalogue_digest_mismatch",
        "document_not_canonical",
        "domain_duplicate",
        "domain_not_signed_off",
        "domain_without_rows",
        "domains_not_in_canonical_order",
        "duplicate_row_citation",
        "empty_citation",
        "empty_text",
        "field_not_catalogued",
        "invalid_value",
        "missing_field",
        "not_regular_file",
        "row_domain_undeclared",
        "row_id_duplicate",
        "row_id_mismatch",
        "row_restated",
        "row_text_digest_mismatch",
        "rows_not_in_canonical_order",
        "sign_off_inconsistent",
        "unexpected_field",
        "unknown_row_id",
        "wrong_schema",
        "wrong_type",
    ]
)


class CatalogueError(ValueError):
    """Refusal of a catalogue or a citation, with a stable code.

    Parameters
    ----------
    code : RefusalCode
        Stable refusal code.
    detail : str
        Bounded context naming the location, never the refused content.

    Examples
    --------
    >>> error = CatalogueError("unknown_row_id", "a cited row id is not in the catalogue")
    >>> error.code
    'unknown_row_id'
    >>> str(error)
    'unknown_row_id: a cited row id is not in the catalogue'
    """

    def __init__(self, code: RefusalCode, detail: str) -> None:
        super().__init__(code, detail)
        self.code: RefusalCode = code
        self.detail = detail

    def __str__(self) -> str:
        """Return the code and the detail in one line."""
        return f"{self.code}: {self.detail}"


@dataclass(frozen=True, slots=True)
class SourceReference:
    """The domain document a row was extracted from, by digest and line only."""

    sha256: str
    line: int


@dataclass(frozen=True, slots=True)
class CatalogueRow:
    """One verbatim domain statement."""

    row_id: str
    domain: str
    case_kind: str
    field: str
    field_label: str
    text: str
    text_sha256: str
    source: SourceReference


@dataclass(frozen=True, slots=True)
class DomainSignOff:
    """A domain's sign-off of its rows, with the digest of its sign-off evidence."""

    domain: str
    status: Literal["signed_off", "pending"]
    evidence_sha256: str | None


@dataclass(frozen=True, slots=True)
class Catalogue:
    """A catalogue edition; one that :func:`parse_catalogue` returns is verified."""

    catalogue_id: str
    edition: str
    catalogue_sha256: str
    domains: tuple[DomainSignOff, ...]
    rows: tuple[CatalogueRow, ...]

    def row(self, row_id: str) -> CatalogueRow:
        """Return the row with this id.

        Parameters
        ----------
        row_id : str
            A row id of this catalogue.

        Returns
        -------
        CatalogueRow
            The row.

        Raises
        ------
        CatalogueError
            ``unknown_row_id`` when the catalogue has no such row.
        """
        for candidate in self.rows:
            if candidate.row_id == row_id:
                return candidate
        raise CatalogueError("unknown_row_id", "a cited row id is not in the catalogue")


@dataclass(frozen=True, slots=True)
class Citation:
    """A verified citation: the catalogue digest and the cited rows, in citation order."""

    catalogue_sha256: str
    rows: tuple[CatalogueRow, ...]


def case_kind_slug(case_kind: str) -> str:
    """Return the row-id slug of a case kind.

    Parameters
    ----------
    case_kind : str
        The domain's case-kind label.

    Returns
    -------
    str
        Lowercase ASCII letters and digits joined by single hyphens, stripped, cut
        to ``MAX_SLUG_LENGTH`` characters and stripped again, so it never ends in a hyphen.

    Examples
    --------
    >>> case_kind_slug("Circuit simulation (FIELDS, ANALOG)")
    'circuit-simulation-fields-analog'
    >>> case_kind_slug("  --Timing run--  ")
    'timing-run'
    """
    return _SLUG_SEPARATOR.sub("-", case_kind.lower()).strip("-")[:MAX_SLUG_LENGTH].rstrip("-")


def _closed(value: JsonValue, required: frozenset[str], where: str) -> dict[str, JsonValue]:
    if not isinstance(value, dict):
        raise CatalogueError("wrong_type", f"{where} must be an object")
    missing = required - value.keys()
    if missing:
        raise CatalogueError("missing_field", f"{where} lacks {sorted(missing)[0]}")
    if value.keys() - required:
        raise CatalogueError("unexpected_field", f"{where} has an unexpected field")
    return value


def _text(value: JsonValue, where: str) -> str:
    if not isinstance(value, str):
        raise CatalogueError("wrong_type", f"{where} must be a string")
    return value


def _matching(value: JsonValue, pattern: re.Pattern[str], where: str) -> str:
    text = _text(value, where)
    if pattern.fullmatch(text) is None:
        raise CatalogueError("invalid_value", f"{where} has an invalid form")
    return text


def _array(value: JsonValue, where: str) -> list[JsonValue]:
    if not isinstance(value, list):
        raise CatalogueError("wrong_type", f"{where} must be an array")
    return value


def _sign_off(value: JsonValue, where: str) -> DomainSignOff:
    entry = _closed(value, frozenset({"domain", "status", "evidence_sha256"}), where)
    domain = _matching(entry["domain"], _NAME, f"{where}.domain")
    status = entry["status"]
    evidence = entry["evidence_sha256"]
    if status == "signed_off":
        return DomainSignOff(
            domain, "signed_off", _matching(evidence, _HEX64, f"{where}.evidence_sha256")
        )
    if status == "pending":
        if evidence is not None:
            raise CatalogueError("sign_off_inconsistent", f"{where} is pending but names evidence")
        return DomainSignOff(domain, "pending", None)
    raise CatalogueError("invalid_value", f"{where}.status is not signed_off or pending")


def _source(value: JsonValue, where: str) -> SourceReference:
    entry = _closed(value, frozenset({"sha256", "line"}), where)
    line = entry["line"]
    if type(line) is not int:
        raise CatalogueError("wrong_type", f"{where}.line must be an integer")
    if line < 1:
        raise CatalogueError("invalid_value", f"{where}.line must be positive")
    return SourceReference(_matching(entry["sha256"], _HEX64, f"{where}.sha256"), line)


_ROW_FIELDS = frozenset(
    {"row_id", "domain", "case_kind", "field", "field_label", "text", "text_sha256", "source"}
)


def _row(value: JsonValue, where: str) -> CatalogueRow:
    entry = _closed(value, _ROW_FIELDS, where)
    domain = _matching(entry["domain"], _NAME, f"{where}.domain")
    case_kind = _text(entry["case_kind"], f"{where}.case_kind")
    field = _text(entry["field"], f"{where}.field")
    if field not in FIELDS:
        raise CatalogueError("field_not_catalogued", f"{where}.field is not a catalogue field")
    if _SLUG_CHARACTER.search(case_kind) is None:
        raise CatalogueError("invalid_value", f"{where}.case_kind has no slug characters")
    row_id = _text(entry["row_id"], f"{where}.row_id")
    if row_id != f"{domain}/{case_kind_slug(case_kind)}/{field}":
        raise CatalogueError("row_id_mismatch", f"{where}.row_id is not domain/case-kind/field")
    text = _text(entry["text"], f"{where}.text")
    if not _NOT_BLANK.search(text):
        raise CatalogueError("empty_text", f"{where}.text is empty")
    field_label = _text(entry["field_label"], f"{where}.field_label")
    if not _NOT_BLANK.search(field_label):
        raise CatalogueError("empty_text", f"{where}.field_label is empty")
    text_sha256 = _matching(entry["text_sha256"], _HEX64, f"{where}.text_sha256")
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != text_sha256:
        raise CatalogueError("row_text_digest_mismatch", f"{where}.text differs from its digest")
    return CatalogueRow(
        row_id=row_id,
        domain=domain,
        case_kind=case_kind,
        field=field,
        field_label=field_label,
        text=text,
        text_sha256=text_sha256,
        source=_source(entry["source"], f"{where}.source"),
    )


def _strict(data: bytes, max_bytes: int) -> JsonValue:
    try:
        return parse_strict(data, max_bytes=max_bytes)
    except StrictJsonError as error:
        raise CatalogueError(error.code, error.detail) from None


def _domains(value: JsonValue) -> tuple[DomainSignOff, ...]:
    """Return the domain entries, refusing a repeated domain and any other order than sorted."""
    domains = tuple(
        _sign_off(item, f"catalogue.domains[{index}]")
        for index, item in enumerate(_array(value, "catalogue.domains"))
    )
    names = [entry.domain for entry in domains]
    if len(set(names)) != len(names):
        raise CatalogueError("domain_duplicate", "catalogue.domains repeats a domain")
    if names != sorted(names):
        raise CatalogueError("domains_not_in_canonical_order", "catalogue.domains is not sorted")
    return domains


def _rows(value: JsonValue) -> tuple[CatalogueRow, ...]:
    """Return the rows, refusing a repeated row id and any other order than sorted by id."""
    rows = tuple(
        _row(item, f"catalogue.rows[{index}]")
        for index, item in enumerate(_array(value, "catalogue.rows"))
    )
    ids = [row.row_id for row in rows]
    if len(set(ids)) != len(ids):
        raise CatalogueError("row_id_duplicate", "catalogue.rows repeats a row id")
    if ids != sorted(ids):
        raise CatalogueError(
            "rows_not_in_canonical_order", "catalogue.rows is not sorted by row_id"
        )
    return rows


def _check_coverage(domains: tuple[DomainSignOff, ...], rows: tuple[CatalogueRow, ...]) -> None:
    """Refuse a row of an undeclared domain and a declared domain without rows."""
    declared = {entry.domain for entry in domains}
    for index, row in enumerate(rows):
        if row.domain not in declared:
            raise CatalogueError(
                "row_domain_undeclared", f"catalogue.rows[{index}] names an undeclared domain"
            )
    covered = {row.domain for row in rows}
    for entry in domains:
        if entry.domain not in covered:
            raise CatalogueError("domain_without_rows", "a declared domain has no rows")


def parse_catalogue(data: bytes) -> Catalogue:
    """Verify catalogue bytes and return the catalogue.

    Parameters
    ----------
    data : bytes
        The exact received catalogue file.

    Returns
    -------
    Catalogue
        The verified catalogue, whose ``catalogue_sha256`` is the SHA-256 of ``data``.

    Raises
    ------
    CatalogueError
        For any strict JSON refusal, non-canonical bytes, a schema violation, a
        row whose id or text digest does not hold, rows or domains out of
        canonical order, duplicates, undeclared domains or domains without rows.

    Examples
    --------
    A complete catalogue is in the module example. Bytes that are not one JSON value
    are refused before any rule of the catalogue is applied:

    >>> parse_catalogue(b"not json")
    Traceback (most recent call last):
    ...
    congruentia_benchmark.catalogue.CatalogueError: not_json: the document is not one JSON value
    """
    document = _closed(
        _strict(data, MAX_CATALOGUE_BYTES),
        frozenset({"schema", "catalogue_id", "edition", "domains", "rows"}),
        "catalogue",
    )
    if canonical_bytes(document) != data:
        raise CatalogueError("document_not_canonical", "the file is not its RFC 8785 form")
    if document["schema"] != SCHEMA_ID:
        raise CatalogueError("wrong_schema", f"catalogue.schema is not {SCHEMA_ID}")
    catalogue_id = _matching(document["catalogue_id"], _NAME, "catalogue.catalogue_id")
    edition = _matching(document["edition"], _EDITION, "catalogue.edition")
    domains = _domains(document["domains"])
    rows = _rows(document["rows"])
    _check_coverage(domains, rows)
    return Catalogue(
        catalogue_id=catalogue_id,
        edition=edition,
        catalogue_sha256=hashlib.sha256(data).hexdigest(),
        domains=domains,
        rows=rows,
    )


# A symbolic link is not followed, and a socket cannot be opened at all.
_NOT_REGULAR: dict[int | None, str] = {
    errno.ELOOP: "the input path is a symbolic link",
    errno.ENXIO: "the input path is not a regular file",
}


def _read_regular(path: Path, max_bytes: int) -> bytes:
    """Read at most ``max_bytes + 1`` bytes of one regular file, refusing links and non-files.

    The caller's parser refuses content longer than ``max_bytes``.
    """
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as error:
        reason = _NOT_REGULAR.get(error.errno)
        if reason is None:
            raise
        raise CatalogueError("not_regular_file", reason) from error
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise CatalogueError("not_regular_file", "the input path is not a regular file")
        handle = os.fdopen(descriptor, "rb")
    except BaseException:
        os.close(descriptor)
        raise
    with handle:
        return handle.read(max_bytes + 1)


def load_catalogue(path: Path) -> Catalogue:
    """Read and verify a catalogue file.

    Parameters
    ----------
    path : Path
        A regular catalogue file. A path that is itself a symbolic link is refused; a link among
        the folders before it is followed.

    Returns
    -------
    Catalogue
        The verified catalogue.

    Notes
    -----
    A link, a non-regular file, oversize content and every refusal of
    :func:`parse_catalogue` raise ``CatalogueError``. A file that cannot be opened or
    read raises ``OSError``.

    Examples
    --------
    A directory is not a catalogue file:

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as folder:
    ...     load_catalogue(Path(folder))
    Traceback (most recent call last):
    ...
    congruentia_benchmark.catalogue.CatalogueError: not_regular_file: the input path is not a regular file
    """
    return parse_catalogue(_read_regular(path, MAX_CATALOGUE_BYTES))


_CITATION_FIELDS = frozenset({"catalogue_sha256", "row_ids"})
# Separates strings that are searched together. The text of a verified row never holds a lone surrogate, so
# no text is found across two strings.
_BETWEEN_STRINGS = "\ud800"


def _strings(value: JsonValue) -> Iterator[str]:
    """Yield every string of a JSON value: keys and values at any depth."""
    stack: list[JsonValue] = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            yield item
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())


def _listed_strings(value: JsonValue) -> Iterator[str]:
    """Yield the string itself, or every string of a list at any depth; objects are not read."""
    stack: list[JsonValue] = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            yield item
        elif isinstance(item, list):
            stack.extend(item)


def _restates(value: JsonValue, catalogue: Catalogue) -> bool:
    """Report whether a citation carries a row's text.

    The two citation fields are compared exactly, and a row id of the catalogue is never a
    restatement, even when it is also the text of some row. Everything else (keys and values at any
    depth) restates a row when a string contains a row's text.
    """
    texts = {row.text for row in catalogue.rows}
    row_ids = {row.row_id for row in catalogue.rows}
    members: list[JsonValue] = []
    other = value
    if isinstance(value, dict):
        # A text of a row in any other field is found below as well.
        members = list(value.values())
        other = {key: item for key, item in value.items() if key not in _CITATION_FIELDS}
    listed = (string for item in members for string in _listed_strings(item))
    if any(string in texts and string not in row_ids for string in listed):
        return True
    strings = _BETWEEN_STRINGS.join(_strings(other))
    return any(text in strings for text in texts)


def verify_citation(catalogue: Catalogue, citation: JsonValue) -> Citation:
    """Verify that a record's citation block only points at signed-off rows.

    Parameters
    ----------
    catalogue : Catalogue
        The verified catalogue the record names.
    citation : JsonValue
        The record's block ``{"catalogue_sha256": ..., "row_ids": [...]}``.

    Returns
    -------
    Citation
        The catalogue digest and the cited rows, in citation order.

    Raises
    ------
    CatalogueError
        ``row_restated`` when a string of the two fields is a row's text or any other key or value
        contains one, ``unexpected_field`` for any other extra content, ``catalogue_digest_mismatch`` for another
        catalogue, ``empty_citation``, ``duplicate_row_citation``,
        ``unknown_row_id``, ``domain_not_signed_off`` and the shape refusals.

    Examples
    --------
    The module example verifies a citation. A block that names another catalogue is
    refused:

    >>> empty = Catalogue("units-and-windows", "0.1.0", "0" * 64, (), ())
    >>> verify_citation(empty, {"catalogue_sha256": "f" * 64, "row_ids": []})
    Traceback (most recent call last):
    ...
    congruentia_benchmark.catalogue.CatalogueError: catalogue_digest_mismatch: the citation names another catalogue
    """
    if _restates(citation, catalogue):
        raise CatalogueError("row_restated", "the citation restates a catalogue row")
    block = _closed(citation, frozenset({"catalogue_sha256", "row_ids"}), "citation")
    digest = _matching(block["catalogue_sha256"], _HEX64, "citation.catalogue_sha256")
    if digest != catalogue.catalogue_sha256:
        raise CatalogueError("catalogue_digest_mismatch", "the citation names another catalogue")
    ids = _array(block["row_ids"], "citation.row_ids")
    if not ids:
        raise CatalogueError("empty_citation", "citation.row_ids is empty")
    signed = {entry.domain for entry in catalogue.domains if entry.status == "signed_off"}
    known = {row.row_id: row for row in catalogue.rows}
    rows: list[CatalogueRow] = []
    seen: set[str] = set()
    for index, item in enumerate(ids):
        row_id = _text(item, f"citation.row_ids[{index}]")
        if row_id in seen:
            raise CatalogueError(
                "duplicate_row_citation", f"citation.row_ids[{index}] repeats a row"
            )
        seen.add(row_id)
        row = known.get(row_id) or catalogue.row(row_id)
        if row.domain not in signed:
            raise CatalogueError(
                "domain_not_signed_off", f"citation.row_ids[{index}] is not signed off"
            )
        rows.append(row)
    return Citation(digest, tuple(rows))


_USAGE = (
    "usage: congruentia-benchmark catalogue verify CATALOGUE\n"
    "       congruentia-benchmark catalogue cite CATALOGUE CITATION\n"
    "Exit 0 verified, 2 refused, 3 unavailable input, 4 invalid invocation.\n"
)


def _emit(output: TextIO, text: str, code: int) -> int:
    """Write and flush one report; a destination that fails turns the exit code into 3 or higher."""
    try:
        output.write(text)
        output.flush()
    except (OSError, ValueError):
        return max(3, code)
    return code


def _report(output: TextIO, payload: dict[str, JsonValue], code: int) -> int:
    return _emit(
        output,
        json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        code,
    )


def main(argv: Sequence[str] | None = None, *, output: TextIO | None = None) -> int:
    """Run the catalogue command and print one JSON report.

    Parameters
    ----------
    argv : Sequence[str] | None
        ``verify CATALOGUE`` or ``cite CATALOGUE CITATION``; the process
        arguments when omitted. ``--help``, alone or after ``verify`` or ``cite``, prints
        usage.
    output : TextIO | None
        Report destination, defaulting to standard output.

    Returns
    -------
    int
        Zero when verified, 2 for a refusal, 3 for an unavailable input or a report that cannot
        be written and 4 for an invalid invocation. Help exits zero.

    Examples
    --------
    The module example verifies a catalogue file. A missing argument is an invalid
    invocation:

    >>> import io
    >>> report = io.StringIO()
    >>> main(["verify"], output=report)
    4
    >>> print(report.getvalue(), end="")
    {"code": "invalid_arguments", "status": "invalid_invocation"}
    """
    stream = sys.stdout if output is None else output
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[-1:] in (["--help"], ["-h"]) and arguments[:-1] in ([], ["verify"], ["cite"]):
        return _emit(stream, _USAGE, 0)
    if not (
        (len(arguments) == 2 and arguments[0] == "verify")
        or (len(arguments) == 3 and arguments[0] == "cite")
    ):
        return _report(stream, {"status": "invalid_invocation", "code": "invalid_arguments"}, 4)
    try:
        catalogue = load_catalogue(Path(arguments[1]))
        if arguments[0] == "verify":
            return _report(
                stream,
                {
                    "catalogue_id": catalogue.catalogue_id,
                    "catalogue_sha256": catalogue.catalogue_sha256,
                    "domains": [entry.domain for entry in catalogue.domains],
                    "edition": catalogue.edition,
                    "rows": len(catalogue.rows),
                    "status": "verified",
                },
                0,
            )
        citation = verify_citation(
            catalogue,
            _strict(_read_regular(Path(arguments[2]), MAX_CITATION_BYTES), MAX_CITATION_BYTES),
        )
    except CatalogueError as error:
        return _report(stream, {"status": "refused", "code": error.code, "detail": error.detail}, 2)
    except OSError:
        return _report(stream, {"status": "unavailable", "code": "input_unavailable"}, 3)
    return _report(
        stream,
        {
            "catalogue_sha256": citation.catalogue_sha256,
            "row_ids": [row.row_id for row in citation.rows],
            "status": "verified",
        },
        0,
    )
