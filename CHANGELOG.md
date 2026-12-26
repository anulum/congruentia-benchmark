<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Changelog

## [Unreleased]

<!-- towncrier release notes start -->

## [0.1.2] - 2026-12-26

### Added

- The package supports CPython 3.14 and 3.15 beside 3.13. For every push to main its tests run on the installed package
  on each of them, and once a week on the next CPython while that is in pre-release. The range follows SPEC 0 of the
  Scientific Python project: a CPython is supported for three years after its first release.
- The documentation has its own site. A workflow builds the documentation of each push to main as the site of its minor
  version and adds it to the branch `gh-pages`, beside the earlier versions; the job that may write to the repository
  runs only git. A tutorial, whose examples the checks run, joins it. The documentation check resolves rendered links
  from the site's own path and refuses one that leaves it. Every page carries the reservation of text and data mining
  that `NOTICE.md` makes. The README and the tooling page link the site.
- The package's tests also run against the installed wheel: with the lowest versions the package admits and on ARM64
  for every push to main, and with the newest released versions once a week. They are the tests of the catalogue
  verifier, the command and the strict JSON reader and the examples of the documentation; the comparison of the verifier
  with the JSON Schema runs against the checkout. A weekly report times the strict JSON reader and writer beside the
  standard library, with the uncertainty of every mean and the machine's facts. The command's reports are held to
  recorded texts, and a test holds the declared Python versions to the versions the workflows run.
- The public modules carry runnable examples: the catalogue module shows a complete catalogue verified, cited, read from
  a file and checked by the command, and each public function shows its use or its first refusal. A test runs them all
  and requires their pinned number.
- Every release carries its evidence as assets of the GitHub Release: the package SBOM in CycloneDX 1.6, the PyPI
  provenance of each published file, the lifecycle of the version in the form of ECMA-428, the known vulnerabilities as
  a CycloneDX VEX document, the signed build provenance and the manifest. A release build of its own builds the tag a
  second time on another machine and requires the same bytes; the publication workflow calls it at a pinned commit.
- `codemeta.json` describes the software in CodeMeta 2.0. `tools/codemeta.py` selects it from `pyproject.toml`,
  `CITATION.cff` and the descriptor, and a value no committed input supports is refused. `pyproject.toml` gains the
  project links, which PyPI shows with this release.
- `make api-diff`, also in the preflight and in the CI, compares the public interface with the newest release tag. Both
  trees are analysed without running released code. A breaking change is refused unless the declared version raises the
  minor version before 1.0, or the major version from 1.0.
- `make accessibility` and a step of the documentation workflow check every page of the built site against WCAG 2.0, 2.1
  and 2.2 at levels A and AA with axe-core 4.14.1, in headless Chrome with no network. A violation is refused, and so is
  a page that asks for a remote resource or whose stylesheet did not load. The documentation gains a readable footer
  contrast, underlined links in text and wrapped code blocks, and loads no web fonts from a font service.
- A weekly workflow, also run on dispatch, and `make link-check` check every external web link of the tracked Markdown
  with lychee 0.24.2. A link that still fails after three retries fails the run; a 429 answer counts as reachable. An
  ORCID identifier is asked for at ORCID's public record interface. On GitHub the run names a refusal by the funding
  page as not verified, because that page refuses some of GitHub's machines with 403; `make link-check` makes no
  exception. The workflow also opens the published documentation as a visitor does.
- `make discipline`, also in the preflight, holds the code to a complexity ceiling, a second strict type checker,
  an import-layer contract, a check of the declared dependencies, docstrings checked against signatures, the
  documented examples run as tests, runtime type checks of the package while its tests run and a dead-code report. The
  test suite runs in random order with every warning as an error, and property tests hold the strict JSON reader to
  generated values.
- `make packaging`, also in the preflight, checks the project table against its schemas and the known classifiers and, on
  the built package, the description as PyPI renders it and the contents of the wheel; `make dist` repeats the last two
  on the release files.
