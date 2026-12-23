# src/cli/resources/code/logging.py
import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from .hub import app


@app.command("logging")
@core_command(dangerous=True)
# ID: 5076493c-79a8-4f92-8c15-ddfd695d4275
async def fix_logging_command(
    ctx: typer.Context,
    write: bool = typer.Option(
        False, "--write", help="Convert print() to logger calls."
    ),
) -> None:
    """
    Standardize logging across the codebase.

    Replaces print() statements and malformed f-strings in loggers with
    constitutional standard logging (LOG-001/LOG-003).
    """
    mode = "Applying" if write else "Analyzing"
    console.print("[bold cyan]🪵  {} Logging Standards...[/bold cyan]", mode)
    client = CoreApiClient()
    initial = await client.run_fix("fix.logging", write=write)
    run_id = initial.get("run_id")
    if not run_id:
        console.print("[red]fix.logging failed to dispatch: {}[/red]", initial)
        raise typer.Exit(1)
    final = await client._poll_run(run_id)
    if final.get("status") != "completed":
        console.print("[red]fix.logging failed: {}[/red]", final.get("error") or final)
        raise typer.Exit(1)
    console.print("[green]✓ fix.logging completed.[/green]")
