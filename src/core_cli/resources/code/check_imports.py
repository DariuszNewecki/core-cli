# src/cli/resources/code/check_imports.py
"""
Import integrity check command.

Routes through POST /v1/quality/imports for constitutional compliance.
"""

from __future__ import annotations

import logging

import typer
from rich.rule import Rule
from rich.table import Table

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console, render, styled

from .hub import app


logger = logging.getLogger(__name__)


@app.command("check-imports")
@core_command(dangerous=False)
# ID: 53db749b-a5cf-44e4-8e7f-47e6499aec0b
async def check_imports_cmd(ctx: typer.Context) -> None:
    """
    Verify all import statements resolve to existing modules.

    Checks for:
    - F821: References to undefined names (moved/deleted modules)
    - F401: Stale imports left after refactoring

    Enforces:
    - code.imports.must_resolve
    - code.imports.no_stale_namespace
    """
    console.show(Rule(render("[bold cyan]Import Integrity Check[/bold cyan]")))
    console.print("[dim]Scanning src/ for unresolvable imports (F821, F401)...[/dim]\n")
    client = CoreApiClient()
    result = await client.quality_imports()
    if result.get("status") == "ok":
        console.print("[bold green]✅ All imports resolve cleanly.[/bold green]")
        return
    violations = result.get("violations", [])
    violation_count = len(violations)
    console.print(
        "[bold red]❌ {} unresolvable import(s) found.[/bold red]\n", violation_count
    )
    if violations:
        table = Table(
            title="Import Violations", show_header=True, header_style="bold red"
        )
        table.add_column("File", style="cyan", overflow="fold")
        table.add_column("Line", style="yellow", justify="right", width=6)
        table.add_column("Rule", style="magenta", width=6)
        table.add_column("Message", style="white", overflow="fold")
        for v in violations:
            table.add_row(
                styled(v.get("file", "")),
                styled(v.get("line", "")),
                styled(v.get("rule", "")),
                styled(v.get("message", "")),
            )
        console.show(table)
    console.print(
        "\n[dim]Fix: Update stale import paths or remove unused imports.[/dim]"
    )
    console.print(
        "[dim]Rule: code.imports.must_resolve (.intent/rules/code/imports.json)[/dim]"
    )
    raise typer.Exit(code=1)
