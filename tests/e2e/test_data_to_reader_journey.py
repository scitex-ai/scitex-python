"""From a data file to the page a reader opens, with the installed packages only.

One small project goes the whole way:

    data/ages.csv -> script (session + io) -> claim -> PDF (writer) -> bundle -> page

Each package tests its own part. This test holds what no part can see: that the
number printed in the PDF is the one the script computed, that the reader's page
shows it with its script and its data file, and that a change of the data file
afterwards takes the "verified" away.

Real programs in subprocesses, a real PostgreSQL store, real TeX. No mocks.
The store comes from SCITEX_STORE_DSN; without it, without TeX or without yq
the test is skipped.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("scitex_session")

BIN = Path(sys.executable).parent
PROGRAMS = ("scitex-writer", "scitex-clew", "scitex-live-paper")


def _has_tex():
    """TeX on the path, or the TeX container that scitex-writer uses instead."""
    image = Path.home() / ".scitex" / "writer" / "containers" / "texlive.sif"
    image = Path(os.environ.get("STXW_TEXLIVE_APPTAINER_SIF") or image)
    in_container = image.is_file() and shutil.which("apptainer") is not None
    # Writer asks for latexdiff too; a TeX without it stops before the first page.
    on_path = all(shutil.which(name) for name in ("pdflatex", "latexdiff"))
    return on_path or in_container


pytestmark = [
    pytest.mark.slow,
    # Two whole PDFs and a dozen programs: minutes, not the suite's 60 seconds.
    pytest.mark.timeout(900),
    pytest.mark.skipif(
        not all((BIN / name).exists() for name in PROGRAMS),
        reason="needs scitex-writer, scitex-clew and scitex-live-paper",
    ),
    pytest.mark.skipif(not _has_tex(), reason="needs TeX"),
    pytest.mark.skipif(shutil.which("yq") is None, reason="the engine needs yq"),
    pytest.mark.skipif(
        not os.environ.get("SCITEX_STORE_DSN"), reason="needs a throwaway store"
    ),
]

AGES = "person,age\n1,31\n2,42\n3,53\n4,64\n"
MEAN = "47.5"

SCRIPT = '''"""Mean age of the people in the data file."""
import csv

import scitex_io as io
import scitex_session as session


@session.session
def main(CONFIG=session.INJECTED):
    rows = io.load("data/ages.csv")
    ages = [float(a) for a in rows["age"]]
    io.save({"mean_age": sum(ages) / len(ages)}, "age.json")
    return 0


if __name__ == "__main__":
    main()
'''

ABSTRACT = (
    "\\begin{abstract}\n"
    "The people were \\clewval{mean_age} years old on average.\n"
    "\\end{abstract}\n"
)


def _run(project, *command):
    done = subprocess.run(
        [str(c) for c in command],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=600,
        env={**os.environ, "GIT_CEILING_DIRECTORIES": str(project.parent)},
    )
    assert done.returncode == 0, (
        f"{command}: exit {done.returncode}\n{done.stdout[-1500:]}\n{done.stderr[-1500:]}"
    )
    return done.stdout


@pytest.fixture(scope="module")
def paper(tmp_path_factory):
    """The project after its author has done everything once."""
    project = tmp_path_factory.mktemp("work") / "paper"
    project.mkdir()
    _run(project, BIN / "scitex-writer", "create-project", project, "-y")
    for folder in ("data", "scripts"):
        (project / folder).mkdir(exist_ok=True)
    (project / "data" / "ages.csv").write_text(AGES)
    (project / "scripts" / "age.py").write_text(SCRIPT)
    _run(project, sys.executable, "scripts/age.py")
    register = (
        "import scitex_clew as clew; clew.add_claim('paper.tex', 'value', "
        f"claim_id='mean_age', claim_value='{MEAN}', "
        "source_file='scripts/age_out/age.json', "
        "source_keys={'.': {'pointer': '/mean_age'}}, project_root='.')"
    )
    _run(project, sys.executable, "-c", register)
    manuscript = project / ".scitex" / "writer" / "01_manuscript"
    (manuscript / "contents" / "abstract.tex").write_text(ABSTRACT)
    _run(project, BIN / "scitex-writer", "compile", "manuscript", "-p", project)
    return SimpleNamespace(root=project, pdf=manuscript / "manuscript.pdf")


def _bundle(paper, name):
    out = paper.root / name
    _run(
        paper.root,
        BIN / "scitex-clew",
        "export-live-paper",
        "--manuscript",
        paper.pdf,
        "--out",
        out,
    )
    return out


def _claim(bundle):
    claims = json.loads((bundle / "claims.json").read_text())["claims"]
    rows = claims.values() if isinstance(claims, dict) else claims
    return next(row for row in rows if row["claim_id"] == "mean_age")


@pytest.fixture(scope="module")
def reader(paper):
    """What the reader gets while the data file is the one the script read."""
    return _bundle(paper, "bundle")


@pytest.fixture(scope="module")
def reader_after_a_change(paper, reader):
    """The same, exported again after somebody edited the data file."""
    data = paper.root / "data" / "ages.csv"
    data.write_text(AGES.replace("64", "65"))
    out = _bundle(paper, "bundle-after-a-change")
    data.write_text(AGES)
    return out


def test_the_pdf_prints_the_number_the_script_computed(paper):
    # Arrange
    pypdf = pytest.importorskip("pypdf")
    # Act
    pages = pypdf.PdfReader(str(paper.pdf)).pages
    text = "".join(page.extract_text() for page in pages)
    # Assert
    assert MEAN in text


def test_the_reader_sees_the_number_as_verified(reader):
    # Arrange
    claim = _claim(reader)
    # Act
    seen = (claim["claim_value"], claim["resolved_status"])
    # Assert
    assert seen == (MEAN, "verified")


@pytest.mark.parametrize("name", ["scripts/age.py", "data/ages.csv"])
def test_the_evidence_names_the_script_and_the_data(reader, name):
    # Arrange
    report = reader / "evidence-report.json"
    # Act
    text = report.read_text()
    # Assert
    assert name in text


def test_live_paper_accepts_the_bundle(paper, reader):
    # Arrange
    program = BIN / "scitex-live-paper"
    # Act
    said = _run(paper.root, program, "validate", reader)
    # Assert
    assert "error" not in said.lower()


def test_the_page_shows_the_number(paper, reader):
    # Arrange
    site = paper.root / "site"
    # Act
    _run(paper.root, BIN / "scitex-live-paper", "render", reader, "--out", site)
    pages = "".join(page.read_text() for page in site.rglob("*.html"))
    # Assert
    assert MEAN in pages


def test_a_changed_data_file_takes_the_verified_away(reader_after_a_change):
    # Arrange
    claim = _claim(reader_after_a_change)
    # Act
    status = claim["resolved_status"]
    # Assert
    assert status != "verified"
