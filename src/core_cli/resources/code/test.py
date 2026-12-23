# src/core_cli/resources/code/test.py
from __future__ import annotations

import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from .hub import app


@app.command("test")
@core_command(dangerous=False)
# ID: b89ff2a7-0bf3-47cf-90ba-66a3801630c3
async def test_command() -> None:
    """Run the project test suite via pytest."""
    console.print("[bold cyan]🧪 Running test suite...[/bold cyan]")
    client = CoreApiClient()
    initial = await client.quality_tests()
    run_id = initial.get("run_id")
    if not run_id:
        console.print("[red]quality.tests failed to dispatch: {}[/red]", initial)
        raise typer.Exit(1)
    final = await client._poll_run(run_id)
    if final.get("status") != "completed":
        console.print(
            "[red]quality.tests failed: {}[/red]", final.get("error") or final
        )
        raise typer.Exit(1)
    console.print("[green]✓ tests completed.[/green]")
