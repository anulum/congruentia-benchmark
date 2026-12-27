# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — journeys of a user, an author, a visitor and a contributor
"""Follow four people from their first step to their last, with real commands, files, processes and HTTP.

A journey takes its commands from the page the person reads, so the page and the behaviour cannot drift apart. Every step
uses what the step before it left behind. Nothing comes from the network: files that the locked environment and the
checkout already hold take the place of the package index and of the tool downloads.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import urlopen

import pytest

from project_environment import environment_executable

ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENT = ROOT / environment_executable("python").parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
IDENTITY = {
    "GIT_AUTHOR_NAME": "Journey",
    "GIT_AUTHOR_EMAIL": "journey@example.invalid",
    "GIT_COMMITTER_NAME": "Journey",
    "GIT_COMMITTER_EMAIL": "journey@example.invalid",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def _run(
    command: list[str], cwd: Path, environment: dict[str, str], *, expected: int = 0
) -> subprocess.CompletedProcess[str]:
    """Run one step to its end and hold it to the exit code the person would see."""
    completed = subprocess.run(
        command, cwd=cwd, env=environment, capture_output=True, text=True, check=False, timeout=900
    )
    assert completed.returncode == expected, completed.stdout + completed.stderr
    return completed


def _checkout(directory: Path) -> Path:
    """Return a checkout of this version with a history of its own."""
    _run(
        ["/usr/bin/git", "checkout-index", "--all", f"--prefix={directory}/"],
        ROOT,
        dict(os.environ),
    )
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(directory.parent), **IDENTITY}
    for arguments in (["init", "--quiet", "--initial-branch=main"], ["add", "--all"]):
        _run(["/usr/bin/git", *arguments], directory, environment)
    _run(
        ["/usr/bin/git", "commit", "--quiet", "--message", "chore: this version"],
        directory,
        environment,
    )
    return directory


def _printed_commands(page: str, heading: str) -> list[str]:
    """Return the lines of the first code block under one heading of a page."""
    section = (ROOT / page).read_text(encoding="utf-8").partition(f"\n## {heading}\n")[2]
    block = re.search(r"^```\w+\n(.*?)^```$", section, re.S | re.M)
    assert block is not None
    return block[1].splitlines()


@pytest.fixture(scope="module")
def installed(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, str], str]:
    """Follow the installation of the README; return the user's variables and what the last command printed."""
    base = tmp_path_factory.mktemp("reader")
    checkout = _checkout(base / "checkout")
    own, index, home = base / "environment", base / "index", base / "home"
    home.mkdir()
    plain = {"PATH": "/usr/bin:/bin", "HOME": str(home), "UV_CACHE_DIR": str(base / "cache")}
    # The index would serve the wheel of the newest release; this folder serves the wheel of this version.
    build = "build --wheel --offline --no-config --no-build-isolation --out-dir".split()
    python = ["--python", str(ENVIRONMENT / "bin/python")]
    _run([str(ENVIRONMENT / "bin/uv"), *build, str(index), *python, str(checkout)], base, plain)
    _run([str(ENVIRONMENT / "bin/python"), "-m", "venv", str(own)], base, plain)
    variables = {
        "PATH": f"{own / 'bin'}:/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(base),
        "PIP_NO_INDEX": "1",
        "PIP_FIND_LINKS": str(index),
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
    }
    printed = ""
    for line in _printed_commands("README.md", "Install"):
        printed = _run(["/bin/bash", "-c", line], home, variables).stdout
    return variables, printed


def test_a_reader_installs_the_package_as_the_readme_says(
    installed: tuple[dict[str, str], str],
) -> None:
    """Run the README's own commands: the package installs, and the last one explains the command."""
    variables, printed = installed
    assert printed.startswith("usage: congruentia-benchmark catalogue verify CATALOGUE\n")
    program = f"from importlib.metadata import version; print(version({PROJECT['name']!r}))"
    seen = _run(
        ["/bin/bash", "-c", 'exec python -I -c "$0"', program], Path(variables["HOME"]), variables
    )
    assert seen.stdout.strip() == PROJECT["version"]


