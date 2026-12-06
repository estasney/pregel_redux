import runpy
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "example",
    sorted((Path(__file__).parents[1] / "docs" / "examples").glob("[!_]*.py")),
    ids=lambda path: path.stem,
)
def test_example_of_the_docs_runs(example: Path) -> None:
    runpy.run_path(str(example), run_name="__main__")
