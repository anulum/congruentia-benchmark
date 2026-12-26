<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

<p align="center">
  <img src="docs/assets/congruentia_benchmark_header.png" width="1280" alt="Congruentia Benchmark — cross-domain benchmark and report format">
</p>

# Congruentia Benchmark

[![Repository correctness](https://github.com/anulum/congruentia-benchmark/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/anulum/congruentia-benchmark/actions/workflows/ci.yml)
[![Documentation](https://github.com/anulum/congruentia-benchmark/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/anulum/congruentia-benchmark/actions/workflows/docs.yml)
[![Coverage](https://codecov.io/gh/anulum/congruentia-benchmark/graph/badge.svg)](https://codecov.io/gh/anulum/congruentia-benchmark)
[![PyPI](https://img.shields.io/pypi/v/congruentia-benchmark)](https://pypi.org/project/congruentia-benchmark/)
[![Downloads](https://img.shields.io/pypi/dm/congruentia-benchmark)](https://pypistats.org/packages/congruentia-benchmark)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/anulum)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-anulum-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/anulum)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![REUSE status](https://api.reuse.software/badge/github.com/anulum/congruentia-benchmark)](https://api.reuse.software/info/github.com/anulum/congruentia-benchmark)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17488/badge)](https://www.bestpractices.dev/projects/17488)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/anulum/congruentia-benchmark/badge)](https://scorecard.dev/viewer/?uri=github.com/anulum/congruentia-benchmark)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24906553.svg)](https://doi.org/10.5281/zenodo.24906553)

Congruentia Benchmark is being built to compare scientific models across domains without forcing one metric on all of them, and to measure how well a model knows the limits of its own validity. It covers:

- a benchmark case and report format that carries each domain's own observable, unit and validity window;
- a reference validator for that format;
- paired conformance fixtures: one record that must pass and one lossy mutation that must fail;
- a catalogue of units of independence and validity windows, filled by each domain;
- a claim-synthesis reducer that rolls several records up into one bounded claim.

Congruentia Benchmark is part of the **Scientific Discovery and Experimentation** group (SCIENTIFIC-DISCOVERY-AND-EXPERIMENTATION). The [group and project map](https://github.com/anulum/probantia/blob/main/docs/ecosystem.md) shows the group's seven repositories, their dependencies and where this repository sits.

**What this checkout holds:** the units-and-windows catalogue verifier, published as the package `congruentia-benchmark`, with the repository's validation tooling and documentation. Full foundation qualification is in progress.

There is no validate, score or synthesise command, no registered case or report format, and no benchmark result or synthesis.

**What does not exist yet:**

- a case or report validator;
- a scoring or synthesis implementation;
- a registered case or report schema;
- any benchmark result.

## Boundary

**What this project owns:**

| Record | Scope |
|---|---|
| Benchmark case | The scoped observable, quantity, unit, validity domain, reference and analysis edition of one comparison |
| Benchmark report | Outcomes per case with the evaluation cohort, missing and abstained entries counted apart, exact losses and the admitted claim ceiling |
| Units and windows catalogue | Each domain's unit of independence and validity window, cited by records rather than restated |
| Fixture pair package | A passing record and a lossy mutation per rule, with hand-stated expectations |
| Claim synthesis | A multi-record ceiling bound to its frozen scope, with lineage-disjoint replication counted on the declared unit |

**Static imports allowed by the design, none of them made yet:** only Probantia Admission. A dependency between the group's repositories is a pinned local release (a wheel and its digest), never a sibling path or an editable install, and it points one way only.

**Records read without importing their code:**

| Source | Records consumed |
|---|---|
| Domain projects | case and report data packages and catalogue rows, as data |
| Shared measurement contracts | the measured-quantity contract of the portfolio, consumed rather than redefined |

**Planned downstream:** Probantia, Probantia Experiments, Probantia Registry and Probantia Agent Calibration import it.

**Explicit non-claims and operating boundaries:**

- The format never forces one metric across domains; each case carries its own observable.
- A missing acquisition, an abstention and an actual zero are three different entries.
- A synthesis never raises a ceiling above its weakest in-scope record.
- A simulator never replicates hardware.

## Current tooling

Repository controls inspect:

- metadata and source attribution;
- workflows and dependency alignment;
- native documentation and repository inventory;
- preflight orchestration.

Metadata declares computational-prototype maturity with one implemented capability, the units-and-windows catalogue verifier, and an empty claim inventory.

## Install

The catalogue verifier is published on PyPI ([release notes](https://github.com/anulum/congruentia-benchmark/releases)). It needs Python 3.13.16 or later, up to 3.15:

```bash
pip install congruentia-benchmark
congruentia-benchmark catalogue verify --help
```

Each published file carries a PEP 740 attestation from this repository's publication workflow.

## Units-and-windows catalogue

`congruentia_benchmark.catalogue` verifies a catalogue of verbatim domain statements and the records that cite its rows. The command `congruentia-benchmark catalogue verify` checks a catalogue file, and `congruentia-benchmark catalogue cite` checks a citation block against it; each prints one JSON report. See the [catalogue reference](docs/api/catalogue.md) and [Validation](VALIDATION.md#units-and-windows-catalogue).

- Use the exact environment in [Contributing](CONTRIBUTING.md).
- Full CI and preflight belong in CI or in an explicitly admitted pre-push environment.
- See [Validation](VALIDATION.md) for the maintained validation scope.

## Intended evidence

Every report will bind its cases, scorer and data by digest, carry exact decimal or rational losses, and state the claim ceiling admitted for each record it rests on.

Of the planned record schemas, only the units-and-windows catalogue schema is qualified here, through its verifier and tests. None is registered.

## Documentation and support

The [documentation](https://anulum.github.io/congruentia-benchmark/) has a tutorial, the command reference and the validation tooling. Read also [Architecture](ARCHITECTURE.md), [support](SUPPORT.md), [security reporting](SECURITY.md) and [citation metadata](CITATION.cff). Each release is archived on Zenodo. The DOI badge links the concept DOI, which always resolves to the newest archived release.

**Not claimed:**

- a hosted service;
- a benchmark result, a leaderboard or a synthesis.

## Licence

Source is licensed under [AGPL-3.0-or-later](LICENSE). A commercial licence is available through the contact in [NOTICE](NOTICE.md).

<p align="center">
  <a href="https://www.anulum.li">
    <img src="docs/assets/protoscience_logo.png" height="44" alt="PROTOSCIENCE">
  </a>
  <br><br>
  <a href="https://www.anulum.li">
    <img src="docs/assets/brand/anulum_aaa_transparent.png" height="70" alt="ANULUM">
  </a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.anulum.li">
    <img src="docs/assets/fortis_studio_logo.jpg" height="70" alt="Fortis Studio">
  </a>
  <br>
  <em>Developed by <a href="https://www.anulum.li">ANULUM</a> / Fortis Studio under PROTOSCIENCE</em>
</p>

## Text and data mining reservation

The rightsholder, Miroslav Šotek (ANULUM), expressly reserves the use of the
works in this repository for text and data mining, including the collection of
this content for, and its use in, training, fine-tuning or evaluating machine
learning and artificial intelligence models, in accordance with Article 4(3) of
Directive (EU) 2019/790 and the national provisions transposing it.

No permission for such use has been granted beyond what the licence in
`LICENSE` grants. This reservation does not change that licence: uses the
licence permits remain permitted on its terms, including its attribution and
share-alike conditions.

Reservation made on 2026-12-03. Requests for permission: contact the
rightsholder through the contact listed in this repository.