def test_an_author_writes_a_catalogue_and_a_record_cites_it(
    installed: tuple[dict[str, str], str], tmp_path: Path
) -> None:
    """Write, correct, verify, cite, and lose the citation when the catalogue's text changes."""
    variables, _ = installed

    def command(*arguments: str, expected: int = 0) -> dict[str, Any]:
        line = [str(shutil.which(PROJECT["name"], path=variables["PATH"])), "catalogue", *arguments]
        report: dict[str, Any] = json.loads(
            _run(line, tmp_path, variables, expected=expected).stdout
        )
        return report

    def canonical() -> bytes:
        return json.dumps(
            document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()

    text = "Two runs share one seed; the seed is the unit."
    row: dict[str, Any] = {
        "row_id": "timing-domain/timing-run/unit_of_independence",
        "domain": "timing-domain",
        "case_kind": "Timing run",
        "field": "unit_of_independence",
        "field_label": "Unit of independence",
        "text": text,
        "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "source": {"sha256": "5" * 64, "line": 3},
    }
    document = {
        "schema": "congruentia_benchmark.units_and_windows_catalogue.v1",
        "catalogue_id": "author-journey",
        "edition": "0.1.0",
        "domains": [
            {"domain": "timing-domain", "status": "signed_off", "evidence_sha256": "e" * 64}
        ],
        "rows": [row],
    }
    catalogue = tmp_path / "catalogue.json"
    catalogue.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    assert command("verify", "catalogue.json", expected=2)["code"] == "document_not_canonical"
    catalogue.write_bytes(canonical())
    verified = command("verify", "catalogue.json")
    assert verified["status"] == "verified"
    citation = {"catalogue_sha256": verified["catalogue_sha256"], "row_ids": [row["row_id"]]}
    (tmp_path / "citation.json").write_text(json.dumps(citation), encoding="utf-8")
    assert command("cite", "catalogue.json", "citation.json") == {**citation, "status": "verified"}
    row["text"] = "Every run is its own unit."
    catalogue.write_bytes(canonical())
    assert command("verify", "catalogue.json", expected=2)["code"] == "row_text_digest_mismatch"
    row["text_sha256"] = hashlib.sha256(row["text"].encode()).hexdigest()
    catalogue.write_bytes(canonical())
    assert command("verify", "catalogue.json")["catalogue_sha256"] != citation["catalogue_sha256"]
    refused = command("cite", "catalogue.json", "citation.json", expected=2)
    assert refused["code"] == "catalogue_digest_mismatch"


class _Page(HTMLParser):
    """The links of one page by the text a visitor reads, and where the page sends them on its own."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.links: dict[str, str] = {}
        self.forward: str | None = None
        self.words: list[str] = []
        self._open: str | None = None
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Remember an open link and a refresh of the page."""
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self._open = values["href"]
        if tag == "meta" and values.get("http-equiv") == "refresh":
            self.forward = str(values.get("content")).partition("url=")[2]

    def handle_endtag(self, tag: str) -> None:
        """Close the open link."""
        if tag == "a":
            self._open = None

    def handle_data(self, data: str) -> None:
        """Take the words of the page and the text of the open link."""
        words = " ".join(data.split())
        if words:
            self.words.append(words)
            if self._open is not None:
                self.links.setdefault(words, self._open)


@pytest.fixture
def public_address(tmp_path: Path) -> Iterator[str]:
    """Publish this version into a branch as the site workflow does, and serve the branch under its public path."""
    remote = tmp_path / "remote.git"
    checkout = _checkout(tmp_path / "checkout")
    git = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), **IDENTITY}
    _run(["/usr/bin/git", "init", "--quiet", "--bare", str(remote)], tmp_path, git)
    _run(["/usr/bin/git", "remote", "add", "origin", str(remote)], checkout, git)
    _run(
        ["/usr/bin/make", "site", f"PROJECT_ENVIRONMENT={ENVIRONMENT}"],
        checkout,
        {**git, "LANG": "C.UTF-8"},
    )
    bundle = checkout / ".tool-cache/site-bundle/site.bundle"
    served = tmp_path / "host" / PROJECT["name"]
    _run(
        ["/usr/bin/git", "clone", "--quiet", "--branch", "gh-pages", str(bundle), str(served)],
        tmp_path,
        git,
    )
    server = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-u",
            "-m",
            "http.server",
            "--bind",
            "127.0.0.1",
            "--directory",
            str(served.parent),
            "0",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    try:
        assert server.stdout is not None
        port = re.search(r"port (\d+)", server.stdout.readline())
        assert port is not None
        yield f"http://127.0.0.1:{port[1]}/{PROJECT['name']}/"
    finally:
        server.terminate()
        server.communicate(timeout=300)


