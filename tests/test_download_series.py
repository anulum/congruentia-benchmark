# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — tests of the series of daily downloads
"""Hold the download series to its inputs, its one file and its branch, with real git and a real server."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from download_series import (
    MAX_ANSWER_BYTES,
    SeriesError,
    join,
    main,
    read_answer,
    read_series,
    write_series,
)
from project_environment import environment_executable

ROOT = Path(__file__).resolve().parents[1]
NAME = "congruentia-benchmark"
FILE = f"downloads/{NAME}.csv"
HEADER = b"date,without_mirrors,with_mirrors\n"
ENVIRONMENT = {
    "PATH": "/usr/bin:/bin",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_AUTHOR_NAME": "Series test",
    "GIT_AUTHOR_EMAIL": "series@example.invalid",
    "GIT_COMMITTER_NAME": "Series test",
    "GIT_COMMITTER_EMAIL": "series@example.invalid",
}


def _answer(*rows: tuple[str, str, object], package: str = NAME) -> bytes:
    data = [{"category": kind, "date": day, "downloads": count} for kind, day, count in rows]
    return json.dumps({"data": data, "package": package, "type": "overall_downloads"}).encode()


def _git(directory: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["/usr/bin/git", *arguments],
        cwd=directory,
        env=ENVIRONMENT | {"HOME": str(directory)},
        capture_output=True,
        text=True,
        check=True,
        timeout=300,
    )
    return completed.stdout.strip()


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Return an empty repository with the real project file."""
    root = tmp_path / "checkout"
    root.mkdir()
    _git(root, "init", "--quiet", "--initial-branch=main")
    (root / "pyproject.toml").write_bytes((ROOT / "pyproject.toml").read_bytes())
    return root


def _run(root: Path, answer: bytes, status: str = "200 0") -> int:
    """Run the command once on the given answer, in the directory of this run's number."""
    run = root / f"run-{len(list(root.glob('run-*')))}"
    run.mkdir()
    (run / "answer").write_bytes(answer)
    (run / "status").write_text(status + "\n", encoding="ascii")
    paths = {"root": root} | {name: run / name for name in ("answer", "status", "output")}
    return main([part for name, path in paths.items() for part in ("--" + name, str(path))])


