<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — command reference
-->

# The congruentia-benchmark command

The package installs one command, named after the project. Each implemented capability adds one subcommand group; the first is `catalogue`:

```text
congruentia-benchmark catalogue verify CATALOGUE
congruentia-benchmark catalogue cite CATALOGUE CITATION
congruentia-benchmark --help
```

Everything after the group name goes unchanged to that group, which prints one JSON report, or its usage for `--help`, and chooses the exit code: 0 when verified, 2 when refused, 3 when an input is unavailable or the report cannot be written and 4 for an invalid invocation, also when its report cannot be written. A missing or unknown group is an invalid invocation. See the [catalogue reference](catalogue.md) for the `catalogue` group.

::: congruentia_benchmark.command
