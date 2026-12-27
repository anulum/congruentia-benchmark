<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — changelog entry
-->

The JSON Schema of the catalogue refuses a name, number or digest that ends with a line feed, also in a validator whose
`$` matches before a final line feed, as Python's does. `congruentia-benchmark catalogue verify` always refused such a
value, so no catalogue changes its answer.