def test_the_series_grows_by_date_and_keeps_what_the_service_dropped(
    checkout: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Record two answers; the second one lacks the first day and corrects the second."""
    first = _answer(
        ("with_mirrors", "2026-12-06", 595),
        ("without_mirrors", "2026-12-06", 138),
        ("with_mirrors", "2026-12-07", 113),
    )
    assert _run(checkout, first) == 0
    assert capsys.readouterr().out == "recorded to 2026-12-07; days recorded: 2\n"
    second = _answer(("without_mirrors", "2026-12-07", 34), ("with_mirrors", "2026-12-08", 34))
    assert _run(checkout, second) == 0
    expected = HEADER + b"2026-12-06,138,595\n2026-12-07,34,113\n2026-12-08,0,34\n"
    assert (checkout / f"run-1/output/{NAME}.csv").read_bytes() == expected
    receiver = checkout.parent / "receiver"
    receiver.mkdir()
    _git(receiver, "init", "--quiet")
    _git(
        receiver,
        "fetch",
        "--quiet",
        str(checkout / "run-1/output/metrics.bundle"),
        "metrics:metrics",
    )
    assert _git(receiver, "ls-tree", "-r", "--name-only", "metrics") == FILE
    assert _git(receiver, "show", f"metrics:{FILE}").encode() + b"\n" == expected
    assert _git(receiver, "log", "--format=%s|%an|%cn", "metrics").splitlines() == [
        "metrics: record the downloads to 2026-12-08|github-actions[bot]|github-actions[bot]",
        "metrics: record the downloads to 2026-12-07|github-actions[bot]|github-actions[bot]",
    ]


def test_an_answer_without_news_leaves_no_commit_and_no_output(
    checkout: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Neither an empty first answer nor a repeated one changes the branch."""
    assert _run(checkout, _answer()) == 0
    assert _git(checkout, "for-each-ref") == ""
    answer = _answer(("with_mirrors", "2026-12-06", 5))
    assert _run(checkout, answer) == 0
    head = _git(checkout, "rev-parse", "metrics")
    assert _run(checkout, answer) == 0
    assert _git(checkout, "rev-parse", "metrics") == head
    assert capsys.readouterr().out.splitlines() == [
        "nothing new; days recorded: 0",
        "recorded to 2026-12-06; days recorded: 1",
        "nothing new; days recorded: 1",
    ]
    assert [path.parent.name for path in checkout.glob("run-*/output")] == ["run-1"]


def test_an_answer_over_the_limit_is_refused_and_not_taken_for_silence(
    checkout: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Refuse the transfer that curl stopped at its size limit, and a status without its result."""
    assert _run(checkout, b"", "200 63") == 1
    assert capsys.readouterr().err == "download series refused: answer_too_large\n"
    assert _run(checkout, b"", "200") == 1
    assert capsys.readouterr().err == "download series refused: status_malformed\n"


@pytest.mark.parametrize(
    "status",
    ["000 7", "408 0", "429 0", "500 0", "502 0", "503 0", "503 63", "504 0", "200 28"],
)
def test_a_service_that_is_down_is_left_to_the_next_run(
    checkout: Path, status: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Skip an outage or a transfer that broke off, on a new branch and on a recent one."""
    assert _run(checkout, b"", status) == 0
    today = datetime.now(UTC).date().isoformat()
    assert _run(checkout, _answer(("with_mirrors", today, 1))) == 0
    assert _run(checkout, b"cut", status) == 0
    lines = capsys.readouterr().out.splitlines()
    skipped = f"no answer in the time allowed (status {status[:3]}); the next run fills the gap"
    assert [lines[0], lines[2]] == [skipped, skipped]


def test_a_long_silence_and_a_refused_request_are_failures(
    checkout: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Report an outage of more than thirty days, not a shorter one, and an answer that says no."""
    today = datetime.now(UTC).date()
    for age, expected in ((31, 1), (29, 0)):
        day = (today - timedelta(days=age)).isoformat()
        assert _run(checkout, _answer(("with_mirrors", day, 1))) == 0
        assert _run(checkout, b"", "503 0") == expected
    assert _run(checkout, b"404", "404 0") == 1
    assert capsys.readouterr().err.splitlines() == [
        "download series refused: service_silent_for_too_long",
        "download series refused: request_refused",
    ]


def test_a_branch_with_another_path_is_refused(
    checkout: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Never write over a branch that holds something else."""
    (checkout / "other.txt").write_bytes(b"other\n")
    _git(checkout, "add", "other.txt")
    _git(checkout, "commit", "--quiet", "--message", "other")
    _git(checkout, "branch", "metrics")
    assert _run(checkout, _answer(("with_mirrors", "2026-12-06", 5))) == 1
    assert capsys.readouterr().err == "download series refused: branch_holds_another_path\n"


def test_a_directory_that_is_no_repository_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A git command that fails ends the run with a named refusal."""
    (tmp_path / ".git").write_bytes(b"gitdir: nowhere\n")
    (tmp_path / "pyproject.toml").write_bytes((ROOT / "pyproject.toml").read_bytes())
    assert _run(tmp_path, _answer()) == 1
    assert capsys.readouterr().err == "download series refused: git_command_failed\n"


def test_the_command_line_refuses_an_answer_that_is_not_there(checkout: Path) -> None:
    """Run the module as a program under coverage; the service's page for an unknown package is refused."""
    (checkout / "answer").write_bytes(b"404")
    (checkout / "status").write_text("404 0\n", encoding="ascii")
    paths = {"root": checkout} | {name: checkout / name for name in ("answer", "status", "output")}
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--parallel-mode",
            "--branch",
            "--source=tools",
            "tools/download_series.py",
            *(part for name, path in paths.items() for part in ("--" + name, str(path))),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert completed.returncode == 1
    assert completed.stderr == "download series refused: request_refused\n"


DAY = ("with_mirrors", "2026-12-06", 5)


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (b" " * (MAX_ANSWER_BYTES + 1), "answer_too_large"),
        (b"<html>", "answer_not_json"),
        (b"[" * 200_000, "answer_not_json"),
        (b"[]", "answer_form_not_expected"),
        (b'{"data": []}', "answer_form_not_expected"),
        (_answer(package="another"), "answer_about_something_else"),
        (_answer().replace(b"[]", b"{}"), "answer_form_not_expected"),
        (_answer().replace(b"[]", b"[1]"), "answer_form_not_expected"),
        (_answer().replace(b"[]", b'[{"date": "2026-12-06"}]'), "answer_form_not_expected"),
        (_answer(("python_minor", "2026-12-06", 5)), "count_not_valid"),
        (_answer(("with_mirrors", "2026-12-06", -1)), "count_not_valid"),
        (_answer(("with_mirrors", "2026-12-06", True)), "count_not_valid"),
        (_answer(("with_mirrors", "2026-12-06", "5")), "count_not_valid"),
        (_answer(("with_mirrors", "2026-02-30", 5)), "day_not_valid"),
        (_answer(("with_mirrors", "20261206", 5)), "day_not_valid"),
        (_answer(DAY, DAY), "day_counted_twice"),
    ],
)
def test_an_answer_of_another_form_is_refused(answer: bytes, code: str) -> None:
    """Refuse each kind of answer that would put a wrong figure into the series."""
    with pytest.raises(SeriesError, match=f"^{code}$"):
        read_answer(answer, NAME)


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"", "series_not_valid"),
        (HEADER[:-1], "series_not_valid"),
        (b"\xff", "series_not_valid"),
        (HEADER + b"2026-12-06,1\n", "series_not_valid"),
        (HEADER + b"2026-12-06,01,2\n", "series_not_valid"),
        (HEADER + b"2026-13-06,1,2\n", "day_not_valid"),
        (HEADER + b"2026-12-07,1,2\n2026-12-06,1,2\n", "series_not_in_order"),
        (HEADER + b"2026-12-06,1,2\n2026-12-06,1,2\n", "series_not_in_order"),
    ],
)
def test_a_recorded_series_of_another_form_is_refused(data: bytes, code: str) -> None:
    """Refuse a series that this module did not write."""
    with pytest.raises(SeriesError, match=f"^{code}$"):
        read_series(data)


