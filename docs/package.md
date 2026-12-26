<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — repository foundation
-->

# Congruentia Benchmark

Congruentia Benchmark is the repository of a planned cross-domain scientific benchmark and report format. The package publishes its first implemented capability, the units-and-windows catalogue verifier.

- `congruentia_benchmark.catalogue` verifies a catalogue of verbatim domain statements about units and windows. A catalogue file must be its own RFC 8785 serialisation, so its digest is its identity. A record must cite catalogue rows by id under that digest and is refused if it restates a row instead.
- The command `congruentia-benchmark catalogue verify CATALOGUE` checks a catalogue file, and `congruentia-benchmark catalogue cite CATALOGUE CITATION` checks a citation block against it. Each prints one JSON report and exits 0 when verified, 2 when refused, 3 when an input is unavailable or the report cannot be written and 4 for an invalid invocation.
- The schema `congruentia_benchmark.units_and_windows_catalogue.v1` ships with the package.

Cases, reports, paired conformance fixtures and the claim-synthesis reducer remain planned. This release makes no claim about them, about scoring, or about any benchmark result.

Source, documentation and the exact validation gates are in the repository at <https://github.com/anulum/congruentia-benchmark>. The licence is AGPL-3.0-or-later; a commercial licence is available.