def test_a_visitor_reaches_every_page_from_the_public_address(public_address: str) -> None:
    """Open the public address, be sent to the newest version, and follow the navigation to the tutorial's reference."""

    def visit(address: str) -> tuple[str, _Page]:
        with urlopen(address, timeout=300) as answer:
            assert answer.status == 200
            return answer.url, _Page(answer.read().decode("utf-8"))

    address, page = visit(public_address)
    assert page.forward is not None
    address, page = visit(urljoin(address, page.forward))
    newest = address
    assert newest == public_address + "latest/"
    navigation = dict(page.links)
    for label in ("Tutorial", "catalogue reference"):
        address, page = visit(urljoin(address, page.links[label]))
    assert "CatalogueError" in " ".join(page.words)
    assert {"Architecture", "Contributing", "Reporting a concern"} <= set(navigation)
    for label, target in navigation.items():
        if "://" not in target:
            assert visit(urljoin(newest, target))[1].words, label
    with urlopen(public_address + "versions.json", timeout=300) as answer:
        versions: list[dict[str, Any]] = json.load(answer)
    assert [entry["version"] for entry in versions] == [PROJECT["version"].rpartition(".")[0]]


def test_a_contributor_is_stopped_by_two_faults_and_then_commits(tmp_path: Path) -> None:
    """Prepare a checkout as the guide says, commit a spelling and a subject fault, and commit once both are gone."""
    checkout = _checkout(tmp_path / "checkout")
    guide = " ".join((ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8").split())
    install = re.search(r"commit-message hooks with \.venv/bin/(pre-commit install)\.", guide)
    assert install is not None and "Run make native-tools before hooks" in guide
    # The guide's own setting for one environment that serves several checkouts.
    assert "set PROJECT_ENVIRONMENT to that environment's path" in guide
    variables = {
        "PATH": f"{ENVIRONMENT / 'bin'}:/usr/bin:/bin",
        "HOME": str(tmp_path),
        "TMPDIR": str(tmp_path),
        "LANG": "C.UTF-8",
        "PROJECT_ENVIRONMENT": str(ENVIRONMENT),
        "PRE_COMMIT_HOME": str(tmp_path / "pre-commit"),
        **IDENTITY,
    }
    # The downloads the guide's command would fetch; it checks every one of them again.
    shutil.copytree(
        ROOT / ".tool-cache/native-downloads", checkout / ".tool-cache/native-downloads"
    )
    _run(["/usr/bin/make", "native-tools"], checkout, variables)
    _run([str(ENVIRONMENT / "bin" / install[1].split()[0]), "install"], checkout, variables)
    page = checkout / "docs/tutorials/verify-a-catalogue.md"
    text = page.read_text(encoding="utf-8")

    def commit(sentence: str, subject: str, expected: int) -> tuple[list[str], str]:
        """Record one change and return the names of the checks that refused it and everything printed."""
        page.write_text(f"{text}\n{sentence}\n", encoding="utf-8")
        _run(["/usr/bin/git", "add", "docs/tutorials/verify-a-catalogue.md"], checkout, variables)
        done = _run(
            ["/usr/bin/git", "commit", "--message", subject], checkout, variables, expected=expected
        )
        printed = done.stdout + done.stderr
        return re.findall(r"^(.+?)\.+Failed$", printed, re.MULTILINE), printed

    head = ["/usr/bin/git", "rev-list", "--count", "HEAD"]
    refused, printed = commit("The color of a table does not matter.", "docs: name the format", 1)
    assert refused == ["Prose style"], printed
    assert "'colour', not 'color'" in printed
    refused, printed = commit("The file ends without a line break.", "name the format", 1)
    assert refused == ["Conventional commit subject"], printed
    assert _run(head, checkout, variables).stdout == "1\n"
    refused, printed = commit("The file ends without a line break.", "docs: name the format", 0)
    assert refused == [], printed
    assert _run(head, checkout, variables).stdout == "2\n"
