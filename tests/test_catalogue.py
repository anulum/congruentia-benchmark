# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — units-and-windows catalogue behaviour
"""Exercise catalogue verification, citations and the command on real files.

The catalogue here is synthetic: two invented domains with invented statements. The
signed domain catalogue is a separate private data package and is never part of the
repository.
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from congruentia_benchmark import __version__
from congruentia_benchmark._strict_json import JsonValue, canonical_bytes
from congruentia_benchmark.catalogue import (
    BLANK_CHARACTERS,
    FIELDS,
    MAX_CATALOGUE_BYTES,
    MAX_SLUG_LENGTH,
    SCHEMA_ID,
    Catalogue,
    CatalogueError,
    case_kind_slug,
    load_catalogue,
    main,
    parse_catalogue,
    verify_citation,
)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = "e" * 64


def make_row(domain: str, case_kind: str, field: str, text: str, line: int = 1) -> dict[str, Any]:
    """Build one row whose id and text digest hold."""
    return {
        "row_id": f"{domain}/{case_kind_slug(case_kind)}/{field}",
        "domain": domain,
        "case_kind": case_kind,
        "field": field,
        "field_label": f"**{field}**",
        "text": text,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "source": {"sha256": "5" * 64, "line": line},
    }


def make_document(rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Build a valid synthetic catalogue document in canonical order."""
    if rows is None:
        rows = [
            make_row(
                "alpha-domain", "Lattice sweep (exact)", "observables", "Energy per site, in J."
            ),
            make_row("alpha-domain", "Lattice sweep (exact)", "unit_of_independence", "One seed."),
            make_row(
                "beta-domain", "Timing run", "denominators", "Completed passes ≥ 3 of 5 – stated."
            ),
            make_row("beta-domain", "Timing run", "rights", 'Quote "as is"; line\nbreak.'),
        ]
    domains = sorted({row["domain"] for row in rows})
    return {
        "schema": SCHEMA_ID,
        "catalogue_id": "units-and-windows",
        "edition": "0.1.0",
        "domains": [
            {"domain": name, "status": "signed_off", "evidence_sha256": EVIDENCE}
            for name in domains
        ],
        "rows": sorted(rows, key=lambda row: str(row["row_id"])),
    }


def encode(document: dict[str, Any]) -> bytes:
    """Return the canonical bytes of a document."""
    return canonical_bytes(document)


def refusal(data: bytes) -> str:
    """Return the refusal code for catalogue bytes."""
    with pytest.raises(CatalogueError) as error:
        parse_catalogue(data)
    return error.value.code


@pytest.fixture
def catalogue() -> Catalogue:
    """Return the verified synthetic catalogue."""
    return parse_catalogue(encode(make_document()))


def test_valid_catalogue(catalogue: Catalogue) -> None:
    """Verify the synthetic catalogue and expose its identity and rows."""
    data = encode(make_document())
    assert catalogue.catalogue_sha256 == hashlib.sha256(data).hexdigest()
    assert catalogue.catalogue_id == "units-and-windows"
    assert catalogue.edition == "0.1.0"
    assert [entry.domain for entry in catalogue.domains] == ["alpha-domain", "beta-domain"]
    assert len(catalogue.rows) == 4
    row = catalogue.row("beta-domain/timing-run/rights")
    assert row.text == 'Quote "as is"; line\nbreak.'
    assert row.source.line == 1
    assert __version__ == "0.1.1"


def test_unknown_row(catalogue: Catalogue) -> None:
    """Refuse a lookup of a row the catalogue does not hold."""
    with pytest.raises(CatalogueError) as error:
        catalogue.row("alpha-domain/lattice-sweep-exact/rights")
    assert error.value.code == "unknown_row_id"


@pytest.mark.parametrize(
    ("case_kind", "slug"),
    [
        ("Circuit simulation (FIELDS, ANALOG)", "circuit-simulation-fields-analog"),
        ("  --Timing run--  ", "timing-run"),
        ("Ünïcode case", "n-code-case"),
        ("x" * 70, "x" * MAX_SLUG_LENGTH),
        ("!!!", ""),
    ],
)
def test_case_kind_slug(case_kind: str, slug: str) -> None:
    """Derive row-id slugs exactly as the extractor did."""
    assert case_kind_slug(case_kind) == slug


