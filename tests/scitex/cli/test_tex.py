#!/usr/bin/env python3
"""``scitex tex`` runs LaTeX through scitex-tex and puts files where asked."""

import os
import shutil
import stat

import pytest
from click.testing import CliRunner

from scitex.cli.tex import tex

_PDF = (
    b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 72 72]>>endobj\n"
    b"trailer<</Root 1 0 R>>\n%%EOF\n"
)


@pytest.fixture
def paper(tmp_path):
    """A source file, and a ``pdflatex`` on the PATH that writes a one-page PDF."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "page.pdf").write_bytes(_PDF)
    latex = bin_dir / "pdflatex"
    latex.write_text(
        "#!/bin/bash\n"
        "for a in \"$@\"; do case \"$a\" in -output-directory=*) d=${a#*=};; esac; done\n"
        "src=\"${@: -1}\"; name=$(basename \"$src\" .tex)\n"
        "grep -q BROKEN \"$src\" && exit 1\n"
        f"cp '{bin_dir}/page.pdf' \"$d/$name.pdf\"\n"
    )
    latex.chmod(latex.stat().st_mode | stat.S_IXUSR)
    src = tmp_path / "paper.tex"
    src.write_text("content")
    return src, {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}


def _run(env, *args):
    return CliRunner(env=env).invoke(tex, [str(a) for a in args])


def test_compile_writes_the_pdf_to_the_named_file(paper, tmp_path):
    # Arrange
    src, env = paper
    out = tmp_path / "out" / "final.pdf"
    # Act
    result = _run(env, "compile", src, "--output", out)
    # Assert
    assert out.read_bytes() == _PDF, result.output


def test_another_output_name_keeps_the_pdf_beside_the_source(paper, tmp_path):
    # Arrange
    src, env = paper
    (tmp_path / "paper.pdf").write_text("precious")
    # Act
    _run(env, "compile", src, "--output", tmp_path / "other.pdf")
    # Assert
    assert (tmp_path / "paper.pdf").read_text() == "precious"


def test_failed_compilation_exits_nonzero(paper):
    # Arrange
    src, env = paper
    src.write_text("BROKEN")
    # Act
    result = _run(env, "compile", src)
    # Assert
    assert result.exit_code == 1


@pytest.mark.skipif(shutil.which("pdftocairo") is None, reason="needs poppler-utils")
def test_convert_to_vector_writes_svg(paper, tmp_path):
    # Arrange
    src, env = paper
    # Act
    result = _run(env, "convert-to-vector", src)
    # Assert
    assert "<svg" in (tmp_path / "paper.svg").read_text(), result.output


def test_preview_opens_the_compiled_pdf(paper, tmp_path):
    # Arrange
    src, env = paper
    # Act
    result = _run(env, "preview", src, "--viewer", "true")
    # Assert
    assert result.exit_code == 0, result.output



def test_check_finds_a_source_in_another_folder(paper, tmp_path, monkeypatch):
    # Arrange: the stand-in LaTeX stops when it is given a file it cannot open
    src, env = paper
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "paper.tex").write_text("content")
    latex = tmp_path / "bin" / "pdflatex"
    latex.write_text(
        "#!/bin/bash\n[ -f \"${@: -1}\" ] && echo found > opened.txt\nexit 0\n"
    )
    monkeypatch.chdir(tmp_path)
    # Act
    result = _run(env, "check", "sub/paper.tex")
    # Assert
    assert (tmp_path / "sub" / "opened.txt").exists(), result.output


# EOF
