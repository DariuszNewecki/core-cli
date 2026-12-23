# src/cli/resources/code/lint.py
import typer

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console, styled

from .hub import app


@app.command("lint")
@core_command(dangerous=False)
# ID: 044f8edf-3262-4e8b-b394-fd76bdd74136
async def lint_command() -> None:
    """Check code quality using Black and Ruff (Read-Only)."""
    console.print("[bold cyan]🔎 Linting codebase...[/bold cyan]")
    client = CoreApiClient()
    result = await client.lint()

    if result.get("error"):
        console.print("[red]Lint failed: {}[/red]", result["error"])
        raise typer.Exit(1)

    for tool_name, tool_result in result.get("tools", {}).items():
        rc = tool_result["returncode"]
        marker = styled("✓", "green") if rc == 0 else styled("✗", "red")
        console.print("{} {} (returncode={})", marker, tool_name, rc)
        if tool_result.get("stdout"):
            console.print("{}", tool_result["stdout"], end="")
        if tool_result.get("stderr"):
            console.print("{}", tool_result["stderr"], end="")

    if not result.get("ok"):
        raise typer.Exit(1)
