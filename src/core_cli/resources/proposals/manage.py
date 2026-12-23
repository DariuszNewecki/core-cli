# src/core_cli/resources/proposals/manage.py

from __future__ import annotations

import sys
from datetime import datetime

import httpx
import typer
from rich.text import Text

from core_cli.client import CoreApiClient
from core_cli.command import core_command
from core_cli.output import console, styled


def _print_parameter(name: str, value: object) -> None:
    """A text of several lines, such as a patch, is shown line by line."""
    if isinstance(value, str) and "\n" in value:
        console.print("       {}:", name)
        for line in value.removesuffix("\n").split("\n"):
            console.print("       | {}", line)
        if not value.endswith("\n"):
            console.print("       [dim](no newline at the end)[/dim]")
    else:
        console.print("       {}: {}", name, value)


def _print_detailed_info(p: dict) -> None:
    console.print("\n[bold cyan]Proposal: {}[/bold cyan]\n", p["proposal_id"])
    console.print("[bold]Goal:[/bold] {}", p.get("goal", ""))
    console.print("[bold]Status:[/bold] {}", p["status"])
    console.print("[bold]Created:[/bold] {}", p["created_at"])
    console.print("[bold]Created By:[/bold] {}\n", p.get("created_by", ""))
    risk = p.get("risk")
    if risk:
        console.print("[bold]Risk Assessment:[/bold]")
        console.print("  Overall: {}", risk["overall_risk"])
        approval = "Yes" if p.get("approval_required") else "No"
        console.print("  Approval Required: {}", approval)
        for factor in risk.get("risk_factors", []):
            console.print("    - {}", factor)
        console.print("")
    actions = p.get("actions", [])
    console.print("[bold]Actions ({}):[/bold]", len(actions))
    for a in sorted(actions, key=lambda x: x.get("order", 0)):
        ref = a.get("action_id") or a.get("flow_id") or "?"
        console.print("  {}. {}", a.get("order", 0) + 1, ref)
        if a.get("parameters"):
            console.print("     Parameters:")
            for name, value in a["parameters"].items():
                _print_parameter(name, value)
    scope = p.get("scope") or {}
    files = scope.get("files") or []
    modules = scope.get("modules") or []
    if files or modules:
        console.print("\n[bold]Scope:[/bold]")
        if files:
            console.print("  Files: {}", len(files))
        if modules:
            console.print("  Modules: {}", ", ".join(modules))
    started = p.get("execution_started_at")
    completed = p.get("execution_completed_at")
    if started:
        console.print("\n[bold]Execution:[/bold]")
        console.print("  Started: {}", started)
        if completed:
            dur = (
                datetime.fromisoformat(completed) - datetime.fromisoformat(started)
            ).total_seconds()
            console.print("  Completed: {}", completed)
            console.print("  Duration: {}s", dur)
    failure_reason = p.get("failure_reason")
    if failure_reason:
        console.print("\n[red]Failure Reason: {}[/red]", failure_reason)
    # What the user must know before anything else, unless the reason says it.
    notice = p.get("notice")
    if notice and notice not in (failure_reason or ""):
        console.print("\n[yellow]⚠️  {}[/yellow]", notice)


def _mark(ok: object) -> Text:
    return styled("yes", "green") if ok else styled("NO", "red")


def _print_planner_reasons(reasons: list[dict]) -> None:
    """Why CORE's planner chose this plan, for a proposal made from a goal."""
    if not reasons:
        return
    console.print("\n[bold]The planner's reasons:[/bold]")
    for reason in reasons:
        console.print("  {}: {}", reason.get("chosen_action"), reason.get("rationale"))
        for step in (reason.get("context") or {}).get("plan") or []:
            console.print("    - {}: {}", step.get("action"), step.get("purpose"))


