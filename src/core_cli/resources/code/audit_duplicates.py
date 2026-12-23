# src/core_cli/resources/code/audit_duplicates.py
from __future__ import annotations

import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from .hub import app


@app.command("audit-duplicates")
@core_command(dangerous=False)
# ID: 2ad098e5-aa8a-4e12-89e4-be20d2e12e03
async def audit_duplicates_cmd(
    threshold: float = typer.Option(0.96, help="Similarity threshold (0.0-1.0)."),
) -> None:
    """
    Perform a semantic scan to find duplicate logic across the codebase.
    Helps enforce the 'dry_by_design' constitutional principle.
    """
    client = CoreApiClient()
    result = await client.inspect.analysis_duplicates(threshold=threshold)
    if result.get("ok"):
        console.print(
            "[green]✓ Duplicates scan complete (threshold={}).[/green]", threshold
        )
        note = result.get("note", "")
        if note:
            console.print("[dim]{}[/dim]", note)
    else:
        console.print("[red]✗ Duplicates scan failed: {}[/red]", result.get("error"))
        raise typer.Exit(1)
