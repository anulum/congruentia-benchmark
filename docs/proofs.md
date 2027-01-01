<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2027 Miroslav Šotek. All rights reserved.
© Code 2020–2027 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CONGRUENTIA-BENCHMARK — what is proved about the package
-->

# What is proved

Some statements that this documentation makes about the package are proved with [Lean](https://lean-lang.org/) for every input, and not only tried on examples. This page names each of them, the function of the package that it is about, and what the proofs leave open.

A proof speaks about a function written in Lean, not about the Python text. Two things join them:

- **The same cases.** The proved functions answer 809 cases, which make up small complete families: for example every citation of up to three ids, every order of four keys, or every label of up to four characters over an alphabet of four. The answers are tracked in `tests/proved_cases.json`. A test gives every case to the public functions of the package and compares the answers, on every supported CPython.
- **The same check for both.** The workflow *Proofs* builds the proofs with a pinned release of Lean, lets Lean compute the answers again and refuses a tracked file that differs.

## The statements

The names stand in `proofs/Proofs/`, below the namespace `Proofs`.

| Statement | Proved as | About |
|---|---|---|
| The canonical text of a document does not depend on the order in which its members are given. | `Canonical.canonical_order_free` | the canonical form in which a catalogue is read |
| The keys of an object come out strictly increasing by their UTF-16 code units. | `Canonical.members_strict` | the same |
| An integer is accepted exactly when it lies between −(2⁵³ − 1) and 2⁵³ − 1, although longer texts are refused before they are read. | `Integers.read_exact` | the strict JSON reader |
| A report that is not written never lowers the exit code. | `ExitCode.emit_never_lowers` | the command |
| A report that is not written gives 3 or higher; one that is written keeps the code. | `ExitCode.emit_exact` | the command |
| The process ends with no less than the command said, and with 3 or higher without its output. | `ExitCode.run_exact` | the installed command |
| A citation is accepted exactly when it is not empty, repeats nothing and names rows of signed-off domains only. | `Citation.accepted_exact` | `verify_citation` |
| The rows of an accepted citation come back in its order, and each is a row of a signed-off domain. | `Citation.cited_in_order` | `verify_citation` |
| A list of domains or of row ids is accepted exactly when it increases strictly. | `Order.check_exact` | `parse_catalogue` |
| The same names are accepted in one order only. | `Order.one_order` | `parse_catalogue` |
| The declared domains and those of the rows are the same exactly when the check of both passes. | `Order.cover_exact` | `parse_catalogue` |
| A slug has at most 60 characters, all of them lower-case ASCII letters, digits and single hyphens, and no hyphen at either end. | `Slug.slug_form` | `case_kind_slug` |
| A slug is its own slug. | `Slug.slug_again` | `case_kind_slug` |
| No slug holds the character that separates the parts of a row id. | `Slug.slug_without_separator` | `case_kind_slug` |
| Two rows with one id have the same domain, the same slug and the same field. | `RowId.parts_determined` | the ids of a catalogue |
| An accepted sign-off carries evidence exactly when its status is `signed_off`, and that evidence has the form of a SHA-256. | `SignOff.evidence_exact` | `parse_catalogue` |

Five of them have a condition, which the package checks or keeps by itself:

- no object repeats a key (the first two statements); the strict JSON reader refuses such a document;
- no row id is repeated in a catalogue (`Citation.accepted_exact`); `parse_catalogue` refuses such a catalogue;
- an integer is written as JSON writes it, without a zero in front of another digit (`Integers.read_exact`); the strict JSON reader refuses any other text;
- neither a domain nor a slug holds the character `/` (`RowId.parts_determined`); a domain with it is refused, and no slug has it, which is proved.

`proofs/Proofs/Audit.lean` lists the same names. It refuses to build when one of them is no theorem, or when any declaration of these files rests on more than the three axioms of Lean's own library, `propext`, `Classical.choice` and `Quot.sound`. An unfinished proof and a proof by running compiled code both rest on other ones. It follows the declarations themselves and does not ask the compiled module, which could state its axioms wrongly: `proofs/FalseTable.lean` holds a false theorem that does so, and the check wants the audit to refuse it.

## What stays outside

- **The Python text itself.** The cases show agreement on the inputs that they list. For other inputs it is an inference from the likeness of both functions, which a reader can compare.
- **The lower case of letters outside ASCII.** The proofs begin with a label whose letters are in lower case already. Python's `str.lower` does that step.
- **SHA-256.** No statement says that two different texts have different digests.
- **The syntax of JSON, files and processes.** The proofs begin with a value that has been read, and with a report that was written or not.
- **Everything that is planned.** A statement about a function that does not exist yet would describe a wish.

## Build the proofs

`make proofs` fetches Lean 4.37.1 from its release, compares it with the recorded SHA-256, builds the proofs in a copy below `.tool-cache` with every warning as an error, reads the finished terms again with the checker that comes with Lean, and compares the cases. The download has 0.7 GB and unpacks to about 3.5 GB. The release publishes no signature of its own.
