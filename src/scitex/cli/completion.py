#!/usr/bin/env python3
"""Shell completion for the umbrella ``scitex`` CLI — canonical noun group.

Doctrine §1b (02_cli/04_exceptions.md, amended 2026-07-07): a bare
``completion`` leaf command is banned; ``completion`` is a noun group
whose subcommands are the verbs:

    scitex completion install [--shell {bash,zsh,fish}] [--dry-run]
    scitex completion status

Install delegates to scitex-dev's shared helper
(``scitex_dev._cli._completion.install_completion``): it writes a drop-in
where the shell's completion framework already looks (bash:
``~/.local/share/bash-completion/completions/scitex``) and never edits a
shell rc file (scitex-ai/scitex-dev#1127). ``completion install --dry-run``
prints the target path without touching the filesystem. The old
``completion bash|zsh|fish`` script-dump leaves remain as hidden warn-phase
deprecated aliases (removed in v3.0).

Moved out of ``main.py`` (CLI-standardization slice 5) so the group is
lazily mounted like every other subcommand and the orchestrator stays
under the 512-line cap.
"""

import os
import sys

import click

_SHELLS = ("bash", "zsh", "fish")
_PROG = "scitex"


def _detect_shell() -> str | None:
    """Auto-detect current shell."""
    shell_env = os.environ.get("SHELL", "")
    for shell in _SHELLS:
        if shell in shell_env:
            return shell
    return None


def _root_cli() -> click.Command:
    from .main import cli

    return cli


def _completion_script(shell: str) -> str:
    """The static completion script, generated in-process (no PATH lookup)."""
    from scitex_dev.cli import generate_completion_script

    return generate_completion_script(shell, _PROG, _root_cli())


def _resolve_shell(shell: str | None) -> str:
    """Resolve ``--shell`` or auto-detect; exit 1 with guidance on failure."""
    if not shell:
        shell = _detect_shell()
        if not shell:
            click.secho(
                "Could not auto-detect shell. Please specify with --shell option.",
                fg="red",
                err=True,
            )
            sys.exit(1)
    return shell.lower()


@click.group("completion")
def completion():
    """
    Shell tab-completion management.

    \b
    Commands:
      scitex completion install            # Write the completion drop-in
      scitex completion install --dry-run  # Print the target path only
      scitex completion status             # Check installation status
    """


@completion.command("install")
@click.option(
    "--shell",
    type=click.Choice(_SHELLS, case_sensitive=False),
    help="Shell type (auto-detected if not provided).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Print the target drop-in path without writing.",
)
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    help="Skip confirmation (install never prompts; accepted for scripts).",
)
def completion_install(shell, dry_run, yes):
    """
    Install shell completion for the scitex CLI (never edits rc files).

    \b
    Examples:
      scitex completion install                       # Auto-detect shell
      scitex completion install --shell bash
      scitex completion install --dry-run             # Inspect, write nothing
    """
    from scitex_dev.cli import install_completion, legacy_rc_lines

    del yes  # install never prompts
    shell = _resolve_shell(shell)
    for outcome in install_completion(_root_cli(), shell, (_PROG,), dry_run=dry_run):
        click.echo(f"{outcome.status}: {outcome.path}")
    for rc, line in legacy_rc_lines(shell, _PROG):
        click.echo(
            f"note: {rc} still carries a line an older installer appended; "
            f"it is no longer needed and can be deleted:\n  {line}",
            err=True,
        )


@completion.command("status")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def completion_status(as_json):
    """
    Check shell completion installation status.

    \b
    Shows:
      - Current shell
      - Drop-in file path
      - Installation status

    \b
    Examples:
      scitex completion status
      scitex completion status --json
    """
    import shutil

    from scitex_dev.cli import completion_dropin_path

    shell = _detect_shell() or "bash"
    dropin = completion_dropin_path(shell, _PROG)
    installed = dropin.is_file()

    if as_json:
        import json

        click.echo(
            json.dumps(
                {
                    "shell": shell,
                    "path": str(dropin),
                    "installed": installed,
                    "scitex_path": shutil.which("scitex"),
                }
            )
        )
        return

    click.secho("Shell Completion Status", fg="cyan", bold=True)
    click.echo(f"  Shell: {shell}")
    click.echo(f"  File:  {dropin}")

    status = (
        click.style("installed", fg="green")
        if installed
        else click.style("not installed", fg="yellow")
    )
    click.echo(f"  Status: {status}")

    cli_path = shutil.which("scitex")
    path_status = (
        click.style("OK", fg="green") if cli_path else click.style("missing", fg="red")
    )
    click.echo(f"  scitex in PATH: {path_status}")

    if not installed:
        click.echo("\nTo install completion:")
        click.secho("  scitex completion install", fg="cyan")


def _register_deprecated_script_leaf(shell_name: str) -> None:
    """Hidden warn-phase alias: ``completion <shell>`` -> print the script.

    The old script-dump leaves keep printing the script (warn-phase
    forwards, doctrine §5 11_deprecation.md) but are hidden from help
    and warn on stderr. Removed in v3.0.
    """

    @completion.command(shell_name, hidden=True)
    def _leaf():
        click.echo(
            f"'completion {shell_name}' is deprecated — use "
            f"'print-shell-completion --shell {shell_name}' "
            f"(removed in v3.0)",
            err=True,
        )
        click.echo(_completion_script(shell_name), nl=False)

    _leaf.short_help = (
        f"(deprecated) Use 'print-shell-completion --shell {shell_name}'."
    )
    _leaf.help = (
        f"(deprecated) Prints the {shell_name} completion script. "
        f"Use 'print-shell-completion --shell {shell_name}'. "
        f"Removed in v3.0."
    )
    _leaf._deprecated_alias = {
        # The audit resolves a command name, not one with a fixed option.
        "target": "print-shell-completion",
        "remove_in": "3.0",
        "phase": "warn",
    }


for _shell in _SHELLS:
    _register_deprecated_script_leaf(_shell)


# EOF
