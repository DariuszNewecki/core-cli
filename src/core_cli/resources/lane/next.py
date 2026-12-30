# src/cli/resources/lane/next.py
"""`core lane next` — pull the next delegated finding to work."""

from __future__ import annotations

import logging

import httpx
from rich.panel import Panel
from rich.text import Text

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console, render


logger = logging.getLogger(__name__)


@core_command(dangerous=False)
# ID: 3c29ca1d-17fb-4406-8293-b565b36c70d1
async def next_finding() -> None:
    """Show the oldest delegated finding (the FIFO head of the lane) with detail.

    The agent's "pull next work" surface. The rich context bundle (related
    files, guidance, rule text) is the deferred #653 exporter; for now this
    surfaces the finding's own payload so you know what to work next.
    """
    client = CoreApiClient()
    try:
        finding = await client.lane.next_delegated()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print("[green]Lane is empty — no delegated findings.[/green]")
            return
        raise

    payload = finding.get("payload") or {}
    bundle = finding.get("bundle") or {}
    rule_info = bundle.get("rule") or {}
    remediation = bundle.get("remediation") or {}

    rule = rule_info.get("id") or payload.get("rule") or payload.get("rule_id") or "—"
    file = payload.get("file") or payload.get("file_path") or "—"
    message = payload.get("message") or payload.get("description") or ""
    claimed_by = payload.get("lane_claimed_by")
    created = (finding.get("created_at") or "")[:19].replace("T", " ")

    lines = [
        render("[bold]ID[/bold]       {}", finding["id"]),
        render("[bold]Subject[/bold]  {}", finding.get("subject", "")),
        render("[bold]Rule[/bold]     [cyan]{}[/cyan]", rule),
        render("[bold]File[/bold]     {}", file),
        render("[bold]Created[/bold]  {}", created),
    ]
    if claimed_by:
        lines.append(render("[bold]Claimed[/bold]  [yellow]{}[/yellow]", claimed_by))
    if message:
        lines.append(render("\n{}", message))

    # What CORE tried before its tries ran out. An older CORE does not send it.
    outcome = finding.get("could_not_solve")
    if outcome:
        lines.append(
            render(
                "\n[bold red]Could not solve[/bold red] ({} tries)\n"
                "[bold]Tried[/bold]        {}\n"
                "[bold]Last reason[/bold]  {}",
                outcome.get("attempts") or "unknown number of",
                ", ".join(outcome.get("tried") or []) or "not recorded",
                outcome.get("reason") or "not recorded",
            )
        )

    # #653 context bundle — why the rule exists + the remediation hint.
    if rule_info.get("in_registry") is False:
        lines.append(
            render(
                "\n[yellow]⚠ This rule id is not in the active registry[/yellow] — "
                "likely renamed/retired (cf. #657). This finding should be "
                "[bold]resolved[/bold], not worked: no fix can clear a dead rule id."
            )
        )
    if rule_info.get("rationale"):
        lines.append(render("\n[bold]Why this rule[/bold]\n{}", rule_info["rationale"]))
    if remediation.get("description"):
        status = remediation.get("status") or ""
        lines.append(
            render(
                "\n[bold]Remediation guidance[/bold]{}\n{}",
                render(" [dim]({})[/dim]", status) if status else "",
                remediation["description"],
            )
        )

    console.show(Panel(Text("\n").join(lines), title="Assisted Lane — next finding"))
    console.print(
        "[dim]Claim it with `core lane claim <id> --agent <you>`, then "
        "propose a fix with `core lane propose <id> --patch <file>`.[/dim]"
    )
