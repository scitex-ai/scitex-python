#!/usr/bin/env python3
"""
SciTeX CLI - TeX Commands (LaTeX Operations)

Provides LaTeX compilation and preview utilities.
"""

import sys
from pathlib import Path

import click


@click.group(
    context_settings={"help_option_names": ["-h", "--help"]},
    invoke_without_command=True,
)
@click.option("--help-recursive", is_flag=True, help="Show help for all subcommands")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as structured JSON (Result envelope).",
)
@click.pass_context
def tex(ctx, help_recursive, as_json):
    """
    LaTeX compilation and utilities

    \b
    Commands:
      compile    Compile LaTeX document to PDF
      preview    Preview LaTeX document
      convert-to-vector  Convert to vector format (SVG/PDF/EPS)

    \b
    Examples:
      scitex tex compile paper.tex
      scitex tex preview paper.tex
      scitex tex convert-to-vector figure.tex --format svg
    """
    if help_recursive:
        _print_help_recursive(ctx)
        ctx.exit(0)
    elif ctx.invoked_subcommand is None:
        if as_json:
            from . import group_to_json

            group_to_json(ctx, tex)
        else:
            click.echo(ctx.get_help())


def _print_help_recursive(ctx):
    """Print help for all commands recursively."""
    fake_parent = click.Context(click.Group(), info_name="scitex")
    parent_ctx = click.Context(tex, info_name="tex", parent=fake_parent)
    click.secho("━━━ scitex tex ━━━", fg="cyan", bold=True)
    click.echo(tex.get_help(parent_ctx))
    for name in sorted(tex.list_commands(ctx) or []):
        cmd = tex.get_command(ctx, name)
        if cmd is None:
            continue
        click.echo()
        click.secho(f"━━━ scitex tex {name} ━━━", fg="cyan", bold=True)
        with click.Context(cmd, info_name=name, parent=parent_ctx) as sub_ctx:
            click.echo(cmd.get_help(sub_ctx))


@tex.command()
@click.argument("tex_file", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output PDF path")
@click.option(
    "--engine",
    "-e",
    type=click.Choice(["pdflatex", "xelatex", "lualatex"]),
    default="pdflatex",
    help="LaTeX engine (default: pdflatex)",
)
@click.option(
    "--clean", "-c", is_flag=True, help="Clean auxiliary files after compilation"
)
@click.option(
    "--timeout",
    type=int,
    default=300,
    help="Compilation timeout in seconds (default: 300)",
)
@click.option("--verbose", "-v", is_flag=True, help="Show detailed compilation output")
@click.option(
    "--dry-run", is_flag=True, help="Print the compile plan without running LaTeX."
)
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    help="Skip confirmation (compile never prompts; accepted for scripts).",
)
def compile(tex_file, output, engine, clean, timeout, verbose, dry_run, yes):
    """
    Compile LaTeX document to PDF

    \b
    Examples:
      scitex tex compile paper.tex
      scitex tex compile paper.tex --output ./output/paper.pdf
      scitex tex compile paper.tex --engine xelatex
      scitex tex compile paper.tex --clean --verbose
      scitex tex compile paper.tex --dry-run
    """
    del yes  # compile writes only its PDF and aux files; nothing to confirm
    if dry_run:
        path = Path(tex_file)
        pdf = Path(output) if output else path.with_suffix(".pdf")
        click.echo(f"[dry-run] Would compile {path} with {engine} -> {pdf}")
        if clean:
            click.echo("[dry-run] Would then remove auxiliary files")
        return
    path = Path(tex_file)
    pdf = Path(output) if output else path.with_suffix(".pdf")
    try:
        click.echo(f"Compiling: {path.name}")
        result = _compile_pdf(path, pdf, engine=engine, clean=clean, timeout=timeout)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)

    if not result.success:
        _report_failure(result, verbose)
    click.secho("Compilation successful!", fg="green")
    click.echo(f"PDF: {pdf}")
    if clean:
        click.echo("Auxiliary files cleaned")


