# src/cli/resources/code/integrity.py
"""
Integrity CLI Commands - Phase 2 Hardening.
Allows the operator to baseline and verify the codebase state.

Thin clients over POST /v1/integrity/{baseline,verify}. All execution
moves server-side; this module only dispatches and renders.
"""

from __future__ import annotations

import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from .hub import app


@app.command("baseline")
@core_command(dangerous=False)
# ID: d76fd565-17ef-4f35-9138-9530efc28324
async def code_baseline_cmd(
    ctx: typer.Context,
    label: str = typer.Option(
        "default", "--label", "-l", help="Label for this baseline."
    ),
) -> None:
    """
    Create a secure checksum baseline of the current 'src/' directory.
    Run this before starting autonomous tasks.
    """
    _ = ctx
    client = CoreApiClient()
    console.print("[bold cyan]Creating integrity baseline: {}...[/bold cyan]", label)
    result = await client.baseline(label=label)
    path = result.get("path")
    files_hashed = result.get("files_hashed", 0)
    console.print(
        "[bold green]Baseline stored at: {} ({} files)[/bold green]", path, files_hashed
    )


@app.command("verify")
@core_command(dangerous=False)
# ID: 56975e9b-9040-4c0e-bdc4-76b7c68c5abd
async def code_verify_cmd(
    ctx: typer.Context,
    label: str = typer.Option(
        "default", "--label", "-l", help="Baseline label to verify against."
    ),
) -> None:
    """
    Verify the current codebase against a previously created baseline.
    Detects any unauthorized MODIFICATIONS, DELETIONS, or NEW files.
    """
    _ = ctx
    client = CoreApiClient()
    console.print(
        "[bold cyan]Verifying code integrity against baseline: {}...[/bold cyan]", label
    )
    result = await client.verify(label=label)
    if result.get("ok"):
        console.print(
            "[bold green]Integrity verified: no unauthorized changes detected.[/bold green]"
        )
    else:
        console.print("[bold red]Integrity violation found.[/bold red]")
        for error in result.get("errors", []):
            console.print("  [yellow]-[/yellow] {}", error)
        raise typer.Exit(code=1)
