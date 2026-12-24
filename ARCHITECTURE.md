<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Architecture

## Current executable surface

The checkout contains:

- the package `congruentia-benchmark` with the units-and-windows catalogue verifier and its command;
- repository validation tooling;
- dedicated tests;
- workflow definitions;
- native documentation.

One domain component is implemented, the units-and-windows catalogue verifier. The metadata records this capability and its catalogue schema, and no claim. Cases, reports, fixture pairs and claim synthesis are planned.

## Intended data flow

1. **Case.** A domain states its observable, unit, validity window and reference before any outcome is opened.
2. **Report.** Outcomes are reported per case, with missing, abstained and zero entries counted apart.
3. **Validation.** The reference validator checks every report against the format and the catalogue.
4. **Synthesis.** Several admitted records roll up into one claim only under a scope frozen before opening.

## Ownership

**This project owns** the planned Congruentia Benchmark records and their boundary rules.

**Owned elsewhere:**

| Responsibility | Owner |
|---|---|
| record identity, admission and the per-record ceiling | Probantia Admission |
| domain observables, models and scorers | the domain projects |
| storing reports | Probantia Registry |

## Interpretation

- **No single number.** A cross-domain comparison reports each domain on its own terms.
- **Knowing one's limits is scored.** A model is credited for stating where it is not valid.

Read [the documentation architecture](docs/ARCHITECTURE.md) for the planned records, domain rules and schema identifiers.
