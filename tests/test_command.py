# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — congruentia-benchmark command behaviour
"""Exercise the ``congruentia-benchmark`` command and its ``catalogue`` group on real files.

The catalogue here is synthetic: one invented domain with one invented statement.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

import congruentia_benchmark
from congruentia_benchmark import command
from congruentia_benchmark._strict_json import canonical_bytes
from congruentia_benchmark.catalogue import SCHEMA_ID, case_kind_slug
from congruentia_benchmark.command import main, run

ROOT = Path(__file__).resolve().parents[1]
TEXT = "Two runs share one seed; the seed is the unit."
INVALID = {"code": "invalid_arguments", "status": "invalid_invocation"}


def _catalogue(directory: Path) -> tuple[Path, str]:
    """Write a one-row signed catalogue and return its path and the cited row id."""
    row_id = f"example-domain/{case_kind_slug('Timing run')}/unit_of_independence"
    document: dict[str, Any] = {
        "catalogue_id": "command-check",
        "domains": [
            {"domain": "example-domain", "evidence_sha256": "a" * 64, "status": "signed_off"}
        ],
        "edition": "0.1.0",
        "rows": [
            {
                "case_kind": "Timing run",
                "domain": "example-domain",
                "field": "unit_of_independence",
                "field_label": "Unit of independence",
                "row_id": row_id,
                "source": {"line": 3, "sha256": "b" * 64},
                "text": TEXT,
                "text_sha256": hashlib.sha256(TEXT.encode("utf-8")).hexdigest(),
            }
        ],
        "schema": SCHEMA_ID,
    }
    path = directory / "catalogue.json"
    path.write_bytes(canonical_bytes(document))
    return path, row_id


def _run(arguments: list[str]) -> tuple[int, dict[str, Any]]:
    """Run the command in process and return its exit code and parsed report."""
    stream = io.StringIO()
    code = main(arguments, output=stream)
    return code, json.loads(stream.getvalue())


def test_help_lists_the_groups() -> None:
    """Print the groups and exit zero for both help flags."""
    for flag in ("--help", "-h"):
        stream = io.StringIO()
        assert main([flag], output=stream) == 0
        usage = stream.getvalue()
        assert usage.startswith("usage: congruentia-benchmark GROUP ARGUMENTS\n")
        assert "  catalogue  verify CATALOGUE | cite CATALOGUE CITATION\n" in usage


def test_a_missing_or_unknown_group_is_an_invalid_invocation(tmp_path: Path) -> None:
    """Refuse with exit 4 unless the first argument names a group exactly."""
    path, _ = _catalogue(tmp_path)
    for arguments in (
        [],
        ["verify", str(path)],
        ["Catalogue", "verify", str(path)],
        ["catalogues", "verify", str(path)],
        ["--version"],
        ["--help", "catalogue"],
    ):
        assert _run(arguments) == (4, INVALID)


def test_the_catalogue_group_receives_the_remaining_arguments(tmp_path: Path) -> None:
    """Pass everything after ``catalogue`` to the catalogue command unchanged."""
    path, row_id = _catalogue(tmp_path)
    code, report = _run(["catalogue", "verify", str(path)])
    assert code == 0
    assert report["status"] == "verified"
    assert report["catalogue_id"] == "command-check"
    assert report["rows"] == 1
    citation = tmp_path / "citation.json"
    citation.write_text(
        json.dumps({"catalogue_sha256": report["catalogue_sha256"], "row_ids": [row_id]})
    )
    assert _run(["catalogue", "cite", str(path), str(citation)]) == (
        0,
        {"catalogue_sha256": report["catalogue_sha256"], "row_ids": [row_id], "status": "verified"},
    )
    assert _run(["catalogue", "verify", str(tmp_path / "missing.json")]) == (
        3,
        {"code": "input_unavailable", "status": "unavailable"},
    )
    assert _run(["catalogue"]) == (4, INVALID)
    stream = io.StringIO()
    assert main(["catalogue", "--help"], output=stream) == 0
    assert stream.getvalue().startswith("usage: congruentia-benchmark catalogue verify CATALOGUE\n")


def test_the_command_in_a_child_interpreter(tmp_path: Path) -> None:
    """Read the arguments of a real child process and write to its standard output, verified and refused."""
    path, _ = _catalogue(tmp_path)
    bad = tmp_path / "bad.json"
    bad.write_bytes(path.read_bytes() + b"\n")
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    program = "import sys; from congruentia_benchmark.command import main; sys.exit(main())"
    for target, expected_code, status in ((path, 0, "verified"), (bad, 2, "refused")):
        result = subprocess.run(
            [sys.executable, "-c", program, "catalogue", "verify", str(target)],
            capture_output=True,
            text=True,
            env=environment,
            cwd=tmp_path,
            check=False,
            timeout=300,
        )
        assert result.returncode == expected_code
        assert json.loads(result.stdout)["status"] == status


def test_an_unwritable_destination_returns_unavailable() -> None:
    """Return exit 3 or higher when the usage or the invocation report cannot be written."""
    with Path("/dev/full").open("wb", buffering=0) as device:
        full = io.TextIOWrapper(device, encoding="utf-8", write_through=True)
        assert main(["--help"], output=full) == 3
        assert main([], output=full) == 4
        assert main(["catalogue", "--help"], output=full) == 3


PROCESS = "import sys; from congruentia_benchmark.command import run; sys.exit(run())"
REFUSED_OUTPUT = [(["--help"], 3), (["catalogue", "--help"], 3), (["unknown"], 4)]


def _process(
    arguments: list[str], output: int | None, *, closed: bool = False
) -> subprocess.CompletedProcess[str]:
    """Run the command in a process of its own, on this standard output or on a closed one."""
    command_line = [sys.executable, "-c", PROCESS, *arguments]
    return subprocess.run(
        ["/bin/sh", "-c", 'exec "$@" >&-', "sh", *command_line] if closed else command_line,
        env={**os.environ, "PYTHONPATH": str(Path(command.__file__).parents[1])},
        stdout=output,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
        timeout=300,
    )


@pytest.mark.parametrize(("arguments", "code"), REFUSED_OUTPUT)
def test_a_process_whose_output_is_refused_keeps_the_documented_exit_code(
    arguments: list[str], code: int
) -> None:
    """End with 3 or higher, and without a word, on a full device, a broken pipe and a closed output."""
    with Path("/dev/full").open("wb") as full:
        results = [_process(arguments, full.fileno())]
    reader, writer = os.pipe()
    os.close(reader)
    try:
        results.append(_process(arguments, writer))
    finally:
        os.close(writer)
    results.append(_process(arguments, None, closed=True))
    assert [(result.returncode, result.stderr) for result in results] == [(code, "")] * 3


@pytest.mark.parametrize(("arguments", "code"), REFUSED_OUTPUT)
def test_run_empties_a_refused_output_and_reports_it(arguments: list[str], code: int) -> None:
    """Return 3 or higher, and leave nothing behind that a later flush would refuse again."""
    with Path("/dev/full").open("w", encoding="utf-8") as full:
        with contextlib.redirect_stdout(full):
            assert run(arguments) == code
        full.flush()
    with Path("/dev/null").open("w", encoding="utf-8") as closed:
        pass
    for absent in (None, closed):
        with contextlib.redirect_stdout(absent):
            assert run(arguments) == code


def test_run_writes_what_main_writes(tmp_path: Path) -> None:
    """Return the code of ``main`` and write the same text when the output takes it."""
    for arguments, code in ((["--help"], 0), (["catalogue", "--help"], 0), (["unknown"], 4)):
        path = tmp_path / "output.txt"
        with path.open("w", encoding="utf-8") as output, contextlib.redirect_stdout(output):
            assert run(arguments) == code
        expected = io.StringIO()
        assert main(arguments, output=expected) == code
        assert path.read_text(encoding="utf-8") == expected.getvalue()


def test_the_main_function_takes_the_arguments_and_the_output_of_its_process() -> None:
    """Call it in a real process without an argument, as the entry point of a console script does."""
    called = subprocess.run(
        [
            sys.executable,
            "-c",
            "import congruentia_benchmark.command as m; raise SystemExit(m.main())",
            "-h",
        ],
        env={**os.environ, "PYTHONPATH": str(Path(congruentia_benchmark.__file__).parents[1])},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (called.returncode, called.stderr) == (0, "")
    assert called.stdout.startswith("usage: ")
