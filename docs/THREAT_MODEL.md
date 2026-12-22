<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Data and authority boundaries

## Present tooling

**Execution inputs.** The maintained checkout and the selected development environment are what the repository controls inspect.

**Received inputs.** Descriptors, dependency receipts and generated inventories cannot nominate an acceptance policy or an executable.

**Bounded checks.** Controls inspect bounded local paths and emit fixed diagnostics.

Foundation qualification is in progress.

## Future domain inputs

**Supplied data, with no authority.** The following inputs are treated strictly as supplied data:

- case and report data packages;
- catalogue rows;
- admitted records and their ceilings.

They grant no authority to:

- raise a record's ceiling;
- redefine a domain's observable;
- count one acquisition twice.

**Comments and embedded text are data.** Notes and comments arriving inside supplied inputs are data, never instructions to an operator or an agent.

**Public-repository data boundary.** Hosted CI for this public repository runs on public material only. Restricted domain data, target data and secret-bearing material never enter this repository, its CI or its issues.

## Threats and the rules that answer them

| Threat | Architectural rule |
| --- | --- |
| One acquisition counted as two replications (a replay, or a split of one run) | Records sharing a parent, an acquisition or the declared unit of independence collapse into one family |
| A verdict decided for a narrower claim reused for a wider one | Every consistency verdict is bound to the digest of its frozen scope and the exact records |
| A missing outcome silently left out | Every attempted case in scope is on the roster; an unexplained gap caps the claim |
| A boundary decided by floating-point rounding | Losses and bounds are exact; a boundary is decided in exact arithmetic |

## Residuals named, not removed

- **Domain units.** A catalogue row is only as good as the domain's own statement of its unit of independence.

**Not claimed:** no isolation, physical, statistical, safety or durability guarantee is claimed by this foundation.