def _mutated(change: Any) -> bytes:
    document = make_document()
    change(document)
    return encode(document)


def _set(path: tuple[Any, ...], value: Any) -> Any:
    def change(document: Any) -> None:
        target = document
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value

    return change


def _delete(key: str) -> Any:
    def change(document: Any) -> None:
        del document[key]

    return change


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (_set(("schema",), "congruentia_benchmark.units_and_windows_catalogue.v2"), "wrong_schema"),
        (_set(("catalogue_id",), "Units"), "invalid_value"),
        (_set(("edition",), "1.0"), "invalid_value"),
        (_set(("edition",), 1), "wrong_type"),
        (_set(("domains",), {}), "wrong_type"),
        (_set(("rows",), "rows"), "wrong_type"),
        (_delete("rows"), "missing_field"),
        (_set(("extra",), 1), "unexpected_field"),
        (_set(("domains", 0), "alpha-domain"), "wrong_type"),
        (_set(("domains", 0, "status"), "approved"), "invalid_value"),
        (_set(("domains", 0, "evidence_sha256"), "E" * 64), "invalid_value"),
        (_set(("domains", 0, "evidence_sha256"), None), "wrong_type"),
        (_set(("rows", 0, "field"), "notes"), "field_not_catalogued"),
        (_set(("rows", 0, "case_kind"), "!!!"), "invalid_value"),
        (_set(("rows", 0, "row_id"), "alpha-domain/lattice-sweep/observables"), "row_id_mismatch"),
        (_set(("rows", 0, "text"), "   "), "empty_text"),
        (_set(("rows", 0, "text"), "Energy per site, in K."), "row_text_digest_mismatch"),
        (_set(("rows", 0, "text_sha256"), "0" * 63), "invalid_value"),
        (_set(("rows", 0, "field_label"), None), "wrong_type"),
        (_set(("rows", 0, "source", "line"), 0), "invalid_value"),
        (_set(("rows", 0, "source", "line"), "3"), "wrong_type"),
        (_set(("rows", 0, "source", "line"), True), "wrong_type"),
        (_set(("rows", 0, "source", "sha256"), "5" * 65), "invalid_value"),
        (_set(("rows", 0, "source", "path"), "private/x.md"), "unexpected_field"),
    ],
)
def test_schema_refusals(change: Any, code: str) -> None:
    """Refuse each schema violation with its stable code."""
    assert refusal(_mutated(change)) == code


def test_pending_domain_is_allowed_but_not_citable() -> None:
    """Accept a pending domain without evidence and refuse citing its rows."""
    document = make_document()
    document["domains"][1] = {"domain": "beta-domain", "status": "pending", "evidence_sha256": None}
    pending = parse_catalogue(encode(document))
    citation: JsonValue = {
        "catalogue_sha256": pending.catalogue_sha256,
        "row_ids": ["beta-domain/timing-run/rights"],
    }
    with pytest.raises(CatalogueError) as error:
        verify_citation(pending, citation)
    assert error.value.code == "domain_not_signed_off"


def test_pending_with_evidence_is_inconsistent() -> None:
    """Refuse a pending sign-off that names evidence."""
    document = make_document()
    document["domains"][0]["status"] = "pending"
    assert refusal(encode(document)) == "sign_off_inconsistent"


def test_order_uniqueness_and_coverage_refusals() -> None:
    """Refuse duplicate or unsorted domains and rows, undeclared domains and empty domains."""
    document = make_document()
    document["domains"].reverse()
    assert refusal(encode(document)) == "domains_not_in_canonical_order"
    document = make_document()
    document["domains"][1]["domain"] = "alpha-domain"
    assert refusal(encode(document)) == "domain_duplicate"
    document = make_document()
    document["rows"].reverse()
    assert refusal(encode(document)) == "rows_not_in_canonical_order"
    document = make_document()
    document["rows"][1] = copy.deepcopy(document["rows"][0])
    assert refusal(encode(document)) == "row_id_duplicate"
    document = make_document()
    document["domains"] = document["domains"][:1]
    assert refusal(encode(document)) == "row_domain_undeclared"
    document = make_document()
    document["domains"].append(
        {"domain": "gamma-domain", "status": "pending", "evidence_sha256": None}
    )
    assert refusal(encode(document)) == "domain_without_rows"