def test_joining_changes_neither_input() -> None:
    """Return a new series and leave both inputs as they were."""
    recorded = {"2026-12-06": {"without_mirrors": 1, "with_mirrors": 2}}
    fresh = {"2026-12-06": {"with_mirrors": 3}, "2026-12-05": {"with_mirrors": 4}}
    joined = join(recorded, fresh)
    assert write_series(joined) == HEADER + b"2026-12-05,0,4\n2026-12-06,1,3\n"
    assert recorded == {"2026-12-06": {"without_mirrors": 1, "with_mirrors": 2}}
    assert fresh == {"2026-12-06": {"with_mirrors": 3}, "2026-12-05": {"with_mirrors": 4}}


class _Statistics(BaseHTTPRequestHandler):
    """Serve one answer in the service's form under the service's own path.

    The public service stays out of the tests: it forgets days, corrects figures and may be down,
    so no result could be expected from it. The daily workflow asks it, and the form of its answer
    is checked there. HTTP, curl, make and git are real.
    """

    def do_GET(self) -> None:
        """Answer the package's path and nothing else."""
        known = self.path == f"/api/packages/{NAME}/overall"
        body = _answer(("with_mirrors", "2026-12-06", 595), ("without_mirrors", "2026-12-06", 138))
        self.send_response(200 if known else 404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        """Keep the requests out of the test's output."""


@pytest.fixture
def service() -> Iterator[str]:
    """Return the address of a running local server that answers as the service does."""
    with ThreadingHTTPServer(("127.0.0.1", 0), _Statistics) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}/api/packages"
        server.shutdown()
        thread.join()


def test_make_downloads_joins_the_answer_to_the_remote_branch(tmp_path: Path, service: str) -> None:
    """Run the real target on a remote without the branch, and again on top of an older day."""
    remote = tmp_path / "remote.git"
    remote.mkdir()
    _git(remote, "init", "--quiet", "--bare")
    checkout = tmp_path / "checkout"
    _git(ROOT, "checkout-index", "--all", f"--prefix={checkout}/")
    _git(checkout, "init", "--quiet", "--initial-branch=main")
    _git(checkout, "remote", "add", "origin", str(remote))
    environment = ROOT / environment_executable("python").parents[1]
    variables = [f"PROJECT_ENVIRONMENT={environment}", f"DOWNLOAD_STATISTICS={service}"]
    bundle = checkout / ".tool-cache/metrics-bundle/metrics.bundle"

    def downloads() -> str:
        completed = subprocess.run(
            ["/usr/bin/make", "-s", "downloads", *variables],
            cwd=checkout,
            env=ENVIRONMENT | {"HOME": str(tmp_path), "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        return completed.stdout

    assert downloads() == "recorded to 2026-12-06; days recorded: 1\n"
    _git(remote, "fetch", "--quiet", str(bundle), "metrics:metrics")
    _git(checkout, "update-ref", "-d", "refs/heads/metrics")
    assert downloads() == "nothing new; days recorded: 1\n"
    assert not bundle.exists()
    older = tmp_path / "older"
    _git(tmp_path, "clone", "--quiet", "--branch", "metrics", str(remote), str(older))
    (older / FILE).write_bytes(HEADER + b"2026-12-05,1,2\n")
    _git(older, "commit", "--quiet", "--all", "--message", "an older day")
    _git(older, "push", "--quiet", "origin", "metrics")
    assert downloads() == "recorded to 2026-12-06; days recorded: 2\n"
    _git(remote, "fetch", "--quiet", str(bundle), "metrics:metrics")
    assert _git(remote, "show", f"metrics:{FILE}").encode() + b"\n" == (
        HEADER + b"2026-12-05,1,2\n2026-12-06,138,595\n"
    )
