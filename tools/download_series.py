# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — daily package downloads as a series on a branch of its own
"""Put the newest daily download figures on top of the recorded ones.

pypistats.org keeps the figures of the past 180 days. `make downloads` asks for them and fetches the branch
`metrics`; this module checks both, joins them by date and leaves the branch with one more commit as a git bundle.
A recorded day stays when the service no longer has it. Nothing is pushed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tomllib
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from command_runner import ChildUnavailableError, run_child
from process_exit import run_main

BRANCH = "refs/heads/metrics"
#: The two counts of a day; the first leaves out the traffic of mirrors.
CATEGORIES = ("without_mirrors", "with_mirrors")
HEADER = "date," + ",".join(CATEGORIES)
MAX_ANSWER_BYTES = 1 << 20
#: A service that is down is asked again by the next run, but not without end: its window is 180 days.
MAX_GAP = timedelta(days=30)
#: curl's exit code for an answer over the size it was allowed to take.
TOO_LARGE = "63"
TRANSIENT = frozenset({"000", "408", "429", "500", "502", "503", "504"})
IDENTITY = {
    f"GIT_{role}_{field}": value
    for role in ("AUTHOR", "COMMITTER")
    for field, value in (
        ("NAME", "github-actions[bot]"),
        ("EMAIL", "41898282+github-actions[bot]@users.noreply.github.com"),
    )
}

type Series = dict[str, dict[str, int]]


class SeriesError(Exception):
    """An input that is not what the series is made of; the message is a fixed code."""


def _day(text: object) -> str:
    """Return a calendar day in its one written form."""
    if not isinstance(text, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", text, re.ASCII) is None:
        raise SeriesError("day_not_valid")
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise SeriesError("day_not_valid") from None


def read_answer(data: bytes, distribution: str) -> Series:
    """Read the service's answer for one distribution.

    Parameters
    ----------
    data : bytes
        The complete body of the answer.
    distribution : str
        The distribution the answer has to be about.

    Returns
    -------
    dict
        The counts of each day by category; a day may have one category only.

    Raises
    ------
    SeriesError
        If the body is too large, is not JSON of the expected form, or counts a day twice.
    """
    if len(data) > MAX_ANSWER_BYTES:
        raise SeriesError("answer_too_large")
    try:
        document = json.loads(data)
    except (ValueError, RecursionError):
        raise SeriesError("answer_not_json") from None
    if not isinstance(document, dict) or set(document) != {"data", "package", "type"}:
        raise SeriesError("answer_form_not_expected")
    if (document["package"], document["type"]) != (distribution, "overall_downloads"):
        raise SeriesError("answer_about_something_else")
    rows = document["data"]
    if not isinstance(rows, list):
        raise SeriesError("answer_form_not_expected")
    series: Series = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"category", "date", "downloads"}:
            raise SeriesError("answer_form_not_expected")
        category, count = row["category"], row["downloads"]
        if category not in CATEGORIES or type(count) is not int or count < 0:
            raise SeriesError("count_not_valid")
        counts = series.setdefault(_day(row["date"]), {})
        if category in counts:
            raise SeriesError("day_counted_twice")
        counts[category] = count
    return series


def read_series(data: bytes) -> Series:
    """Read the recorded series.

    Parameters
    ----------
    data : bytes
        The recorded file.

    Returns
    -------
    dict
        Both counts of each recorded day.

    Raises
    ------
    SeriesError
        If the header, a row or the order of the days is not the one `write_series` gives.
    """
    try:
        lines = data.decode("ascii").split("\n")
    except UnicodeError:
        raise SeriesError("series_not_valid") from None
    if lines[0] != HEADER or lines[-1] != "":
        raise SeriesError("series_not_valid")
    series: Series = {}
    for line in lines[1:-1]:
        fields = line.split(",")
        if len(fields) != 3 or any(
            re.fullmatch(r"0|[1-9]\d*", item) is None for item in fields[1:]
        ):
            raise SeriesError("series_not_valid")
        series[_day(fields[0])] = dict(zip(CATEGORIES, map(int, fields[1:]), strict=True))
    if write_series(series) != data:
        raise SeriesError("series_not_in_order")
    return series


def write_series(series: Series) -> bytes:
    """Return the file of a series: one line per day, the oldest first.

    Parameters
    ----------
    series : dict
        The counts of each day by category.

    Returns
    -------
    bytes
        The complete file; a category the service did not name for a day counts zero.
    """
    rows = [
        ",".join([day, *(str(series[day].get(category, 0)) for category in CATEGORIES)])
        for day in sorted(series)
    ]
    return ("\n".join([HEADER, *rows]) + "\n").encode("ascii")


def join(recorded: Series, fresh: Series) -> Series:
    """Return the recorded series with the fresh counts in place of the recorded ones.

    Parameters
    ----------
    recorded : dict
        The series so far.
    fresh : dict
        The counts of the service's answer.

    Returns
    -------
    dict
        A new series with every day of both.
    """
    days = sorted(recorded.keys() | fresh.keys())
    return {day: recorded.get(day, {}) | fresh.get(day, {}) for day in days}


def _git(root: Path, *arguments: str, data: bytes | None = None) -> bytes:
    """Return the output of a git command that has to succeed."""
    code, output = run_child(
        ["/usr/bin/git", *arguments],
        cwd=root,
        timeout=120,
        environment=os.environ | IDENTITY,
        input_bytes=data,
    )
    if code:
        raise SeriesError("git_command_failed")
    return output


def recorded_series(root: Path, path: str) -> tuple[str | None, bytes]:
    """Return the branch's commit and its one file.

    Parameters
    ----------
    root : pathlib.Path
        The checkout that holds the fetched branch.
    path : str
        The only path the branch may hold.

    Returns
    -------
    tuple of str or None and bytes
        No commit and an empty series when there is no branch yet.

    Raises
    ------
    SeriesError
        If the branch holds another path.
    """
    commit = _git(root, "for-each-ref", "--format=%(objectname)", BRANCH).decode("ascii").strip()
    if not commit:
        return None, write_series({})
    if _git(root, "ls-tree", "-r", "-z", "--name-only", commit) != path.encode("ascii") + b"\0":
        raise SeriesError("branch_holds_another_path")
    return commit, _git(root, "cat-file", "blob", f"{commit}:{path}")


def record(root: Path, path: str, data: bytes, parent: str | None, last_day: str) -> None:
    """Move the local branch to a new commit whose tree holds the one file.

    Parameters
    ----------
    root : pathlib.Path
        The checkout that holds the branch.
    path : str
        The path of the file, one directory deep.
    data : bytes
        The new series.
    parent : str or None
        The branch's present commit; none for its first one.
    last_day : str
        The newest day of the series, for the message.
    """
    directory, name = path.split("/")
    blob = _git(root, "hash-object", "-w", "--stdin", data=data).decode("ascii").strip()
    tree = _git(root, "mktree", data=f"100644 blob {blob}\t{name}\n".encode("ascii"))
    entry = f"040000 tree {tree.decode('ascii').strip()}\t{directory}\n"
    top = _git(root, "mktree", data=entry.encode("ascii")).decode("ascii").strip()
    parents = [] if parent is None else ["-p", parent]
    message = f"metrics: record the downloads to {last_day}"
    commit = _git(root, "commit-tree", top, *parents, "-m", message).decode("ascii").strip()
    _git(root, "update-ref", BRANCH, commit, parent or "0" * 40)


def update(root: Path, answer: Path, status: Path, output: Path) -> str:
    """Join the answer to the recorded series and leave the result in the output directory.

    Parameters
    ----------
    root : pathlib.Path
        The checkout that holds the project file and the fetched branch.
    answer : pathlib.Path
        The body of the service's answer.
    status : pathlib.Path
        The HTTP status and the exit code of the transfer, separated by a space.
    output : pathlib.Path
        The directory of the bundle and of a copy of the series; empty when nothing changed.

    Returns
    -------
    str
        One line on what happened.

    Raises
    ------
    SeriesError
        If an input is not valid, or the service has been silent for longer than the gap allowed.
    """
    distribution = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "name"
    ]
    path = f"downloads/{distribution}.csv"
    parent, before = recorded_series(root, path)
    series = read_series(before)
    fields = status.read_text(encoding="ascii", errors="replace").split()
    if len(fields) != 2:
        raise SeriesError("status_malformed")
    code, transfer = fields
    if code == "200" and transfer == TOO_LARGE:
        raise SeriesError("answer_too_large")
    if code in TRANSIENT or (code == "200" and transfer != "0"):
        oldest_allowed = (datetime.now(UTC).date() - MAX_GAP).isoformat()
        if max(series, default=oldest_allowed) < oldest_allowed:
            raise SeriesError("service_silent_for_too_long")
        return f"no answer in the time allowed (status {code}); the next run fills the gap"
    if code != "200":
        raise SeriesError("request_refused")
    series = join(series, read_answer(answer.read_bytes(), distribution))
    data = write_series(series)
    if data == before:
        return f"nothing new; days recorded: {len(series)}"
    last_day = max(series)
    record(root, path, data, parent, last_day)
    output.mkdir(parents=True)
    (output / f"{distribution}.csv").write_bytes(data)
    _git(root, "bundle", "create", "--quiet", str(output.resolve() / "metrics.bundle"), BRANCH)
    return f"recorded to {last_day}; days recorded: {len(series)}"


def main(arguments: list[str] | None = None) -> int:
    """Run the command.

    Parameters
    ----------
    arguments : list of str, optional
        The command line without the program's name; the process's own when omitted.

    Returns
    -------
    int
        0 when the series is up to date, extended or waits for the next run; 1 for a refusal.
    """
    parser = argparse.ArgumentParser(description="Join the daily downloads to the recorded series.")
    for name in ("root", "answer", "status", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    chosen = parser.parse_args(arguments)
    try:
        print(update(chosen.root, chosen.answer, chosen.status, chosen.output))
    except (SeriesError, ChildUnavailableError) as error:
        print(f"download series refused: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run_main(main))