- Semgrep with local rules in its own workflow, a dependency review of every pull request, spelling, YAML, Markdown,
  prose, TOML and shell checks as commit hooks and in `make style`, a commit-message form hook, changelog fragments
  compiled by `make changelog`, `llms.txt` in the built site, `SECURITY-INSIGHTS.yml` and `MAINTAINERS.md`.
- Four end-to-end tests follow the repository's own instructions: installing and using the package, writing and citing
  a catalogue, reading the documentation site and contributing a change.
- A weekly job fuzzes the strict JSON reader: every generated document must be refused by name or have a canonical form
  that reads back as itself and agrees with an independent encoder.
- The dependency audits also run osv-scanner on the four hash-pinned locks against the OSV database. The audit reads no
  ignore list, passes only when the scanner parsed exactly the pinned packages and found no known vulnerability, and
  counts a failed or unreachable scanner as unavailable.
- A development container reproduces the CI environment: the Ubuntu release the CI runners use, pinned by digest, the uv
  release CI uses and CI's own environment commands. A test keeps its values equal to the workflow policy's.
- A daily job keeps the package's download figures as a series on the branch `metrics`. The job that may write to the
  repository runs only git.
- The README shows the repository's concept DOI badge and the state of the documentation build and says that each
  release is archived on Zenodo. `CITATION.cff` declares the concept DOI, which always resolves to the newest archived
  release.

### Changed

- Development, checks and releases move from CPython 3.13.16 to 3.13.18, which repairs security faults of the standard
  library. The package still admits 3.13.16, and the lane with the lowest versions runs its tests on that release. The
  interpreter that must be refused moves to 3.12.16.
- The development inputs move to their newest releases, among them hypothesis 6.179.0, mkdocs-material 9.8.3, mypy
  2.5.0, PyYAML 6.0.5, ruff 0.17.8 and uv 0.14.0, and with them the native tools and the images. PyYAML 6.0.5 bounds the
  parsing of base-60 integers (CVE-2026-142207). wheel-filename stays at 1.4.2, because check-wheel-contents 0.6.3 does
  not admit version 2. The lock is also exported as `pylock.dev.toml` and as the dependency group `dev`.
- The CodeQL action moves to 4.39.7 and its bundle to 2.27.7. Both close advisories on the exposure of registry
  credentials (GHSA-r4rr-x8p7-qv2x, GHSA-xxjw-29hm-5vc9); the workflows here never passed such credentials.
- The checks of a change run on its pull request and on pushes to main. A push to another branch no longer starts them a
  second time. Dependabot proposes version updates once a month, with the minor and patch updates of each ecosystem in
  one pull request; security updates still arrive as soon as an advisory applies.
- The tool environment is one setting. Every make target, hook and maintained command runs its tools from `.venv` in the
  checkout, or from the virtual environment the `PROJECT_ENVIRONMENT` variable names, so one environment can serve
  several checkouts that pin the same development lock.
- The tests run the installed Chrome, the installed vulnerability scanner and real small projects; scripts took their
  place before. They choose the temporary directory with the variable TMPDIR, as a user does, no longer depend on the
  developer's own Git settings, and a run keeps only the files of failed tests. The full test suite needs Google Chrome.
- The local preflight allows the complete serial test suite 1800 seconds instead of 900, and a child process started by a
  test may take 300 seconds instead of 10 to 60: loaded machines exceeded the former limits although nothing hung.
- The documentation check composes the visible text of a page once and needs less than half of its former time.
- The brand marks in `docs/assets` are the shared brand kit's files, byte for byte, and are recorded under
  `LicenseRef-Owner-Supplied-Emblem` as the owner's own marks. The images carry only the house metadata set; the decoded
  pixels of every image are unchanged.
- The licence badge of the README opens the repository's own licence file instead of a copy on a server that often does
  not answer.

