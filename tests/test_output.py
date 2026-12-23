"""Values from CORE are shown exactly as sent: never read as Rich markup."""

from __future__ import annotations

import ast
from pathlib import Path
from unittest.mock import patch

import pytest
import typer
from rich.console import Console

from core_cli.output import Output, literal, render, styled
from core_cli.resources.lane.next import next_finding
from core_cli.resources.proposals.list import list_proposals
from core_cli.resources.proposals.manage import show_proposal
from tests.test_proposals import (
    _LIST_CLIENT,
    _MANAGE_CLIENT,
    _approve,
    _make_client,
    _sample_proposal,
    _terminal,
)


SRC = Path(__file__).resolve().parents[1] / "src/core_cli"
_TRICKY = "text[room].isspace() [bold] [/red] [/] :warning: {} \\[x] C:\\\\"
_PATCH = (
    "--- a/src/m.py\n"
    "+++ b/src/m.py\n"
    "@@ -1,2 +1,2 @@\n"
    "-    if text[room].isspace():\n"
    f"+    {_TRICKY}\n"
    '+    say("[bold]a[/bold] [/red]" + r"\\[room]")\n'
    "+\tx = 1  # " + "a long line " * 20 + "end\n"
)


def _proposal() -> dict:
    proposal = _sample_proposal()
    proposal["goal"] = f"goal {_TRICKY}"
    proposal["risk"]["risk_factors"] = [f"factor {_TRICKY}"]
    proposal["failure_reason"] = f"failure {_TRICKY}"
    proposal["actions"][0]["parameters"] = {"patch": _PATCH, "note": _TRICKY}
    proposal["validation_results"] = {f"check {_TRICKY}": True}
    proposal["constitutional_constraints"] = {
        "provenance": {"anchor_refs": [f"anchor {_TRICKY}"]},
        "step_zero": {
            "retires": [{"entry": "e", "reason": f"retired {_TRICKY}"}],
            "look_alikes": {"symbols": [{"file": "f", "symbol": f"sym {_TRICKY}"}]},
        },
    }
    return proposal


def _assert_unchanged(out: str) -> None:
    lines = out.splitlines()
    for line in _PATCH.splitlines():
        assert f"       | {line}" in lines, line
    assert f"       note: {_TRICKY}" in lines
    names = ("goal", "factor", "failure", "check", "anchor", "retired", "sym")
    for name in names:
        assert f"{name} {_TRICKY}" in out, name


async def test_show_prints_a_patch_unchanged(capsys) -> None:
    client = _make_client()
    client.get_proposal.return_value = _proposal()
    with patch(_MANAGE_CLIENT, return_value=client):
        await show_proposal.__wrapped__(proposal_id="abc123")
    _assert_unchanged(capsys.readouterr().out)


async def test_approve_prints_a_patch_unchanged(capsys) -> None:
    client = _make_client()
    client.get_proposal.return_value = _proposal()
    with _terminal("wrong"), pytest.raises(typer.Exit):
        await _approve(client)
    _assert_unchanged(capsys.readouterr().out)
    client.approve_proposal.assert_not_called()


async def test_tables_and_panels_print_values_unchanged(capsys) -> None:
    proposal = _sample_proposal()
    proposal["goal"] = "a[room] [/red]"
    client = _make_client()
    client.list_proposals.return_value = {"proposals": [proposal]}
    with patch(_LIST_CLIENT, return_value=client):
        await list_proposals.__wrapped__(status=None, limit=5, full_ids=False)
    assert "a[room] [/red]" in " ".join(capsys.readouterr().out.split())

    client = _make_client()
    client.lane.next_delegated.return_value = {
        "id": "1",
        "payload": {"message": "b[room] [/red]", "rule": "r[bold]"},
    }
    with patch("core_cli.resources.lane.next.CoreApiClient", return_value=client):
        await next_finding.__wrapped__()
    out = capsys.readouterr().out
    assert "b[room] [/red]" in out and "r[bold]" in out


def test_what_a_terminal_would_hide_is_made_visible() -> None:
    assert literal("a\x1b[2Kb\rc\u202ed\te\n") == "a\\x1b[2Kb\\rc\\u202ed\te\n"


def test_the_style_of_the_template_reaches_the_value() -> None:
    text = render("[red]no: {}[/red] {}", "[x]", styled("{}", "green"))
    assert text.plain == "no: [x] {}"
    styled_as = {(text.plain[s.start : s.end], str(s.style)) for s in text.spans}
    assert {("[x]", "red"), ("{}", "green")} <= styled_as
    with pytest.raises(ValueError, match="1 value"):
        render("{} {}", "one")


def test_a_real_terminal_gets_the_same_text(monkeypatch) -> None:
    out = Output()
    out._console = Console(force_terminal=True, width=20, color_system=None)
    with out._console.capture() as capture:
        out.print("[bold]{}[/bold]", _PATCH, end="")
    assert capture.get() == _PATCH


def test_no_command_can_print_a_value_as_markup() -> None:
    """Rich is used through ``output``, whose templates are plain constants."""
    for path in SRC.rglob("*.py"):
        tree = ast.parse(path.read_text("utf-8"))
        for node in ast.walk(tree):
            where = f"{path.name}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.ImportFrom) and path.name != "output.py":
                assert node.module not in ("rich", "rich.console", "rich.markup"), where
            if not isinstance(node, ast.Call):
                continue
            name = ast.unparse(node.func)
            ours = path.name != "output.py" and name in ("console.print", "render")
            if ours and node.args:
                assert isinstance(node.args[0], ast.Constant), where
            if name in ("Table", "Rule", "Panel"):
                for arg in [*node.args, *(k.value for k in node.keywords)]:
                    assert not isinstance(arg, ast.JoinedStr), where
            if name.endswith(".add_row"):
                for arg in node.args:
                    inner = arg.value if isinstance(arg, ast.Starred) else arg
                    assert "styled(" in ast.unparse(inner), where
