<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — tutorial
-->

# Verify a catalogue and cite a row

This page takes a few minutes. It writes a small catalogue, verifies it, cites one row and shows how a changed text is refused. The checks run every example on this page and compare its output.

## Install the package

With CPython 3.13.16 or a later 3.13 release:

```text
pip install congruentia-benchmark
congruentia-benchmark catalogue verify CATALOGUE
```

The second command prints one JSON report for the catalogue file it is given.

## Write a catalogue

Each row states one text and its SHA-256 digest. The row's identifier joins the domain, the short form of the case kind and the field.

```pycon
>>> import hashlib
>>> import json
>>> from congruentia_benchmark.catalogue import SCHEMA_ID, case_kind_slug
>>> text = "Energy per site, in J."
>>> row = {
...     "row_id": "alpha-domain/" + case_kind_slug("Lattice sweep (exact)") + "/observables",
...     "domain": "alpha-domain",
...     "case_kind": "Lattice sweep (exact)",
...     "field": "observables",
...     "field_label": "Observables",
...     "text": text,
...     "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
...     "source": {"sha256": "5" * 64, "line": 1},
... }
>>> document = {
...     "schema": SCHEMA_ID,
...     "catalogue_id": "units-and-windows",
...     "edition": "0.1.0",
...     "domains": [
...         {"domain": "alpha-domain", "status": "signed_off", "evidence_sha256": "e" * 64}
...     ],
...     "rows": [row],
... }

```

A catalogue file holds the canonical form of the document: sorted names, no spaces and no line break at the end.

```pycon
>>> def canonical(value):
...     text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
...     return text.encode("utf-8")
>>> data = canonical(document)

```

## Verify it

`parse_catalogue` checks every digest, identifier and order and returns the catalogue with the digest of its bytes.

```pycon
>>> from congruentia_benchmark.catalogue import parse_catalogue
>>> catalogue = parse_catalogue(data)
>>> catalogue.catalogue_id, catalogue.edition, len(catalogue.rows)
('units-and-windows', '0.1.0', 1)
>>> catalogue.catalogue_sha256 == hashlib.sha256(data).hexdigest()
True

```

## Cite a row

A record points at rows by identifier under the catalogue's digest. It does not repeat their text.

```pycon
>>> from congruentia_benchmark.catalogue import verify_citation
>>> citation = {"catalogue_sha256": catalogue.catalogue_sha256, "row_ids": [row["row_id"]]}
>>> [cited.text for cited in verify_citation(catalogue, citation).rows]
['Energy per site, in J.']

```

## See a refusal

A changed text no longer fits its digest. The exception carries a fixed code.

```pycon
>>> from congruentia_benchmark.catalogue import CatalogueError
>>> row["text"] = "Energy per site, in eV."
>>> try:
...     parse_catalogue(canonical(document))
... except CatalogueError as refused:
...     print(refused.code)
row_text_digest_mismatch

```

The [command reference](../api/command.md) and the [catalogue reference](../api/catalogue.md) list every code.
