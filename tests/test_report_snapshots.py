# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — snapshots of the command's reports
"""Compare every report of the command with its recorded text.

The recorded texts are in ``tests/__snapshots__``. A deliberate change of a report renews them with
``pytest tests/test_report_snapshots.py --snapshot-update``; the difference is then part of the reviewed change.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import Any

import pytest
from syrupy.assertion import SnapshotAssertion

from congruentia_benchmark.catalogue import SCHEMA_ID
from congruentia_benchmark.command import main

TEXT = "One seed is the unit – of each run."
ROW_ID = "example-domain/timing-run/unit_of_independence"


@pytest.fixture
def directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Work beside a verified catalogue, a changed one, a citation and one that names no row."""
    document: dict[str, Any] = {
        "schema": SCHEMA_ID,
        "catalogue_id": "report-check",
        "edition": "0.1.0",
        "domains": [
            {"domain": "example-domain", "status": "signed_off", "evidence_sha256": "a" * 64}
        ],
        "rows": [
            {
                "row_id": ROW_ID,
                "domain": "example-domain",
                "case_kind": "Timing run",
                "field": "unit_of_independence",
                "field_label": "Unit of independence",
                "text": TEXT,
                "text_sha256": hashlib.sha256(TEXT.encode("utf-8")).hexdigest(),
                "source": {"sha256": "b" * 64, "line": 3},
            }
        ],
    }
    data = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    digest = hashlib.sha256(data).hexdigest()
    (tmp_path / "catalogue.json").write_bytes(data)
    (tmp_path / "changed.json").write_bytes(data.replace(b"One seed", b"Two seed"))
    for name, rows in (("citation", [ROW_ID]), ("empty", [])):
        block = {"catalogue_sha256": digest, "row_ids": rows}
        (tmp_path / f"{name}.json").write_bytes(json.dumps(block).encode())
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.usefixtures("directory")
@pytest.mark.parametrize(
    "arguments",
    [
        ["--help"],
        ["catalogue", "--help"],
        ["catalogue", "verify", "catalogue.json"],
        ["catalogue", "verify", "changed.json"],
        ["catalogue", "verify", "absent.json"],
        ["catalogue", "cite", "catalogue.json", "citation.json"],
        ["catalogue", "cite", "catalogue.json", "empty.json"],
        ["unknown"],
    ],
    ids=" ".join,
)
def test_the_report_is_the_recorded_one(arguments: list[str], snapshot: SnapshotAssertion) -> None:
    """Print exactly the recorded text and exit code."""
    stream = io.StringIO()
    code = main(arguments, output=stream)
    assert f"exit {code}\n{stream.getvalue()}" == snapshot
