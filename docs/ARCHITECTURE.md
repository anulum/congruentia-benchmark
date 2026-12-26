<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Repository architecture

## Current executable tooling

**What it contains:** the repository's metadata, source-provenance, workflow, dependency-alignment, documentation, inventory and preflight controls.

**What each control does:** it inspects its fixed, declared local scope.

**What received metadata cannot do:** select another acceptance policy or grant domain authority.

Foundation qualification is in progress.

## Intended domain boundaries

| Record | Responsibility | Required evidence |
| --- | --- | --- |
| Benchmark case | One scoped comparison | Observable, unit, window, reference and analysis edition, frozen before opening |
| Benchmark report | Outcomes and their accounting | Cohort, separate missing, abstained and zero counts, exact losses |
| Units and windows catalogue | Domain units of independence | One row per domain, case kind and field; cited only after the domain signed off |
| Fixture pair package | Conformance data | Passing record, lossy mutation and expected outcome per rule |
| Claim synthesis | A bounded multi-record claim | Frozen scope digest, family counts on the declared unit, completeness against the roster |

## Isolation

- **No domain scorer.** Domain scorers run in their own projects; their outputs arrive as data.
- **Exact arithmetic.** Losses are exact decimals or reduced rationals; binary floating point never decides a boundary.
- **Dependencies.** A dependency between the group's repositories is a pinned local release (a wheel and its digest), never a sibling path or an editable install, and it points one way only.

## Planned record schemas

- `congruentia_benchmark.case.v1`
- `congruentia_benchmark.report.v1`
- `congruentia_benchmark.units_and_windows_catalogue.v1`
- `congruentia_benchmark.fixture_pair_package.v1`
- `congruentia_benchmark.claim_synthesis.v1`

Of these identifiers, only the units-and-windows catalogue schema is implemented and qualified here, through its verifier and tests. The others are planned. None is registered.

Read [validation tooling](validation-tooling.md) for the executable repository interfaces.
