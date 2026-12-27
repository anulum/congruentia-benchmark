# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — the shipped JSON Schema beside the catalogue verifier
"""Hold the shipped JSON Schema to the repository's copy and to the verifier's refusals."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, get_args

import pytest
from jsonschema import Draft202012Validator

from catalogue_documents import deleting, encode, make_document, setting
from congruentia_benchmark.catalogue import (
    FIELDS,
    SCHEMA_ID,
    CatalogueError,
    RefusalCode,
    parse_catalogue,
)

ROOT = Path(__file__).resolve().parents[1]


def test_packaged_schema_equals_repository_schema() -> None:
    """Keep the packaged schema byte-identical to the repository's schema."""
    repository = ROOT / "schemas" / f"{SCHEMA_ID}.schema.json"
    packaged = (
        ROOT
        / "src"
        / "congruentia_benchmark"
        / "schemas"
        / "units_and_windows_catalogue.v1.schema.json"
    )
    assert packaged.read_bytes() == repository.read_bytes()
    schema = json.loads(repository.read_text(encoding="utf-8"))
    assert schema["$id"] == SCHEMA_ID
    assert sorted(schema["properties"]["rows"]["items"]["properties"]["field"]["enum"]) == sorted(
        FIELDS
    )


def test_the_reference_names_every_refusal_code() -> None:
    """Keep the table of the catalogue reference equal to the codes the package declares."""
    page = (ROOT / "docs" / "api" / "catalogue.md").read_text(encoding="utf-8")
    strict, own = get_args(RefusalCode.__value__)
    declared = sorted([*get_args(strict.__value__), *get_args(own)])
    assert re.findall(r"^\| `(\w+)` \|", page, re.MULTILINE) == declared


def test_json_schema_agrees_with_the_verifier() -> None:
    """Validate the synthetic catalogue with the JSON Schema and reject shape violations both ways."""
    schema = json.loads((ROOT / "schemas" / f"{SCHEMA_ID}.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    Draft202012Validator.check_schema(schema)
    assert list(validator.iter_errors(make_document())) == []
    for change in (
        setting(("rows", 0, "field"), "notes"),
        setting(("rows", 0, "source", "path"), "private/x.md"),
        setting(("domains", 0, "evidence_sha256"), None),
        setting(("domains", 1, "status"), "approved"),
        setting(("edition",), "1.0"),
        deleting("rows"),
    ):
        document = make_document()
        change(document)
        assert list(validator.iter_errors(document)) != []
        with pytest.raises(CatalogueError):
            parse_catalogue(encode(document))


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("rows", 0, "text"), "   "),
        (("rows", 0, "text"), "﻿"),
        (("rows", 0, "text"), "\x1c"),
        (("rows", 0, "field_label"), ""),
        (("rows", 0, "field_label"), " \t"),
        (("rows", 0, "case_kind"), "---"),
        (("rows", 0, "case_kind"), "\u212a"),
        (("rows", 0, "case_kind"), "\u0130"),
        (("rows", 0, "row_id"), ""),
        (("rows", 0, "row_id"), "alpha-domain/lattice-sweep-exact-/observables"),
    ],
)
def test_the_schema_refuses_what_the_verifier_refuses(path: tuple[Any, ...], value: str) -> None:
    """Keep the shipped JSON Schema from admitting rows the verifier refuses."""
    schema = json.loads((ROOT / "schemas" / f"{SCHEMA_ID}.schema.json").read_text(encoding="utf-8"))
    document = make_document()
    setting(path, value)(document)
    assert list(Draft202012Validator(schema).iter_errors(document)) != []
    with pytest.raises(CatalogueError):
        parse_catalogue(encode(document))


#: What a schema cannot compare: the digest of a text with the text.
BEYOND = {"row_text_digest_mismatch"}


def _schema() -> Draft202012Validator:
    """Return a validator of the repository's schema."""
    path = ROOT / "schemas" / f"{SCHEMA_ID}.schema.json"
    return Draft202012Validator(json.loads(path.read_text(encoding="utf-8")))


def _places(value: Any, path: tuple[Any, ...] = ()) -> list[tuple[tuple[Any, ...], Any]]:
    """Return every value inside a document with its path, the document first."""
    parts: Any = ()
    if isinstance(value, dict):
        parts = value.items()
    elif isinstance(value, list):
        parts = enumerate(value)
    return [(path, value), *(one for name, part in parts for one in _places(part, (*path, name)))]


def test_a_line_feed_at_the_end_changes_the_answer_of_neither() -> None:
    """Refuse in both a name, number or digest that a line feed follows; both take it after a text."""
    schema, free = _schema(), set()
    for path, value in _places(make_document()):
        if not isinstance(value, str):
            continue
        document = make_document()
        setting(path, f"{value}\n")(document)
        try:
            parse_catalogue(encode(document))
        except CatalogueError as error:
            assert schema.is_valid(document) == (error.code in BEYOND), (path, error.code)
        else:
            assert schema.is_valid(document), path
            free.add(path[-1])
    assert free == {"case_kind", "field_label"}


def test_both_close_every_object() -> None:
    """Refuse a catalogue without any one of its members, or with one more in any object."""
    schema, seen = _schema(), 0
    for path, value in _places(make_document()):
        if not isinstance(value, dict):
            continue
        for change in (
            setting((*path, "further"), None),
            *(deleting(*path, name) for name in value),
        ):
            document = make_document()
            change(document)
            assert not schema.is_valid(document), path
            with pytest.raises(CatalogueError):
                parse_catalogue(encode(document))
            seen += 1
    assert seen > 40
