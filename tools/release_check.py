# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — release gates
"""Check that one release version is declared everywhere and that its artefacts are exactly the built ones.

A release is admitted only in the ``release_or_deployment`` lifecycle. Its version must be equal in
``pyproject.toml``, the package ``__version__``, the newest released ``CHANGELOG.md`` section,
``CITATION.cff`` and ``.zenodo.json``, and in the tag when one is given. The tagged commit must be the
checked-out commit and an ancestor of ``origin/main``. The distribution is exactly one source archive
and one wheel named for the version; the manifest records their SHA-256, and a downloaded copy must
equal it file for file. Two independent builds must be byte-identical.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import TextIO

from check_repository_metadata import LIFECYCLE
from command_runner import ChildUnavailableError, run_child
from wheel_boundary import SOURCE_DATE_EPOCH

PACKAGE = "congruentia_benchmark"
RELEASE_LIFECYCLE = "release_or_deployment"
MAX_INPUT_BYTES = 1_048_576
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
RELEASED_HEADING = re.compile(r"(?m)^## \[([^\]]+)\] - ([0-9]{4}-[0-9]{2}-[0-9]{2})$")
GIT = "/usr/bin/git"


class ReleaseRefusal(Exception):
    """Carry one controlled refusal with its located reason.

    Parameters
    ----------
    path : str
        Fixed input name the reason belongs to.
    code : str
        Authored diagnostic identifier.
    exit_code : int
        Refusal (2), unavailable input (3) or invalid invocation (4).
    """

    def __init__(self, path: str, code: str, exit_code: int = 2) -> None:
        super().__init__(path, code)
        self.path = path
        self.code = code
        self.exit_code = exit_code


def _text(root: Path, name: str) -> str:
    path = root / name
    try:
        if path.is_symlink():
            raise ReleaseRefusal(name, "input_link_refused")
        with path.open("rb") as stream:
            data = stream.read(MAX_INPUT_BYTES + 1)
    except OSError as error:
        raise ReleaseRefusal(name, "input_unavailable", 3) from error
    if len(data) > MAX_INPUT_BYTES:
        raise ReleaseRefusal(name, "input_limit_exceeded")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ReleaseRefusal(name, "input_not_utf8") from error


def declared_versions(root: Path) -> dict[str, str | None]:
    """Read the version every release surface declares.

    Parameters
    ----------
    root : pathlib.Path
        Repository checkout.

    Returns
    -------
    dict of str to str or None
        The version per surface; None where the surface declares none.
    """
    try:
        project = tomllib.loads(_text(root, "pyproject.toml")).get("project", {})
    except tomllib.TOMLDecodeError as error:
        raise ReleaseRefusal("pyproject.toml", "pyproject_not_toml") from error
    init = re.findall(r'(?m)^__version__ = "([^"]+)"$', _text(root, f"src/{PACKAGE}/__init__.py"))
    released = RELEASED_HEADING.findall(_text(root, "CHANGELOG.md"))
    citation = re.findall(r"(?m)^version: (\S+)$", _text(root, "CITATION.cff"))
    try:
        zenodo = json.loads(_text(root, ".zenodo.json"))
    except ValueError as error:
        raise ReleaseRefusal(".zenodo.json", "zenodo_not_json") from error
    version = project.get("version") if isinstance(project, dict) else None
    return {
        "pyproject.toml": version if isinstance(version, str) else None,
        f"src/{PACKAGE}/__init__.py": init[0] if len(init) == 1 else None,
        "CHANGELOG.md": released[0][0] if released else None,
        "CITATION.cff": citation[0] if len(citation) == 1 else None,
        ".zenodo.json": zenodo.get("version") if isinstance(zenodo, dict) else None,
    }


def check_version(root: Path, tag: str | None = None, lifecycle: str = LIFECYCLE) -> str:
    """Require one release version on every surface, and in the tag when given.

    Parameters
    ----------
    root : pathlib.Path
        Repository checkout.
    tag : str or None
        The release tag, ``v`` followed by the version.
    lifecycle : str
        The repository's declared lifecycle; only ``release_or_deployment`` admits a release.

    Returns
    -------
    str
        The agreed version.
    """
    if lifecycle != RELEASE_LIFECYCLE:
        raise ReleaseRefusal("repository-domain.json", "release_not_admitted")
    versions = declared_versions(root)
    version = versions["pyproject.toml"]
    if version is None or not VERSION.fullmatch(version):
        raise ReleaseRefusal("pyproject.toml", "version_not_released_form")
    for name, value in versions.items():
        if value != version:
            raise ReleaseRefusal(name, "version_mismatch")
    if tag is not None and tag != f"v{version}":
        raise ReleaseRefusal("tag", "version_mismatch")
    return version


def _git(root: Path, *arguments: str) -> tuple[int, str]:
    try:
        code, output = run_child([GIT, *arguments], cwd=root, timeout=30)
    except ChildUnavailableError as error:
        raise ReleaseRefusal("git", "git_unavailable", 3) from error
    return code, output.decode("utf-8", "replace").strip()


def check_tag(root: Path, tag: str, ref: str) -> str:
    """Require the run's ref to be the tag, naming the checked-out commit on ``origin/main``.

    Parameters
    ----------
    root : pathlib.Path
        Repository checkout.
    tag : str
        The release tag.
    ref : str
        The ref the workflow runs on; a dispatched run must be started on the tag itself.

    Returns
    -------
    str
        The tagged commit.
    """
    version = check_version(root, tag)
    if ref != f"refs/tags/{tag}":
        raise ReleaseRefusal("ref", "ref_not_the_tag")
    code, tagged = _git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    if code != 0:
        raise ReleaseRefusal("tag", "tag_unavailable", 3)
    _, head = _git(root, "rev-parse", "HEAD")
    if tagged != head:
        raise ReleaseRefusal("tag", "tag_not_checked_out")
    code, _ = _git(root, "merge-base", "--is-ancestor", tagged, "refs/remotes/origin/main")
    if code != 0:
        raise ReleaseRefusal("tag", "tag_not_on_main")
    return f"{version} {tagged}"


def expected_files(version: str) -> list[str]:
    """Return the two distribution file names a release of ``version`` consists of.

    Parameters
    ----------
    version : str
        The release version.

    Returns
    -------
    list of str
        The source archive and the pure-Python wheel names, sorted.
    """
    return sorted([f"{PACKAGE}-{version}.tar.gz", f"{PACKAGE}-{version}-py3-none-any.whl"])


def _digests(directory: Path) -> dict[str, str]:
    try:
        entries = sorted(directory.iterdir())
    except OSError as error:
        raise ReleaseRefusal("dist", "distribution_unavailable", 3) from error
    if any(not path.is_file() or path.is_symlink() for path in entries):
        raise ReleaseRefusal("dist", "distribution_entry_not_file")
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in entries}


def write_manifest(root: Path, dist: Path, output: Path) -> list[str]:
    """Write ``SHA256SUMS`` for exactly the two release files of the agreed version.

    Parameters
    ----------
    root : pathlib.Path
        Repository checkout.
    dist : pathlib.Path
        Directory holding the built distribution.
    output : pathlib.Path
        New manifest file.

    Returns
    -------
    list of str
        The manifest lines.
    """
    version = check_version(root)
    digests = _digests(dist)
    if sorted(digests) != expected_files(version):
        raise ReleaseRefusal("dist", "distribution_files_not_selected")
    lines = [f"{digests[name]}  {name}" for name in sorted(digests)]
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            stream.write("\n".join(lines) + "\n")
    except OSError as error:
        raise ReleaseRefusal("manifest", "manifest_output_unavailable", 3) from error
    return lines


def verify_manifest(dist: Path, manifest: Path) -> list[str]:
    """Require the distribution to equal its manifest, file for file and digest for digest.

    Parameters
    ----------
    dist : pathlib.Path
        Directory holding the downloaded distribution.
    manifest : pathlib.Path
        The build job's ``SHA256SUMS``.

    Returns
    -------
    list of str
        The verified file names.
    """
    try:
        text = manifest.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ReleaseRefusal("manifest", "manifest_unavailable", 3) from error
    recorded: dict[str, str] = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (\S+)", line)
        if match is None or match.group(2) in recorded:
            raise ReleaseRefusal("manifest", "manifest_malformed")
        recorded[match.group(2)] = match.group(1)
    if _digests(dist) != recorded:
        raise ReleaseRefusal("dist", "distribution_differs_from_manifest")
    return sorted(recorded)


def compare_builds(first: Path, second: Path) -> list[str]:
    """Require two independent builds to be byte-identical.

    Parameters
    ----------
    first, second : pathlib.Path
        The two build output directories.

    Returns
    -------
    list of str
        The identical file names.
    """
    one, two = _digests(first), _digests(second)
    if one != two:
        raise ReleaseRefusal("dist", "builds_not_identical")
    return sorted(one)


class _Arguments(argparse.Namespace):
    command: str
    root: str
    tag: str | None
    ref: str
    dist: str
    output: str
    manifest: str
    first: str
    second: str


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, exit_on_error=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("version", "tag", "manifest", "verify", "compare", "source-date-epoch"):
        command = commands.add_parser(name, exit_on_error=False)
        command.add_argument("--root", default=".")
        if name == "version":
            command.add_argument("--tag", default=None)
        if name == "tag":
            command.add_argument("--tag", required=True)
            command.add_argument("--ref", required=True)
        if name in {"manifest", "verify"}:
            command.add_argument("--dist", required=True)
        if name == "manifest":
            command.add_argument("--output", required=True)
        if name == "verify":
            command.add_argument("--manifest", required=True)
        if name == "compare":
            command.add_argument("--first", required=True)
            command.add_argument("--second", required=True)
    return parser


def _run(args: _Arguments) -> dict[str, object]:
    root = Path(args.root)
    if args.command == "version":
        return {"version": check_version(root, args.tag)}
    if args.command == "tag":
        version, commit = check_tag(root, str(args.tag), args.ref).split()
        return {"version": version, "commit": commit}
    if args.command == "manifest":
        return {"files": write_manifest(root, Path(args.dist), Path(args.output))}
    if args.command == "verify":
        return {"files": verify_manifest(Path(args.dist), Path(args.manifest))}
    if args.command == "compare":
        return {"files": compare_builds(Path(args.first), Path(args.second))}
    return {"source_date_epoch": SOURCE_DATE_EPOCH}


def main(argv: list[str] | None = None, *, output: TextIO | None = None) -> int:
    """Run one release check and write its scoped JSON report.

    Parameters
    ----------
    argv : list of str or None
        Command arguments, or the current process arguments.
    output : text stream or None
        Report destination, defaulting to standard output.

    Returns
    -------
    int
        Zero on success, 2 for refusal, 3 for unavailable input or output and 4 for invalid
        invocation. Help is informational. ``source-date-epoch`` prints the bare integer, the one
        value make and the reproducibility check share.
    """
    document: dict[str, object]
    try:
        args, unknown = _parser().parse_known_args(argv, namespace=_Arguments())
    except argparse.ArgumentError:
        unknown = ["invalid_arguments"]
    if unknown:
        document = {"gate": "release_check", "status": "invalid", "reasons": ["invalid_arguments"]}
        code = 4
    else:
        try:
            result = _run(args)
        except ReleaseRefusal as refusal:
            code = refusal.exit_code
            document = {
                "gate": "release_check",
                "command": args.command,
                "status": {2: "refused", 3: "unavailable", 4: "invalid"}[code],
                "reasons": [{"path": refusal.path, "code": refusal.code}],
            }
        else:
            code = 0
            document = {
                "gate": "release_check",
                "command": args.command,
                "status": "pass",
                **result,
            }
    text = json.dumps(document, sort_keys=True, indent=2) + "\n"
    if code == 0 and document.get("command") == "source-date-epoch":
        text = f"{SOURCE_DATE_EPOCH}\n"
    destination = sys.stdout if output is None else output
    try:
        destination.write(text)
        destination.flush()
    except (OSError, ValueError):
        return max(3, code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
