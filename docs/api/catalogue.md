<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — units-and-windows catalogue reference
-->

# Units-and-windows catalogue

The catalogue keeps each domain's statement about a case kind verbatim, one row per field, under a stable `row_id`. A record cites rows by id under the catalogue's digest and never restates them.

The `catalogue` group of the [`congruentia-benchmark` command](command.md) verifies a catalogue file, or a record's citation block against it:

```text
congruentia-benchmark catalogue verify CATALOGUE
congruentia-benchmark catalogue cite CATALOGUE CITATION
```

It prints one JSON report and exits 0 when verified, 2 when refused, 3 when an input is unavailable and 4 for an invalid invocation.

::: congruentia_benchmark.catalogue
