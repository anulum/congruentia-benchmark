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

It prints one JSON report and exits 0 when verified, 2 when refused, 3 when an input is unavailable or the report cannot be written and 4 for an invalid invocation.

## Codes in the report

A refusal names its code and the place of the fault, and never repeats content of the document. An unavailable input is reported as `input_unavailable`, an invalid invocation as `invalid_arguments`.

| Code of a refusal | Meaning |
| --- | --- |
| `byte_order_mark` | The file starts with a byte order mark. |
| `catalogue_digest_mismatch` | The citation names another catalogue. |
| `document_not_canonical` | The catalogue file is not its own RFC 8785 form. |
| `document_too_large` | The catalogue is longer than 4 MiB or the citation longer than 1 MiB. |
| `domain_duplicate` | A domain is declared twice. |
| `domain_not_signed_off` | A cited row belongs to a domain that is still pending. |
| `domain_without_rows` | A declared domain has no row. |
| `domains_not_in_canonical_order` | The domains are not sorted by name. |
| `duplicate_key` | An object holds a key twice. |
| `duplicate_row_citation` | The citation names a row twice. |
| `empty_citation` | The citation names no row. |
| `empty_text` | A text or a field label holds only blank characters. |
| `field_not_catalogued` | The field is not one of the fields of a catalogue. |
| `float_not_allowed` | A number has a fraction or an exponent. |
| `integer_out_of_range` | An integer is outside ±9007199254740991. |
| `invalid_unicode` | A string holds a lone surrogate. |
| `invalid_value` | A name, an edition, a digest, a status or a source line has an invalid form, or a case kind has no ASCII letter or digit. |
| `missing_field` | An object lacks a field. |
| `nesting_too_deep` | The document nests deeper than 64 levels. |
| `non_finite_number` | A number is infinite or not a number. |
| `not_json` | The document is not one JSON value. |
| `not_regular_file` | The path is a symbolic link, a folder, a device, a pipe or a socket. |
| `not_utf8` | The file is not UTF-8. |
| `row_domain_undeclared` | A row belongs to a domain that is not declared. |
| `row_id_duplicate` | Two rows have the same id. |
| `row_id_mismatch` | A row id is not made of the row's domain, case kind and field. |
| `row_restated` | The citation carries the text of a row. |
| `row_text_digest_mismatch` | A text differs from its digest. |
| `rows_not_in_canonical_order` | The rows are not sorted by id. |
| `sign_off_inconsistent` | A signed-off domain lacks its evidence, or a pending one has it. |
| `unexpected_field` | An object has a field that does not belong to it. |
| `unknown_row_id` | The citation names a row the catalogue does not hold. |
| `unsupported_value` | A value given to the library is none that a strict document holds. |
| `wrong_schema` | The document names another schema. |
| `wrong_type` | A value has another JSON type than its place asks for. |

::: congruentia_benchmark.catalogue
