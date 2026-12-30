<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Validation

This checkout's repository foundation is under qualification. Another repository's tests or coverage do not qualify it.

**Not qualified here:**

- any case or report schema;
- any validator, score or synthesis;
- any benchmark result.

## Maintained scope

The Python repository controls and their dedicated tests are enrolled in:

- Ruff linting and formatting;
- strict mypy;
- native NumPy-style documentation;
- statement and branch coverage.

**Coverage target:** full meaningful coverage of every maintained source file.

**Test surface:** each repository control exposes a public entry point tested on both success and refusal paths.

## Units-and-windows catalogue

The first implemented capability is the catalogue verifier, `congruentia_benchmark.catalogue`, run as `congruentia-benchmark catalogue verify|cite` through the command module `congruentia_benchmark.command`.

**What its tests establish** (`tests/test_catalogue.py`, `tests/test_strict_json.py`, `tests/test_command.py`):

- a catalogue file must be its own RFC 8785 serialisation, so the file digest is the catalogue identity;
- strict JSON: duplicate keys, binary floats, non-finite numbers, integers outside I-JSON, lone surrogates and excess nesting are refused;
- every row's id is its domain, case-kind slug and field, and its text matches its digest;
- domains and rows are unique and in canonical order, and every row's domain is declared;
- a citation names the catalogue digest and row ids only; a restated row, any other content, an unknown or repeated row and a row of a domain without sign-off are refused;
- the canonical bytes match independently produced reference vectors.

**Proved statements.** Sixteen statements about the canonical form, integers, citations, the order of names, slugs, row ids, sign-offs and exit codes are proved with Lean, and the tests compare the package with the proved functions on 809 cases. The page `docs/proofs.md` names each statement and what stays outside.

**Installed artefact.** The preflight builds the wheel offline from the hash-locked environment, installs it in a fresh environment outside the checkout and runs the command from the installed package. It also checks that two builds from separate exports are byte-identical, and that removing or weakening any decision guard of the package makes a test fail.

**Limits.** The tests use a synthetic catalogue of invented statements. The domains' signed catalogue is a separate data package and is not part of this repository. The verifier checks form and integrity, never whether a domain's statement is correct.

## Local and CI entry points

- **Environment:** the selected interpreter and hash-locked dependencies in [Contributing](CONTRIBUTING.md).
- **Named make targets:** inspect their declared local scopes only.
- **Full runs:** full `make ci` and `make preflight` belong in CI or in an admitted pre-push environment.
- **Partial preflight:** records omitted checks as not run and never clears whole-repository acceptance.
- **Public CI:** runs on public material only.

## Release

The package is published on PyPI. Each release's build job requires two byte-identical builds of the wheel and the source archive before it writes the manifest, and each published file carries a PEP 740 attestation from this repository's publication workflow. The release steps are in the repository's RELEASING.md.

## Evidence limits

- **Comparisons.** A report compares models only within the windows its cases declare.
- **Workflows.** A static workflow policy check is not hosted execution.

**The maintained repository controls do not establish:**

- domain correctness;
- hosted acceptance.
