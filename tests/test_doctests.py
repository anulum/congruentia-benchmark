# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CONGRUENTIA-BENCHMARK — public documentation examples
"""Run the examples of every public module exactly as the documentation shows them."""

from __future__ import annotations

import doctest
from types import ModuleType

import pytest

from congruentia_benchmark import catalogue, command

#: Examples per public module. A removed example fails this count as surely as a broken one.
EXAMPLES: tuple[tuple[ModuleType, int], ...] = ((catalogue, 29), (command, 4))


@pytest.mark.parametrize(("module", "examples"), EXAMPLES, ids=["catalogue", "command"])
def test_public_examples_run_as_written(module: ModuleType, examples: int) -> None:
    """Run every docstring example of a public module, and require each to pass."""
    runner = doctest.DocTestRunner(optionflags=doctest.ELLIPSIS)
    for test in doctest.DocTestFinder(exclude_empty=True).find(module, module.__name__):
        runner.run(test)
    result = runner.summarize(verbose=False)
    assert (result.failed, result.attempted) == (0, examples)