### Fixed

- `congruentia-benchmark` exits with 3 or higher, as documented, when its report cannot be written. On a full device and
  on a pipe whose reader has gone the process ended with 120, and with a closed standard output it ended with a
  traceback and 1. The installed command now starts in `run`, which empties a refused output before the interpreter
  ends.
- The refusal of an unexpected field names its place and no longer repeats the field, as `CatalogueError` promises: the
  report held the refused name in full, whatever its length.
- A citation of many rows is verified in a time that grows with their number: 12,000 rows took nine seconds of processor
  time and take a fraction of one.
- `congruentia-benchmark catalogue verify --help`, the command the README shows after the installation, prints the
  usage and exits 0, as does `cite --help`. The first was read as the name of a file and answered with exit 3, the
  second was refused with exit 4.
- A download of a selected tool, of the analysis bundle or of the container's uv is repeated up to five times when its
  server fails for a short time. One such failure stopped a whole run before.
- The source-analysis job fails when the analysis reports a finding, could not read a file or left a Python file out; it
  ended successfully before, whatever the analysis found. The benchmarks are part of the analysis. A recipe of the
  Makefile stops when a command whose output it needs fails, instead of going on without the value.
- Combining the CI test shards requires complete evidence for every case. Each shard records the options that could
  narrow its run, every collected case and its exit status. A shard that did not finish cleanly or ran with a narrowing
  option is refused, and so is a collected case without exactly one passed setup, call and teardown in that order.
  Before, a missing case or a check that contradicted itself could still combine to 100 % coverage.
- The repository tools end with their documented exit code when standard output is closed or refuses the report; the
  process ended with 120 or 1 before. The shard, release and metadata checks refuse a damaged input by name, where some
  ended with a traceback. The check of a release refuses a source archive with a changed byte; it unpacked such an
  archive before.
- The recipes no longer hand the variables PYTEST_ADDOPTS and COVERAGE_RCFILE on to pytest and coverage. A value set for
  other work could hide a failing test or a line without coverage in a local run.
- The release check reads `.zenodo.json` strictly, refusing duplicate members, non-finite numbers and unbounded nesting,
  as it reads the repository descriptor. The metadata check opens each input beneath the root without following a link
  in any component, so a linked schemas directory is refused.
- The check of the source headers accepts every end year from 2026 to the present one in UTC. It knew only 2026 and
  would have refused each file changed after the turn of the year.
- The README, support, governance, architecture, roadmap and tooling pages say that the package is published and which
  capability it holds; some still denied both.
- Lists that followed a paragraph without a blank line were shown as running text in the built documentation.
- The documentation check's rendered-site pass uses the package version and the DOI the repository declares. It read
  them from the rendered site, where neither is declared, so an admitted link would have been refused there.
- The documentation tests can run in parallel: the test that rebuilds the site holds an exclusive lock, and the tests
  that read the site hold a shared one, so no worker sees a half-built site.

### Removed

- The repository descriptor no longer names a validation profile and its digests. They belonged to a document that is
  not published, so no reader could check them, and they had fallen behind it.

### Security

- Every CI job starts with Harden-Runner 2.24.1, pinned to one release commit. A job whose endpoints hosted runs have
  recorded may reach only those endpoints; the other jobs record their connections. The workflow policy holds each step
  to its exact mode and endpoint list, and a test compares the recorded lists and the jobs that stay in audit mode with
  the workflows.

## [0.1.1] - 2026-12-06

### Added

- The README shows the PyPI release with its badge and install command, and VALIDATION states the published release. After the release transition the documentation check admits exactly these release references: a link only when its whole value is the PyPI version badge, the PyPI project page or this repository's release tag of the declared version, and visible text only the two install commands, each as a whole command that names no other package, version, extra or source. Every other publication reference is still refused.
- The README shows the OpenSSF Scorecard badge. It reads the result that the Scorecard workflow publishes from the main branch and links to that result in the Scorecard viewer.