def _compile_pdf(path: Path, pdf: Path, *, engine="pdflatex", clean=True, timeout=300):
    """Compile ``path`` and put the PDF at ``pdf``. Returns scitex-tex's result."""
    import shutil
    import tempfile

    from scitex.tex import compile_tex

    options = dict(compiler=engine, clean=clean, timeout=timeout)
    if pdf.name == f"{path.stem}.pdf":
        return compile_tex(tex_path=path, output_dir=pdf.parent, **options)
    # LaTeX names its PDF after the source. Under another name it is built in a
    # temp folder, so a PDF that already has the source's name is not replaced.
    with tempfile.TemporaryDirectory(prefix="scitex-tex-") as tmp:
        result = compile_tex(tex_path=path, output_dir=tmp, **options)
        if result.success:
            pdf.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(result.pdf_path, pdf)
    return result


def _report_failure(result, verbose=True):
    """Print why LaTeX failed and exit with its code (never 0)."""
    click.secho(
        f"Compilation failed (exit code {result.exit_code})", fg="red", err=True
    )
    if verbose:
        for error in result.errors[:10]:
            click.echo(f"  {error}", err=True)
    sys.exit(result.exit_code or 1)


@tex.command()
@click.argument("tex_file", type=click.Path(exists=True))
@click.option("--viewer", "-v", help="PDF viewer to use (default: system default)")
def preview(tex_file, viewer):
    """
    Preview LaTeX document (compile and open)

    \b
    Examples:
      scitex tex preview paper.tex
      scitex tex preview paper.tex --viewer evince
    """
    import shutil
    import subprocess
    import tempfile

    path = Path(tex_file)
    command = viewer or next(
        (v for v in ("xdg-open", "open") if shutil.which(v)), None
    )
    if command is None or shutil.which(command) is None:
        click.secho(
            f"No PDF viewer found{f': {viewer}' if viewer else ''}; "
            "name one with --viewer.",
            fg="red",
            err=True,
        )
        sys.exit(1)
    try:
        click.echo(f"Previewing: {path.name}")
        # The viewer outlives this command, so the PDF stays in the temp folder.
        pdf = Path(tempfile.mkdtemp(prefix="scitex-tex-")) / f"{path.stem}.pdf"
        result = _compile_pdf(path, pdf)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)
    if not result.success:
        _report_failure(result)
    subprocess.Popen(
        [command, str(pdf)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    click.echo(f"PDF: {pdf}")


@tex.command("convert-to-vector")
@click.argument("tex_file", type=click.Path(exists=True))
@click.option(
    "--format",
    "-f",
    "fmt",
    type=click.Choice(["svg", "pdf", "eps"]),
    default="svg",
    help="Output format (default: svg)",
)
@click.option("--output", "-o", type=click.Path(), help="Output file path")
@click.option(
    "--dry-run", is_flag=True, help="Print the output path without converting."
)
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    help="Skip confirmation (conversion never prompts; accepted for scripts).",
)
def to_vec(tex_file, fmt, output, dry_run, yes):
    """
    Convert LaTeX to vector format

    \b
    Useful for embedding equations and figures in other documents.

    \b
    Examples:
      scitex tex convert-to-vector equation.tex
      scitex tex convert-to-vector equation.tex --format pdf
      scitex tex convert-to-vector figure.tex --output ./vectors/fig.svg
      scitex tex convert-to-vector equation.tex --dry-run
    """
    del yes  # conversion writes only the output file; nothing to confirm
    path = Path(tex_file)
    output_path = Path(output) if output else path.with_suffix(f".{fmt}")
    if dry_run:
        click.echo(f"[dry-run] Would convert {path} -> {output_path}")
        return
    import shutil
    import subprocess
    import tempfile

    if fmt != "pdf" and shutil.which("pdftocairo") is None:
        click.secho(
            f"{fmt.upper()} output needs pdftocairo (package poppler-utils).",
            fg="red",
            err=True,
        )
        sys.exit(1)
    try:
        click.echo(f"Converting: {path.name} -> {fmt.upper()}")
        with tempfile.TemporaryDirectory(prefix="scitex-tex-") as tmp:
            pdf = Path(tmp) / f"{path.stem}.pdf"
            result = _compile_pdf(path, pdf)
            if not result.success:
                _report_failure(result)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if fmt == "pdf":
                shutil.copyfile(pdf, output_path)
            else:
                subprocess.run(
                    ["pdftocairo", f"-{fmt}", str(pdf), str(output_path)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
    except subprocess.CalledProcessError as e:
        click.secho(f"Conversion failed: {e.stderr.strip()}", fg="red", err=True)
        sys.exit(1)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)
    click.secho("Conversion successful!", fg="green")
    click.echo(f"Output: {output_path}")


@tex.command()
@click.argument("tex_file", type=click.Path(exists=True))
def check(tex_file):
    """
    Check LaTeX document for common issues

    \b
    Checks:
      - Missing packages
      - Undefined references
      - Overfull/underfull boxes
      - Citation warnings

    \b
    Example:
      scitex tex check paper.tex
    """
    try:
        import subprocess
        from pathlib import Path

        path = Path(tex_file)
        click.echo(f"Checking: {path.name}")

        # Run LaTeX in draft mode to check
        result = subprocess.run(
            ["pdflatex", "-draftmode", "-interaction=nonstopmode", str(path)],
            capture_output=True,
            text=True,
            cwd=path.parent,
            timeout=60,
        )

        # Parse log for issues
        log_file = path.with_suffix(".log")
        issues = {
            "warnings": [],
            "errors": [],
            "overfull": [],
            "undefined": [],
        }

        if log_file.exists():
            with open(log_file) as f:
                for line in f:
                    if "Warning:" in line:
                        issues["warnings"].append(line.strip())
                    elif "Error:" in line or "!" in line[:2]:
                        issues["errors"].append(line.strip())
                    elif "Overfull" in line or "Underfull" in line:
                        issues["overfull"].append(line.strip())
                    elif "undefined" in line.lower():
                        issues["undefined"].append(line.strip())

        # Report
        total_issues = sum(len(v) for v in issues.values())

        if total_issues == 0:
            click.secho("No issues found!", fg="green")
        else:
            click.secho(f"Found {total_issues} issue(s):", fg="yellow")

            if issues["errors"]:
                click.secho(f"\nErrors ({len(issues['errors'])}):", fg="red")
                for err in issues["errors"][:5]:
                    click.echo(f"  {err}")

            if issues["undefined"]:
                click.secho(
                    f"\nUndefined References ({len(issues['undefined'])}):", fg="yellow"
                )
                for ref in issues["undefined"][:5]:
                    click.echo(f"  {ref}")

            if issues["overfull"]:
                click.secho(
                    f"\nOverfull/Underfull Boxes ({len(issues['overfull'])}):",
                    fg="yellow",
                )
                for box in issues["overfull"][:5]:
                    click.echo(f"  {box}")

            if issues["warnings"]:
                click.secho(f"\nWarnings ({len(issues['warnings'])}):", fg="yellow")
                for warn in issues["warnings"][:5]:
                    click.echo(f"  {warn}")

    except subprocess.TimeoutExpired:
        click.secho("Check timed out", fg="yellow")
    except FileNotFoundError:
        click.secho("Error: pdflatex not found. Install TeX Live.", fg="red", err=True)
        sys.exit(1)
    except Exception as e:
        click.secho(f"Error: {e}", fg="red", err=True)
        sys.exit(1)


# Renamed to the noun/verb convention; old names stay as hidden aliases.
from ._deprecation import alias_renamed  # noqa: E402

alias_renamed(tex, {"to-vec": "convert-to-vector"})


if __name__ == "__main__":
    tex()