def test_non_canonical_and_strict_json_refusals() -> None:
    """Refuse pretty-printed bytes and strict JSON violations as catalogue refusals."""
    document = make_document()
    assert refusal(json.dumps(document).encode()) == "document_not_canonical"
    assert refusal(encode(document) + b"\n") == "document_not_canonical"
    assert refusal(b'{"a":1,"a":1}') == "duplicate_key"
    assert refusal(b"[]") == "wrong_type"


def test_row_text_change_without_digest_is_refused_property() -> None:
    """Refuse any single-character change of any row text that keeps the old digest."""
    rng = random.Random(7)
    for _ in range(50):
        document = make_document()
        index = rng.randrange(len(document["rows"]))
        text = document["rows"][index]["text"]
        position = rng.randrange(len(text))
        replacement = "#" if text[position] != "#" else "%"
        document["rows"][index]["text"] = text[:position] + replacement + text[position + 1 :]
        assert refusal(encode(document)) == "row_text_digest_mismatch"


def test_input_order_permutation_gives_identical_bytes_property() -> None:
    """Build identical bytes and digest from any permutation of the input rows."""
    rows = make_document()["rows"]
    expected = encode(make_document(rows))
    rng = random.Random(11)
    for _ in range(30):
        shuffled = copy.deepcopy(rows)
        rng.shuffle(shuffled)
        assert encode(make_document(shuffled)) == expected
    assert parse_catalogue(expected).catalogue_sha256 == hashlib.sha256(expected).hexdigest()


def test_every_catalogue_field_is_accepted() -> None:
    """Accept a row for each of the thirteen catalogue fields."""
    rows = [
        make_row("alpha-domain", "Case", field, f"Statement for {field}.")
        for field in sorted(FIELDS)
    ]
    assert len(parse_catalogue(encode(make_document(rows))).rows) == 13


def _citation(catalogue: Catalogue, *row_ids: str) -> dict[str, JsonValue]:
    return {"catalogue_sha256": catalogue.catalogue_sha256, "row_ids": list(row_ids)}


def test_valid_citation(catalogue: Catalogue) -> None:
    """Return cited rows in citation order."""
    ids = ("beta-domain/timing-run/rights", "alpha-domain/lattice-sweep-exact/observables")
    citation = verify_citation(catalogue, _citation(catalogue, *ids))
    assert citation.catalogue_sha256 == catalogue.catalogue_sha256
    assert tuple(row.row_id for row in citation.rows) == ids


@pytest.mark.parametrize(
    ("citation", "code"),
    [
        ({"row_ids": ["x"], "text": "One seed."}, "row_restated"),
        ({"row_ids": ["x"], "notes": {"rows": [["One seed."]]}}, "row_restated"),
        (["One seed."], "row_restated"),
        ({"row_ids": ["x"]}, "missing_field"),
        ("alpha-domain/timing-run/rights", "wrong_type"),
        ({"catalogue_sha256": "0" * 64, "row_ids": ["x"]}, "catalogue_digest_mismatch"),
        ({"catalogue_sha256": "zz", "row_ids": ["x"]}, "invalid_value"),
    ],
)
def test_citation_refusals(catalogue: Catalogue, citation: dict[str, JsonValue], code: str) -> None:
    """Refuse restatement, extra content, another catalogue and malformed blocks."""
    with pytest.raises(CatalogueError) as error:
        verify_citation(catalogue, citation)
    assert error.value.code == code


@pytest.mark.parametrize(
    ("row_ids", "code"),
    [
        ([], "empty_citation"),
        (["alpha-domain/lattice-sweep-exact/observables"] * 2, "duplicate_row_citation"),
        (["alpha-domain/lattice-sweep-exact/rights"], "unknown_row_id"),
        ([7], "wrong_type"),
        ("alpha-domain/lattice-sweep-exact/observables", "wrong_type"),
    ],
)
def test_citation_row_refusals(catalogue: Catalogue, row_ids: JsonValue, code: str) -> None:
    """Refuse empty, repeated, unknown and malformed row lists."""
    with pytest.raises(CatalogueError) as error:
        verify_citation(
            catalogue, {"catalogue_sha256": catalogue.catalogue_sha256, "row_ids": row_ids}
        )
    assert error.value.code == code


