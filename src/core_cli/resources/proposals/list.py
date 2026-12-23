# src/core_cli/resources/proposals/list.py

from __future__ import annotations

import logging
from datetime import datetime

import httpx
import typer
from rich.table import Table
from rich.text import Text

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console, render, styled


logger = logging.getLogger(__name__)

_DEFAULT_LIMIT = 20

_STATUS_COLORS: dict[str, str] = {
    "draft": "white",
    "pending": "yellow",
    "approved": "green",
    "executing": "blue",
    "completed": "green",
    "failed": "red",
    "rejected": "red",
}
_RISK_COLORS: dict[str, str] = {"safe": "green", "moderate": "yellow", "high": "red"}


def _render_list_table(proposals: list[dict], title: Text, full_ids: bool) -> Table:
    table = Table(title=title)
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Goal", style="white")
    table.add_column("Status", style="bold")
    table.add_column("Actions", justify="center")
    table.add_column("Risk", justify="center")
    table.add_column("Created", style="dim")
    for p in proposals:
        status = p["status"]
        risk_level = p["risk"]["overall_risk"] if p.get("risk") else "unknown"
        created = datetime.fromisoformat(p["created_at"]).strftime("%Y-%m-%d %H:%M")
        goal = p.get("goal") or ""
        table.add_row(
            styled(p["proposal_id"] if full_ids else p["proposal_id"][:8] + "..."),
            styled(goal[:50] + ("..." if len(goal) > 50 else "")),
            styled(status, _STATUS_COLORS.get(status, "white")),
            styled(len(p.get("actions", []))),
            styled(risk_level, _RISK_COLORS.get(risk_level, "white")),
            styled(created),
        )
    return table


@core_command(dangerous=False)
# ID: 0485ff02-01f2-4f9d-b22d-9fde692b8bf7
async def list_proposals(
    status: str = typer.Option(
        None, "--status", "-s", help="Filter by status (pending, approved, etc.)"
    ),
    limit: int = typer.Option(_DEFAULT_LIMIT, "--limit", "-n", help="Max results."),
    full_ids: bool = typer.Option(
        False,
        "--full-ids",
        "-f",
        help="Show complete proposal IDs instead of truncating.",
    ),
) -> None:
    """List recent autonomous proposals and their risk assessments."""
    client = CoreApiClient()
    try:
        response = await client.list_proposals(status=status or None, limit=limit)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 400:
            console.print("[red]Invalid status: {}[/red]", status)
            return
        raise

    proposals = response["proposals"]
    title = render("Proposals ({})", status) if status else render("Recent Proposals")

    if not proposals:
        console.print("[yellow]No proposals found.[/yellow]")
    else:
        console.show(_render_list_table(proposals, title, full_ids))
    # A change that can no longer run, and what to do next. An older CORE
    # sends none.
    for notice in response.get("notices") or []:
        console.print("[yellow]⚠️  {}[/yellow]", notice)