### Changed

- Each test shard's observations open with the interpreter profile: the optimisation level, pytest's assertion mode, the Python and pytest versions and the loaded plugins. The combine job refuses a missing, malformed, optimised, non-rewriting or disagreeing profile and states the common profile with the result. pytest turns its warning about an optimised interpreter into an error, so an optimised run refuses before any test.
- Release 0.1.1. The README, VALIDATION, SECURITY and the package description no longer name a version, so they stay true before and after each publication: the PyPI badge shows the current release, the README links the releases page, and this changelog lists every release.

### Fixed

- The catalogue verifier's row-id slug no longer ends in a hyphen when a long case kind is cut at the 60-character limit; such slugs were outside the documented form.
- A row's field label must not be blank, like its text. Both use one explicit class of blank characters, so a text holding only a byte order mark or an information separator is now refused too. The shipped JSON Schema requires the same, a slug character in the case kind and a structured row id, so it no longer admits rows the verifier refuses.
- A citation that carries a row's text as a key, or inside a longer string, is refused as a restatement (`row_restated`); it was refused, but as `unexpected_field`.
- The catalogue and command entry points return exit 3 or higher when their report cannot be written, instead of raising, and a symbolic link is refused by the open call itself, without a gap between check and use.
- After an independent debug audit, the release gates are tightened: the preflight runs the release version check; the lifecycle is read from repository-domain.json; a release tag must be annotated, point at the readable checked-out commit and find the tracked files unchanged; release dates must be real calendar dates; the checks read their inputs only as regular files, the manifest with a size limit and the distribution files streamed. `make dist` refuses an existing release directory, moves the file times of its second export and installs and exercises the built wheel and a wheel rebuilt from the source archive before the files can be published.
- The contributing guide and the validation tooling page no longer describe the local-only profile (main and zero remotes); they state the inventory policy the published repository enforces: branch main or a detached checkout, and no remote or only origin at the canonical public remote.

## [0.1.0] - 2026-12-05

### Added

- Repository foundation at architecture-only maturity: identity and legal texts, governance, architecture and threat model, native documentation, the seven repository validation controls, the single process launcher and seven bounded workflows.
- Five planned record schemas, declared by name only; none is registered or qualified.
- The first implemented capability, the units-and-windows catalogue verifier `congruentia_benchmark.catalogue`, run as `congruentia-benchmark catalogue verify|cite`. It verifies a catalogue that is its own RFC 8785 serialisation and refuses a record that restates a row instead of citing it. Its schema `congruentia_benchmark.units_and_windows_catalogue.v1` is qualified, and the repository moves to computational-prototype maturity.
- Three preflight checks at the installed-artefact boundary: an offline wheel build installed and exercised outside the checkout, a two-export reproducible-build comparison, and guard mutation of the package against hand-written expectations.

### Changed