def test_a_refusal_names_the_place_and_never_the_unexpected_field(catalogue: Catalogue) -> None:
    """Keep a refused field name, however long, out of the detail."""
    name = "private note " * 1000
    with pytest.raises(CatalogueError) as error:
        verify_citation(catalogue, {**_citation(catalogue), name: 1})
    assert (error.value.code, error.value.detail) == (
        "unexpected_field",
        "citation has an unexpected field",
    )
    document = make_document()
    document["rows"][0][name] = 1
    with pytest.raises(CatalogueError) as error:
        parse_catalogue(encode(document))
    assert error.value.detail == "catalogue.rows[0] has an unexpected field"


def test_a_text_split_over_two_strings_is_no_restatement(catalogue: Catalogue) -> None:
    """Find a row's text inside one string of the extra content, never across two of them."""
    text = catalogue.rows[0].text
    extra: dict[str, JsonValue] = {"note": [text[:9], text[9:], text[:9]]}
    for content, code in ((extra, "unexpected_field"), ({"note": f"({text})"}, "row_restated")):
        with pytest.raises(CatalogueError) as error:
            verify_citation(catalogue, {**_citation(catalogue), **content})
        assert error.value.code == code


def test_a_citation_of_every_row_of_a_large_catalogue_is_quick() -> None:
    """Verify 10000 cited rows in a time that grows with their number, not with its square."""
    rows = [
        make_row("alpha-domain", f"Kind {number:05d}", "observables", f"Statement {number}.")
        for number in range(10_000)
    ]
    large = parse_catalogue(encode(make_document(rows)))
    block = _citation(large, *(row.row_id for row in large.rows))
    started = time.process_time()
    assert verify_citation(large, block).rows == large.rows
    assert time.process_time() - started < 3


def test_paraphrase_is_unexpected_content(catalogue: Catalogue) -> None:
    """Refuse a paraphrase carried beside valid row ids as unexpected content."""
    block: JsonValue = {
        "catalogue_sha256": catalogue.catalogue_sha256,
        "row_ids": ["alpha-domain/lattice-sweep-exact/observables"],
        "observables": "Energy per site.",
    }
    with pytest.raises(CatalogueError) as error:
        verify_citation(catalogue, block)
    assert error.value.code == "unexpected_field"


def test_restated_row_inside_row_ids_is_refused(catalogue: Catalogue) -> None:
    """Refuse a row's text placed where a row id belongs."""
    with pytest.raises(CatalogueError) as error:
        verify_citation(catalogue, _citation(catalogue, "One seed."))
    assert error.value.code == "row_restated"


def test_load_catalogue_from_real_files(tmp_path: Path) -> None:
    """Load a regular file and refuse a link, a directory, a FIFO and an oversize file."""
    path = tmp_path / "catalogue.json"
    path.write_bytes(encode(make_document()))
    assert load_catalogue(path).catalogue_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    link = tmp_path / "link.json"
    link.symlink_to(path)
    fifo = tmp_path / "fifo"
    os.mkfifo(fifo)
    large = tmp_path / "large.json"
    large.write_bytes(b" " * (MAX_CATALOGUE_BYTES + 1))
    for candidate, code in (
        (link, "not_regular_file"),
        (tmp_path, "not_regular_file"),
        (fifo, "not_regular_file"),
        (large, "document_too_large"),
    ):
        with pytest.raises(CatalogueError) as error:
            load_catalogue(candidate)
        assert error.value.code == code
    with pytest.raises(FileNotFoundError):
        load_catalogue(tmp_path / "missing.json")


def _run(arguments: list[str]) -> tuple[int, dict[str, Any]]:
    stream = io.StringIO()
    code = main(arguments, output=stream)
    return code, json.loads(stream.getvalue())


def test_command_verify_and_cite(tmp_path: Path, catalogue: Catalogue) -> None:
    """Verify a catalogue and a citation through the command."""
    path = tmp_path / "catalogue.json"
    path.write_bytes(encode(make_document()))
    code, report = _run(["verify", str(path)])
    assert code == 0
    assert report == {
        "catalogue_id": "units-and-windows",
        "catalogue_sha256": catalogue.catalogue_sha256,
        "domains": ["alpha-domain", "beta-domain"],
        "edition": "0.1.0",
        "rows": 4,
        "status": "verified",
    }
    cited = tmp_path / "citation.json"
    cited.write_text(
        json.dumps(_citation(catalogue, "alpha-domain/lattice-sweep-exact/unit_of_independence"))
    )
    code, report = _run(["cite", str(path), str(cited)])
    assert code == 0
    assert report["row_ids"] == ["alpha-domain/lattice-sweep-exact/unit_of_independence"]


