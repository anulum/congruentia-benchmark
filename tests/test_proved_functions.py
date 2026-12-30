# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — the package gives the answers of the functions that were proved
"""Give every case that the proofs answer to the functions of the package and compare the answers.

The proofs in ``proofs/`` speak about functions written in Lean. The same functions computed the
answers in ``proved_cases.json``, over small complete families of inputs. The hosted check computes
them again. This test needs no Lean.
"""

from __future__ import annotations

import contextlib
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from catalogue_documents import EVIDENCE, encode, make_document, make_row
from congruentia_benchmark._strict_json import StrictJsonError, canonical_bytes, parse_strict
from congruentia_benchmark.catalogue import (
    CatalogueError,
    case_kind_slug,
    parse_catalogue,
    verify_citation,
)
from congruentia_benchmark.command import main, run

FILE = Path(__file__).with_name("proved_cases.json")
CASES: dict[str, list[tuple[Any, Any]]] = {}
for _case in json.loads(FILE.read_text(encoding="utf-8")):
    CASES.setdefault(_case["family"], []).append((_case["given"], _case["answer"]))
#: How many cases each family has: every list, order or pair that its description names.
SIZES = {
    "canonical": 83,
    "depth": 6,
    "integer": 26,
    "written": 9,
    "report": 8,
    "process": 12,
    "citation": 85,
    "names": 85,
    "coverage": 64,
    "slug": 373,
    "row_id": 18,
    "sign_off": 40,
}


def _built(value: Any) -> Any:
    """Return a value whose objects take their members in the order of the case."""
    if isinstance(value, dict):
        return {key: _built(item) for key, item in value["members"]}
    return [_built(item) for item in value] if isinstance(value, list) else value


def _canonical(given: Any) -> str | None:
    try:
        return canonical_bytes(_built(given)).decode("utf-8")
    except StrictJsonError:
        return None


def _depth(given: int) -> bool:
    value: Any = None
    for _ in range(given):
        value = [value]
    return _canonical(value) is not None


def _integer(given: str) -> object:
    try:
        return parse_strict(given.encode(), max_bytes=len(given))
    except StrictJsonError as error:
        return {"refused": error.code}


@pytest.fixture(scope="module")
def arguments(tmp_path_factory: pytest.TempPathFactory) -> dict[int, list[str]]:
    """Return arguments of the command for each of its exit codes."""
    folder = tmp_path_factory.mktemp("codes")
    (folder / "refused.json").write_bytes(b"{}")
    return {
        0: ["--help"],
        2: ["catalogue", "verify", str(folder / "refused.json")],
        3: ["catalogue", "verify", str(folder / "missing.json")],
        4: ["unknown"],
    }


def _refused(data: bytes, codes: dict[str, str]) -> str | None:
    """Return the proof's word for the refusal of a catalogue, and nothing for an accepted one."""
    try:
        parse_catalogue(data)
    except CatalogueError as error:
        return codes[error.code]
    return None


def _document(declared: list[str], rows: list[str]) -> dict[str, Any]:
    """Return a catalogue with these domains, in this order, and one row for each of the others."""
    document = make_document([make_row(name, "Lattice sweep", "rights", "One.") for name in rows])
    entry = {"status": "signed_off", "evidence_sha256": EVIDENCE}
    return {**document, "domains": [{"domain": name, **entry} for name in declared]}


def _names(given: list[str]) -> object:
    codes = {"domain_duplicate": "repeated", "domains_not_in_canonical_order": "unsorted"}
    return _refused(encode(_document(given, sorted(set(given)))), codes) or True


def _coverage(given: dict[str, list[str]]) -> object:
    codes = {"row_domain_undeclared": "undeclared", "domain_without_rows": "uncovered"}
    return _refused(encode(_document(given["declared"], given["rows"])), codes) or True


def _citation(given: dict[str, list[str]]) -> object:
    names = [row_id.split("/")[0] for row_id in given["rows"]]
    document = make_document(
        [make_row(name, "Lattice sweep", "observables", "J.") for name in names]
    )
    for entry in document["domains"]:
        if entry["domain"] not in given["signed"]:
            entry |= {"status": "pending", "evidence_sha256": None}
    catalogue = parse_catalogue(encode(document))
    assert [row.row_id for row in catalogue.rows] == given["rows"]
    block: Any = {"catalogue_sha256": catalogue.catalogue_sha256, "row_ids": given["ids"]}
    try:
        return [row.row_id for row in verify_citation(catalogue, block).rows]
    except CatalogueError as error:
        return {"refused": error.code}


def _row_id(given: dict[str, str]) -> str:
    row = make_row(given["domain"], given["case_kind"], given["field"], "One.")
    (read,) = parse_catalogue(encode(make_document([row]))).rows
    assert (read.domain, read.case_kind, read.field) == tuple(
        given[name] for name in ("domain", "case_kind", "field")
    )
    return read.row_id


def _sign_off(given: dict[str, Any]) -> object:
    document = _document(["alpha"], ["alpha"])
    document["domains"][0] |= {"status": given["status"], "evidence_sha256": given["evidence"]}
    try:
        (entry,) = parse_catalogue(encode(document)).domains
    except CatalogueError as error:
        return {"refused": error.code}
    return {"signed": entry.status == "signed_off", "evidence": entry.evidence_sha256}


ANSWERS: dict[str, Callable[[Any], object]] = {
    "canonical": _canonical,
    "depth": _depth,
    "integer": _integer,
    "written": lambda given: _canonical(int(given)),
    "citation": _citation,
    "names": _names,
    "coverage": _coverage,
    "slug": case_kind_slug,
    "row_id": _row_id,
    "sign_off": _sign_off,
}


def test_the_file_holds_every_case_once() -> None:
    """Count the cases of each family, and find no question twice."""
    assert {family: len(cases) for family, cases in CASES.items()} == SIZES
    for family, cases in CASES.items():
        questions = {json.dumps(given, ensure_ascii=True) for given, _ in cases}
        assert len(questions) == len(cases), family
    assert set(ANSWERS) | {"report", "process"} == set(CASES)


@pytest.mark.parametrize("family", ANSWERS)
def test_the_package_answers_like_the_proved_function(family: str) -> None:
    """Compare every answer of a family; a failure names each question that is answered otherwise."""
    other = [
        (given, answer, found)
        for given, answer in CASES[family]
        if (found := ANSWERS[family](given)) != answer or type(found) is not type(answer)
    ]
    assert other == []


def test_a_report_that_is_not_written_ends_like_the_proved_function(
    arguments: dict[int, list[str]],
) -> None:
    """Write each report into memory and to a device that is full."""
    for given, answer in CASES["report"]:
        words = arguments[given["code"]]
        if given["written"]:
            assert main(words, output=io.StringIO()) == answer, given
        else:
            with Path("/dev/full").open("wb", buffering=0) as device:
                full = io.TextIOWrapper(device, encoding="utf-8", write_through=True)
                assert main(words, output=full) == answer, given


def test_the_installed_command_ends_like_the_proved_function(
    arguments: dict[int, list[str]], tmp_path: Path
) -> None:
    """Run the function that the installed command starts: on no output, a full device and a file."""
    outputs = {"failing": Path("/dev/full"), "working": tmp_path / "report"}
    for given, answer in CASES["process"]:
        words = arguments[given["code"]]
        if given["output"] == "absent":
            with contextlib.redirect_stdout(None):
                assert run(words) == answer, given
        else:
            with outputs[given["output"]].open("w", encoding="utf-8") as output:
                with contextlib.redirect_stdout(output):
                    assert run(words) == answer, given