def _print_review(p: dict) -> None:
    """The approver's view (CORE ADR-168 Amendment 2026-10-10 R3/R4): who
    wrote it and why, what it retires, what CORE checked, what resembles it,
    which decisions touch it. Shown only when the proposal carries them."""
    constraints = p.get("constitutional_constraints") or {}
    prov = constraints.get("provenance")
    if not isinstance(prov, dict):
        console.print(
            "\n[yellow]This proposal predates who-and-why records "
            "(no provenance).[/yellow]"
        )
        return
    console.print("\n[bold]Why it exists:[/bold]")
    console.print("  Anchor: {}", prov.get("anchor_kind"))
    for ref in prov.get("anchor_refs") or []:
        console.print("    {}", ref)
    console.print("  Problem owner: {}", prov.get("problem_owner"))
    console.print("  Written by: {}", prov.get("producer"))
    _print_planner_reasons(p.get("planner_reasons") or [])

    step_zero = constraints.get("step_zero") or {}
    retires = step_zero.get("retires")
    console.print("\n[bold]What it retires:[/bold]")
    if not retires:
        console.print("  nothing claimed")
    for row in retires or []:
        console.print(
            "  {}  {} - {}",
            _mark(row.get("verified")),
            row.get("entry"),
            row.get("reason"),
        )

    results = p.get("validation_results") or {}
    if results:
        console.print("\n[bold]What CORE checked:[/bold]")
        for check, ok in sorted(results.items()):
            console.print("  {}  {}", _mark(ok), check)

    look = step_zero.get("look_alikes") or {}
    if look:
        console.print("\n[bold]Similar existing code:[/bold]")
        status = look.get("status")
        if status == "unavailable":
            console.print("  [yellow]not searched: {}[/yellow]", look.get("reason"))
        elif status == "nothing_new":
            console.print("  no new public function or class")
        for sym in look.get("symbols") or []:
            console.print("  {}::{}", sym.get("file"), sym.get("symbol"))
            for m in (sym.get("matches") or [])[:3]:
                console.print(
                    "    {}  {}::{}", m.get("score"), m.get("file"), m.get("symbol")
                )

    decisions = step_zero.get("decisions") or {}
    mentions = decisions.get("mentions") or {}
    history = decisions.get("history") or {}
    if mentions or history:
        console.print("\n[bold]Decisions touching these files:[/bold]")
        for path in sorted(set(mentions) | set(history)):
            named = [
                f"{a.get('id')} ({a.get('status')})" for a in mentions.get(path) or []
            ]
            cited = history.get(path)
            cited_text = (
                "history unreadable"
                if cited is None and path in history
                else ", ".join(cited or [])
            )
            console.print("  {}", path)
            if named:
                console.print("    mentioned in: {}", ", ".join(named))
            if cited_text:
                console.print("    cited by past commits: {}", cited_text)


def _typed_confirmation(proposal_id: str) -> bool:
    """CORE ADR-168 R2: approval is typed by the human at a real terminal.

    A speed bump, not identity proof (CORE #942): a session without a
    terminal is refused; a person must type the proposal's short id.
    """
    if not sys.stdin.isatty():
        console.print(
            "[red]Approval needs a person at a real terminal (CORE ADR-168 R2). "
            "Not approved.[/red]"
        )
        return False
    expected = proposal_id[:8]
    typed = typer.prompt(f"Type {expected} to approve this proposal", default="")
    if typed.strip() != expected:
        console.print("[yellow]Did not match. Not approved.[/yellow]")
        return False
    return True


def _print_execution_summary(result: dict) -> None:
    if not result.get("ok") and "actions_executed" not in result:
        console.print("Error: {}", result.get("error", "Unknown error"))
        return
    console.print("Actions executed: {}", result.get("actions_executed", 0))
    console.print("Succeeded: {}", result.get("actions_succeeded", 0))
    console.print("Failed: {}", result.get("actions_failed", 0))
    console.print("Duration: {}s\n", result.get("duration_sec", 0))
    console.print("[bold]Action Results:[/bold]")
    for action_id, res in result.get("action_results", {}).items():
        mark = styled("✓", "green") if res["ok"] else styled("✗", "red")
        console.print("  {} {}: {}s", mark, action_id, res["duration_sec"])
        if not res["ok"]:
            err = res.get("data", {}).get("error", "Unknown error")
            console.print("      [red]{}[/red]", err)


@core_command(dangerous=False)
# ID: 9bacc55b-be1d-4f71-a27e-6e83ba176e33
async def show_proposal(proposal_id: str = typer.Argument(...)) -> None:
    """Show detailed breakdown and risk assessment of a proposal."""
    client = CoreApiClient()
    try:
        proposal = await client.get_proposal(proposal_id)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print("[red]Proposal {} not found.[/red]", proposal_id)
            raise typer.Exit(1) from exc
        raise
    _print_detailed_info(proposal)
    _print_review(proposal)