def test_command_refusal_unavailable_and_invocation(tmp_path: Path, catalogue: Catalogue) -> None:
    """Map refusals to 2, missing inputs to 3 and bad invocations to 4."""
    path = tmp_path / "catalogue.json"
    path.write_bytes(encode(make_document()))
    restated = tmp_path / "restated.json"
    restated.write_text(
        json.dumps({"catalogue_sha256": catalogue.catalogue_sha256, "row_ids": ["One seed."]})
    )
    assert _run(["cite", str(path), str(restated)]) == (
        2,
        {
            "code": "row_restated",
            "detail": "the citation restates a catalogue row",
            "status": "refused",
        },
    )
    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text('{"row_ids":[],"row_ids":[]}')
    assert _run(["cite", str(path), str(duplicate)])[1]["code"] == "duplicate_key"
    assert _run(["verify", str(tmp_path / "missing.json")]) == (
        3,
        {"code": "input_unavailable", "status": "unavailable"},
    )
    for arguments in (
        [],
        ["verify"],
        ["cite", str(path)],
        ["check", str(path)],
        ["verify", "a", "b"],
        ["check", "--help"],
        ["verify", "a", "--help"],
        ["--help", "verify"],
    ):
        assert _run(arguments) == (4, {"code": "invalid_arguments", "status": "invalid_invocation"})


def test_command_help_and_process_arguments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Print usage for help and read the process arguments when none are given."""
    for arguments in ([], ["verify"], ["cite"]):
        for flag in ("--help", "-h"):
            stream = io.StringIO()
            assert main([*arguments, flag], output=stream) == 0
            assert stream.getvalue().startswith(
                "usage: congruentia-benchmark catalogue verify CATALOGUE"
            )
    path = tmp_path / "catalogue.json"
    path.write_bytes(encode(make_document()))
    monkeypatch.setattr(sys, "argv", ["congruentia-benchmark", "verify", str(path)])
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "verified"


def test_a_catalogue_named_like_a_flag_is_read_through_its_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Read a file called ``--help`` when its folder is named; the bare word asks for the usage."""
    (tmp_path / "--help").write_bytes(encode(make_document()))
    monkeypatch.chdir(tmp_path)
    code, report = _run(["verify", "./--help"])
    assert (code, report["status"]) == (0, "verified")


def test_command_as_a_real_process(tmp_path: Path) -> None:
    """Run the command in a child interpreter on a real file and a refused file."""
    path = tmp_path / "catalogue.json"
    path.write_bytes(encode(make_document()))
    bad = tmp_path / "bad.json"
    bad.write_bytes(json.dumps(make_document()).encode())
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    program = "import sys; from congruentia_benchmark.catalogue import main; sys.exit(main())"
    for target, expected_code, status in ((path, 0, "verified"), (bad, 2, "refused")):
        result = subprocess.run(
            [sys.executable, "-c", program, "verify", str(target)],
            capture_output=True,
            text=True,
            env=environment,
            cwd=tmp_path,
            check=False,
            timeout=300,
        )
        assert result.returncode == expected_code
        assert json.loads(result.stdout)["status"] == status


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


