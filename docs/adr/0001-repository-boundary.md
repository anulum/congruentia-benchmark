<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Decision: keep the cross-domain benchmark format and its synthesis rule in Congruentia Benchmark

## Context

Comparing models across domains tempts one metric for all of them, which hides each domain's own validity window, and rolling records up into one claim tempts counting the same acquisition twice. Both errors raise claims beyond their evidence.

## Decision

**What Congruentia Benchmark owns:**

- benchmark case;
- benchmark report;
- units and windows catalogue;
- fixture pair package;
- claim synthesis.

**What it imports:** only Probantia Admission.

**Owned elsewhere:**

| Responsibility | Owner |
|---|---|
| record identity, admission and the per-record ceiling | Probantia Admission |
| domain observables, models and scorers | the domain projects |
| storing reports | Probantia Registry |

## Consequences

**What can be qualified now:** repository governance and validation tooling, before domain code exists.

**What it cannot qualify:** unimplemented schemas, checks or records.

**Architectural consequences:**

- Domains own their observables; this repository owns only how they are reported and compared.
- The synthesis reducer derives consistency and replication from the records under a frozen scope; a caller cannot supply them.
- A dependency between the group's repositories is a pinned local release (a wheel and its digest), never a sibling path or an editable install, and it points one way only.
