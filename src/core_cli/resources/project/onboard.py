# src/core_cli/resources/project/onboard.py

"""BYOR onboarding commands — consumer CLI over HTTP (ADR-146 D2)."""

from __future__ import annotations

from pathlib import Path

import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from . import app


@app.command("onboard")
@core_command(dangerous=True)
# ID: e625b650-05c8-421e-9cf7-073917b43dc9
async def onboard_project(
    ctx: typer.Context,
    path: Path = typer.Argument(..., help="Path to existing repository."),
    write: bool = typer.Option(
        False, "--write", help="Write .intent/ directory to the target path."
    ),
    stage: bool = typer.Option(
        False,
        "--stage",
        help=(
            "Write to work/staged/<name>/ for inspection before promoting "
            "(ADR-123). Requires --write; ignored in dry-run mode."
        ),
    ),
) -> None:
    """Onboard an existing repository into CORE governance — Phase A (BYOR).

    Delivers the machinery floor (META schemas, taxonomies, constitution stub,
    enforcement/config) into the target's .intent/. No rules are included; run
    `project scout` afterwards to induce and ratify rules for this repo (ADR-119).
    Dry-run by default; pass --write to apply.

    Pass --write --stage to write to work/staged/<name>/ first, inspect the
    files, then run `project onboard promote <path>` to deliver to the target.
    """
    # `path` is sent as a plain string over HTTP and resolved by the CORE API
    # process, not this CLI — a relative path (e.g. ".") would silently
    # resolve against the *server's* cwd, not the caller's. Resolve to
    # absolute here so it means the same thing on both sides.
    path = path.resolve()

    if stage and not write:
        console.print(
            "[yellow]--stage has no effect without --write "
            "(dry-run already previews the delivery).[/yellow]"
        )

    if stage and write:
        mode_label = "Staging onboard for (→ staged/<name>)"
    elif write:
        mode_label = "Onboarding"
    else:
        mode_label = "Previewing onboarding for"

    console.print(
        "[bold cyan]{} repository (Phase A — machinery floor):[/bold cyan] {}",
        mode_label,
        path,
    )

    client = CoreApiClient()
    try:
        result = await client.project.onboard(str(path), write=write, stage=stage)
    except Exception as exc:
        console.print("[red]Onboard failed: {}[/red]", exc)
        raise typer.Exit(1) from exc

    mode = result.get("mode", "dry-run")
    stage_dir = result.get("stage_dir")

    if stage_dir:
        console.print(
            "\n[bold green]Staged to[/bold green] {}/.intent\n[dim]Inspect, then run:[/dim]  [bold]core project promote {}[/bold]",
            stage_dir,
            path,
        )
    elif mode == "dry-run":
        console.print("[yellow]DRY-RUN complete. Pass --write to apply.[/yellow]")
    else:
        console.print("[green]Onboarding complete ({}).[/green]", mode)


@app.command("promote")
@core_command(dangerous=True)
# ID: d2eafb4d-7ead-4d04-bb89-8d78eda8a582
async def promote_onboard(
    ctx: typer.Context,
    path: Path = typer.Argument(
        ...,
        help="Target repository path (same path used with --stage).",
    ),
) -> None:
    """Promote a staged machinery floor into the target repository (ADR-123).

    Reads from work/staged/<name>/.intent/ (within CORE's repo) and writes to
    <path>/.intent/. Run `project onboard promote --help` for full lifecycle details.
    """
    # Same reasoning as onboard_project: resolve before sending over HTTP.
    path = path.resolve()

    console.print("[bold cyan]Promoting staged onboard to:[/bold cyan] {}", path)
    client = CoreApiClient()
    try:
        await client.project.promote(str(path))
    except Exception as exc:
        console.print("[red]Promote failed: {}[/red]", exc)
        raise typer.Exit(1) from exc
    console.print("[bold green]Promoted to[/bold green] {}", path / ".intent")
