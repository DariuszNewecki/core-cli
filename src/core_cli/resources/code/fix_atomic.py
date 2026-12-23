# src/cli/resources/code/fix_atomic.py
import logging

import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console

from .hub import app


logger = logging.getLogger(__name__)


@app.command("fix-atomic")
@core_command(dangerous=True)
# ID: 1a0797b9-e800-4783-9305-158b5f9247af
async def fix_atomic_cmd(
    ctx: typer.Context,
    write: bool = typer.Option(
        False, "--write", help="Apply fixes to atomic action patterns."
    ),
) -> None:
    """
    Heal violations in the Atomic Action pattern.
    Ensures @atomic_action decorators and ActionResult returns are present.
    """
    client = CoreApiClient()
    initial = await client.run_fix("fix.atomic_actions", write=write)
    run_id = initial.get("run_id")
    if not run_id:
        console.print("[red]fix.atomic_actions failed to dispatch: {}[/red]", initial)
        raise typer.Exit(1)
    final = await client._poll_run(run_id)
    if final.get("status") == "completed":
        console.print("[green]✓ fix.atomic_actions completed.[/green]")
        return
    console.print(
        "[red]fix.atomic_actions failed: {}[/red]", final.get("error") or final
    )
    raise typer.Exit(1)
