# src/core_cli/resources/symbols/resolve_duplicates.py

"""Resolve duplicate symbol IDs — consumer CLI over HTTP (ADR-146 D2)."""

from __future__ import annotations

import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from .hub import app


@app.command("resolve-duplicates")
@core_command(dangerous=True, confirmation=True)
# ID: c9ca3aa7-a542-4f3c-bbf3-d8dc97d4400a
async def resolve_symbol_duplicates(
    ctx: typer.Context,
    write: bool = typer.Option(False, "--write", help="Regenerate conflicting UUIDs."),
) -> None:
    """Find and resolve duplicate '# ID:' anchors in the codebase.

    The older entry is preserved; colliding symbols receive fresh identifiers.
    Pass --write to apply changes (default is dry-run).
    """
    mode = "RESOLVING" if write else "ANALYZING"
    console.print("[bold cyan]{} duplicate ID collisions...[/bold cyan]", mode)
    client = CoreApiClient()
    result = await client.run_fix("fix.duplicate_ids", write=write)
    run_id = result.get("run_id")
    if not run_id:
        console.print("[red]fix.duplicate_ids failed to dispatch: {}[/red]", result)
        raise typer.Exit(1)
    final = await client._poll_run(run_id)
    if final.get("status") != "completed":
        console.print(
            "[red]fix.duplicate_ids failed: {}[/red]", final.get("error") or final
        )
        raise typer.Exit(1)
    console.print("[green]✓ fix.duplicate_ids completed.[/green]")
