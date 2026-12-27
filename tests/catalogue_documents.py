# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — synthetic catalogue documents for the tests
"""Build the synthetic catalogue the tests verify, and changes of one place in it."""

from __future__ import annotations

import hashlib
from typing import Any

from congruentia_benchmark._strict_json import canonical_bytes
from congruentia_benchmark.catalogue import SCHEMA_ID, case_kind_slug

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


def setting(path: tuple[Any, ...], value: Any) -> Any:
    """Return the change that puts a value at one place of a document."""

    def change(document: Any) -> None:
        target = document
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value

    return change


def deleting(*path: Any) -> Any:
    """Return the change that takes one member out of a document, at any depth."""

    def change(document: Any) -> None:
        target = document
        for key in path[:-1]:
            target = target[key]
        del target[path[-1]]

    return change
