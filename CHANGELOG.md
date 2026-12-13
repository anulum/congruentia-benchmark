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

### Changed

- The brand marks in `docs/assets` are the shared brand kit's files, byte for byte: each raster was replaced only after its decoded pixels were checked identical, so only metadata changes. The ANULUM logo, the ANULUM company logo and the Fortis Studio logo are now recorded under `LicenseRef-Owner-Supplied-Emblem`, as the owner's own marks, in REUSE.toml and the licence text; the source-provenance pins follow.
- The images carry only the house metadata set: title, author, description, copyright and licence from REUSE, creation time where the file has one, and a comment with the repository URL. Tool names, generic tool metadata and private master digests are removed. Only metadata changes: the decoded pixels of every image are unchanged, and the source-provenance pins follow the new files.

### Added

- A development container reproduces the CI environment: the Ubuntu 24.04 development-container base image, the release the CI runners use, pinned by digest; the environment the CI workflows set; the uv release CI uses, checked against the same SHA-256 before it is unpacked; and CI's own environment commands. A test keeps the container's values equal to the workflow policy's. Shell scripts join the source files whose headers are checked.
- The dependency audits also run osv-scanner on both hash-pinned locks against the OSV database. The scanner is a selected native tool: its release executable and the licence from its release commit are pinned by size and SHA-256 in native-tool-provenance.json, and the bootstrap now installs a bare executable as well as an archive member. The audit reads no ignore list, passes only when the scanner parsed exactly the pinned packages and found no known vulnerability, and counts a failed or unreachable scanner as unavailable. `make dependency-audits` verifies the scanner's identity first.
- Every CI job starts with Harden-Runner in egress-audit mode, pinned to one release commit and recorded in the workflow receipt with its action file and licence; the workflow policy admits only that input. It records each job's outbound connections and blocks none yet; the allow-list that blocks every other destination follows from those records.
- The public modules carry runnable examples: the catalogue module shows a complete catalogue verified, cited, read from a file and checked by the command, and each public function shows its use or its first refusal. A test runs them all and requires their pinned number.
- `make api-diff`, the preflight check `api-diff` and a step of the CI validation job compare the public API with the newest release tag. Both trees are analysed statically with griffe, already locked for the documentation, so no released code runs. A breaking change is refused unless the declared version raises the minor version before 1.0, or the major version from 1.0.
- The README shows the repository's concept DOI badge and says that each release is archived on Zenodo; the concept DOI always resolves to the newest archived release. CITATION.cff declares that DOI, and RELEASING.md says it does not change with a release. VALIDATION's limits no longer name a DOI. The documentation check admits exactly the badge image and its doi.org target, each as a whole link value and only while CITATION.cff declares that DOI; every other DOI or doi.org reference, in a link or in visible text, is still refused.
- Every release carries its evidence as assets of the GitHub Release: the package SBOM, the PyPI provenance of each published file and the manifest. `make dist` writes the SBOM, CycloneDX 1.6 built only from pyproject.toml and the manifest-verified files, with no timestamp and a serial number derived from the file digests, so every build of the same tag writes the same bytes; it is validated against the schema, and a runtime dependency it would not describe is refused. The build job hands it over with the distribution. `tools/release_assets.py provenance` checks that each PEP 740 bundle PyPI serves comes from this repository's publication workflow and environment and names exactly the published file and its SHA-256. RELEASING.md adds the step that checks and attaches them.
- `codemeta.json` describes the software in CodeMeta 2.0, selected by `tools/codemeta.py` from pyproject.toml, CITATION.cff and the descriptor and never written by hand. The development status follows the evidence maturity, and a value no committed input supports is refused. The repository-metadata check requires the file to equal the selection byte for byte, and the release gates read its version as a seventh release surface. pyproject.toml gains the project links (homepage, repository, documentation, issues and changelog), which PyPI shows with the next release.

### Fixed

- The documentation tests can run in parallel. The test that rebuilds the built site in the source checkout now holds an exclusive lock on `.tool-cache/site.lock`, and the tests that link or read that site hold a shared one, so parallel workers no longer see a half-built site; the tests themselves are unchanged. The validation-tooling page no longer gives a count of the required paths, which no check kept equal to the policy (it said 74).
- The README's non-claims still listed a released package, although the package is published on PyPI and the README shows its badge; they now list only a hosted service.
- The documentation check's rendered-site pass now uses the package version and the DOI the repository declares. It read them from the rendered site, where neither is declared, so an admitted release or DOI link on a documentation page would have been refused in its rendered HTML.
- The release check reads .zenodo.json strictly, refusing duplicate members, non-finite numbers and unbounded nesting, as it reads the repository descriptor. The metadata check opens each input beneath the root without following a link in any component, so a linked schemas directory is refused.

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