@core_command(dangerous=False)
# ID: f2e065f7-c253-4c33-ae0d-5374ffdb8e23
async def approve_proposal(
    proposal_id: str = typer.Argument(...),
    by: str = typer.Option("cli_admin", "--by", help="Approver identity."),
    authority: str = typer.Option(
        "principal.governor",
        "--authority",
        help="Authority under which approval is granted (URS NFR.5).",
    ),
) -> None:
    """Authorize a pending proposal for execution.

    Shows the proposal and its review, then asks the person at the terminal
    to type the proposal's short id. Refused without a terminal.
    """
    client = CoreApiClient()
    try:
        proposal = await client.get_proposal(proposal_id)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print("[red]Proposal {} not found.[/red]", proposal_id)
            raise typer.Exit(1) from exc
        raise
    _print_detailed_info(proposal)
    _print_review(proposal)
    if proposal.get("notice"):
        # It can no longer run, so CORE refuses it: do not ask for the id.
        console.print("\n[red]Not approved. {}[/red]", proposal["notice"])
        raise typer.Exit(1)
    if not _typed_confirmation(proposal["proposal_id"]):
        raise typer.Exit(1)
    try:
        response = await client.approve_proposal(
            proposal_id, approved_by=by, approval_authority=authority
        )
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        if status_code == 404:
            console.print("[red]Proposal {} not found.[/red]", proposal_id)
            raise typer.Exit(1) from exc
        if status_code == 400:
            try:
                detail = exc.response.json().get("detail", exc.response.text)
            except ValueError:
                detail = exc.response.text
            console.print("[red]{}[/red]", detail)
            raise typer.Exit(1) from exc
        raise

    console.print(
        "[green]✅ Proposal {} APPROVED by {} under {}.[/green]",
        proposal_id,
        response["approved_by"],
        response["approval_authority"],
    )
    # CORE's word on what happens next, e.g. that work is paused and how to
    # resume it. An older CORE sends none.
    if response.get("notice"):
        console.print("[yellow]⚠️  {}[/yellow]", response["notice"])


@core_command(dangerous=True, confirmation=True)
# ID: f4cdc45a-2f42-4916-b4e3-a305b5357a9d
async def execute_proposal(
    proposal_id: str = typer.Argument(...),
    write: bool = typer.Option(False, "--write", help="Apply changes to the system."),
) -> None:
    """Execute an approved proposal.

    Runs the atomic action sequence defined in the proposal.
    """
    if not write:
        console.print("[yellow]💡 Dry-run: simulating execution steps...[/yellow]\n")
    client = CoreApiClient()
    result = await client.execute_proposal(proposal_id, write=write)
    if result.get("ok"):
        console.print(
            "\n[bold green]✅ Execution Successful: {}[/bold green]", proposal_id
        )
    else:
        console.print("\n[bold red]❌ Execution Failed: {}[/bold red]", proposal_id)
    _print_execution_summary(result)


@core_command(dangerous=False)
# ID: 4ac3cfc1-feae-440c-b02f-4c57a6a1147d
async def reject_proposal(
    proposal_id: str = typer.Argument(...),
    reason: str = typer.Option(..., "--reason", "-r"),
    not_a_problem: bool = typer.Option(
        False,
        "--not-a-problem",
        help="The finding itself is wrong: close it and do not report it again.",
    ),
) -> None:
    """Reject a proposal; CORE does not propose the same fix again.

    By default the fix is wrong and the finding is real: it goes to the
    governor inbox with your reason. With --not-a-problem the finding is
    closed, and the same rule on the same file is not reported again.
    """
    disposition = "finding_wrong" if not_a_problem else "fix_wrong"
    client = CoreApiClient()
    try:
        response = await client.reject_proposal(
            proposal_id, reason=reason, disposition=disposition
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print("[red]Proposal {} not found.[/red]", proposal_id)
            raise typer.Exit(1) from exc
        raise

    console.print("[yellow]🚫 Proposal {} REJECTED.[/yellow]", response["proposal_id"])
    revived_count = response.get("revived_count", 0)
    if revived_count > 0:
        console.print(
            "[cyan]   {} finding(s) moved to the governor inbox with your reason.[/cyan]",
            revived_count,
        )
    if not_a_problem and response.get("disposition") != disposition:
        console.print(
            "[red]   This CORE is too old for --not-a-problem: the proposal is "
            "rejected, but the finding is not closed.[/red]"
        )
        raise typer.Exit(1)
    for finding_id in response.get("suppressed_finding_ids", []):
        console.print(
            "[cyan]   Finding {} closed; it will not be reported again.[/cyan]",
            finding_id,
        )