- The command carries the project's name: `congruentia-benchmark`, with one subcommand group per capability, starting with `catalogue`. The earlier name `congruentia-catalogue` was never released and is removed without an alias, as the package naming convention requires.
- Outside-checkout checks use the runner's temporary directory only when it lies outside the checkout itself; otherwise the tools refuse the directory instead of guessing.
- `src` joins every code gate: Ruff, formatting, strict mypy, Bandit, the hooks, the documentation renderer, coverage and the CodeQL analysis scope. The descriptor schema gains a closed capability entry and the monotone maturity invariant, the inventory grounds each capability in tracked files, and preflight reports the requirement set that applies.
- The whole development dependency chain moves to its newest compatible versions: babel 2.18.0 → 2.19.0, backrefs 8.0 → 8.3.1, cachecontrol 0.14.4 → 0.15.0, certifi 2026.10.19 → 2026.11.20, chardet 7.6.0 → 7.7.0, charset-normalizer 3.5.2 → 3.5.3, click 8.5.0 → 8.5.1, coverage 7.17.3 → 7.18.0, cyclonedx-bom 9.0.0 → 9.0.2, cyclonedx-python-lib 11.12.0 → 11.14.0, distlib 0.4.3 → 0.4.4, filelock 4.2.1 → 4.3.2, griffelib 2.3.0 → 2.4.1, iniconfig 2.3.0 → 2.3.1, jsonpointer 3.1.1 → 3.12, librt 0.16.0 → 0.17.0, lxml 6.1.3 → 6.2.1, markdown 3.11 → 3.11.4, markdown-it-py 4.2.0 → 4.3.0, markupsafe 3.0.3 → 3.0.4, mkdocs-autorefs 1.4.4 → 1.4.5, mkdocs-material 9.8.1 → 9.8.2, mkdocstrings 1.0.6 → 1.0.8, mkdocstrings-python 2.0.9 → 2.0.11, msgpack 1.2.3 → 1.2.4, mypy-extensions 1.1.0 → 1.2.0, nodeenv 1.11.0 → 1.12.0, packaging 26.3 → 26.4, pip 26.2.1 → 26.3, platformdirs 4.12.2 → 4.14.9, pluggy 1.6.0 → 1.7.0, py-serializable 2.1.0 → 2.2.0, pymdown-extensions 12.1 → 13.1.2, pytest 9.1.1 → 9.2.0, python-dateutil 2.9.0.post0 → 4.0.0, python-discovery 1.6.1 → 1.9.9, pyyaml 6.0.3 → 6.0.4, reuse 6.2.0 → 6.3.0, rpds-py 2026.6.3 → 2026.9.1, ruff 0.16.10 → 0.17.6, stevedore 5.9.1 → 5.10.0, tomli 2.4.1 → 2.5.0, tomlkit 0.15.1 → 0.15.3, types-jsonschema 4.26.0.20260518 → 4.26.0.20261006, types-markdown 3.10.2.20260712 → 3.11.4.20261128, types-pyyaml 6.0.12.20261113 → 6.0.12.20261122, tzdata 2026.4 → 2026.6, uv 0.13.4 → 0.13.12, virtualenv 21.14.13 → 21.15.14, watchdog 6.0.0 → 7.1.1 and zizmor 1.30.1 → 1.33.1. The rejection lock moves coverage 7.17.3 → 7.18.0. Both locks are recompiled from their inputs with the current pins as preferences, the dependency receipt records each moved package, and the CI uv moves with the locked uv (0.13.12).
- The workflows pin astral-sh/setup-uv at v10.4.2, the Scorecard image of ossf/scorecard-action v2.6.0 and the CodeQL bundle 2.27.6; the workflow receipt records each new source, digest and size.
- The Scorecard workflow publishes its result to the OpenSSF Scorecard service, which the Scorecard badge reads. Its one job is the single exception to the read-only workflow rule: it holds an identity token (`id-token: write`) besides `contents: read`, runs on pushes to main and a weekly schedule, has no environment, defaults or run step, and calls the commit-pinned Scorecard action, which fails the run if the service rejects the result. The workflow policy admits exactly that job and refuses its action or an identity token anywhere else. The workflow receipt now names the image tag the pinned action runs, v2.6.0; it had recorded v2.5.0.
- CI runs the tests in four duration-balanced shards beside the repository checks. A plan job assigns every test module to exactly one shard, longest first, from the durations recorded on main. The checks run in their own scope without tests. A combine job states full acceptance only after it verifies that each shard ran exactly its planned modules, each test once, with no failure or skip, and that the shards' raw coverage combines to 100 %. The correctness workflow's jobs are held to an exact contract, and the artifact and cache actions they use have source receipts. Each shard first builds the native documentation site its documentation tests inspect, as the serial preflight's documentation check does before the tests, and runs its tests with the temporary directory outside the checkout that the serial preflight gives its tests check. Locally, make ci still runs the full serial preflight.