def test_json_schema_agrees_with_the_verifier() -> None:
    """Validate the synthetic catalogue with the JSON Schema and reject shape violations both ways."""
    schema = json.loads((ROOT / "schemas" / f"{SCHEMA_ID}.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    Draft202012Validator.check_schema(schema)
    assert list(validator.iter_errors(make_document())) == []
    for change in (
        _set(("rows", 0, "field"), "notes"),
        _set(("rows", 0, "source", "path"), "private/x.md"),
        _set(("domains", 0, "evidence_sha256"), None),
        _set(("domains", 1, "status"), "approved"),
        _set(("edition",), "1.0"),
        _delete("rows"),
    ):
        document = make_document()
        change(document)
        assert list(validator.iter_errors(document)) != []
        with pytest.raises(CatalogueError):
            parse_catalogue(encode(document))


class _Unwritable(io.StringIO):
    """A report destination whose writes fail, like a closed pipe."""

    def write(self, text: str) -> int:
        """Refuse every write."""
        raise BrokenPipeError(32, "Broken pipe")


@pytest.mark.parametrize(
    ("case_kind", "slug"),
    [
        ("a" * 58 + " b", "a" * 58 + "-b"),
        ("a" * 59 + " b", "a" * 59),
        ("a" * 60 + " b", "a" * 60),
    ],
)
def test_a_cut_slug_never_ends_in_a_hyphen(case_kind: str, slug: str) -> None:
    """Strip the separator the cut leaves at the end, so a slug always ends in a letter or digit."""
    assert case_kind_slug(case_kind) == slug
    assert not slug.endswith("-") and len(slug) <= MAX_SLUG_LENGTH


def test_blank_characters_are_python_and_ecmascript_white_space() -> None:
    """Hold the shared blank class to Python's white space plus the ECMAScript-only BOM."""
    python = {chr(code) for code in range(0x110000) if chr(code).isspace()}
    assert set(BLANK_CHARACTERS) == python | {"﻿"}
    assert len(BLANK_CHARACTERS) == len(set(BLANK_CHARACTERS))


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("rows", 0, "field_label"), ""),
        (("rows", 0, "field_label"), " \t"),
        (("rows", 0, "field_label"), "\x1c"),
        (("rows", 0, "text"), "﻿"),
    ],
)
def test_a_blank_label_or_text_is_refused(path: tuple[Any, ...], value: str) -> None:
    """Refuse a row whose field label or text holds only blank characters."""
    assert refusal(_mutated(_set(path, value))) == "empty_text"


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("rows", 0, "text"), "   "),
        (("rows", 0, "text"), "﻿"),
        (("rows", 0, "text"), "\x1c"),
        (("rows", 0, "field_label"), ""),
        (("rows", 0, "field_label"), " \t"),
        (("rows", 0, "case_kind"), "---"),
        (("rows", 0, "row_id"), ""),
        (("rows", 0, "row_id"), "alpha-domain/lattice-sweep-exact-/observables"),
    ],
)
def test_the_schema_refuses_what_the_verifier_refuses(path: tuple[Any, ...], value: str) -> None:
    """Keep the shipped JSON Schema from admitting rows the verifier refuses."""
    schema = json.loads((ROOT / "schemas" / f"{SCHEMA_ID}.schema.json").read_text(encoding="utf-8"))
    document = make_document()
    _set(path, value)(document)
    assert list(Draft202012Validator(schema).iter_errors(document)) != []
    with pytest.raises(CatalogueError):
        parse_catalogue(encode(document))


@pytest.mark.parametrize(
    "extra",
    [
        {"One seed.": "1"},
        {"note": "One seed. "},
        {"note": "As written: One seed."},
        {"nested": [{"One seed.": True}]},
    ],
)
def test_a_row_text_as_a_key_or_inside_a_string_is_restated(
    catalogue: Catalogue, extra: dict[str, JsonValue]
) -> None:
    """Refuse a row's text carried as a key or inside a longer string as a restatement."""
    block: dict[str, JsonValue] = {
        **_citation(catalogue, "alpha-domain/lattice-sweep-exact/unit_of_independence"),
        **extra,
    }
    with pytest.raises(CatalogueError) as error:
        verify_citation(catalogue, block)
    assert error.value.code == "row_restated"


def test_an_unwritable_report_returns_unavailable(tmp_path: Path, catalogue: Catalogue) -> None:
    """Return exit 3 or higher when the report cannot be written, instead of raising."""
    path = tmp_path / "catalogue.json"
    path.write_bytes(encode(make_document()))
    citation = tmp_path / "citation.json"
    citation.write_bytes(
        canonical_bytes(_citation(catalogue, "alpha-domain/lattice-sweep-exact/observables"))
    )
    assert main(["verify", str(path)], output=_Unwritable()) == 3
    assert main(["cite", str(path), str(citation)], output=_Unwritable()) == 3
    assert main(["verify", str(tmp_path / "absent.json")], output=_Unwritable()) == 3
    assert main(["--help"], output=_Unwritable()) == 3
    assert main(["unknown"], output=_Unwritable()) == 4
    closed = io.StringIO()
    closed.close()
    assert main(["verify", str(path)], output=closed) == 3
