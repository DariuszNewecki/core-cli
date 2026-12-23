# src/cli/resources/code/actions.py
import logging

from rich.table import Table

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console, styled

from .hub import app


logger = logging.getLogger(__name__)


@app.command("actions")
@core_command(dangerous=False)
# ID: 4f8e13a3-f017-4d0f-a6ef-340f81d05341
async def list_actions_cmd() -> None:
    """
    List all registered Atomic Actions (Body Capabilities).
    Shows IDs, categories, and impact levels for autonomous building blocks.
    """
    client = CoreApiClient()
    payload = await client.list_actions()
    actions = payload.get("actions", [])
    table = Table(title="Registered Atomic Actions", header_style="bold green")
    table.add_column("Action ID", style="cyan")
    table.add_column("Category", style="blue")
    table.add_column("Impact", style="magenta")
    table.add_column("Description")
    for action in sorted(actions, key=lambda a: a.get("action_id", "")):
        table.add_row(
            styled(action.get("action_id", "")),
            styled(action.get("category", "")),
            styled(action.get("impact_level", "")),
            styled(action.get("description", "")),
        )
    console.show(table)
