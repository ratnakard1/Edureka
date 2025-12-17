from __future__ import annotations

import json
import os
from typing import Literal, Optional

from mcp.server.fastmcp import FastMCP

from dba_nl_executor import PlanError, execute_dba_plan, plan_dba_request


mcp = FastMCP("dba_nl_server")


@mcp.tool(
    name="dba_plan",
    annotations={
        "title": "Plan DBA action from natural language",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def dba_plan(request: str, db_type: Literal["postgres"] = "postgres") -> str:
    """
    Convert a natural-language DBA request into a safe, reviewable plan.

    Examples:
    - "show blocking sessions"
    - "list sessions for database mydb"
    - "kill pid 12345"
    - "terminate sessions older than 10 minutes for user app_user up to 3"
    - "copy data from public.orders_staging to public.orders limit 10000"
    """
    try:
        plan = plan_dba_request(request, db_type=db_type)
        return plan.to_json()
    except PlanError as e:
        return json.dumps({"error": str(e), "request": request}, indent=2)


@mcp.tool(
    name="dba_execute",
    annotations={
        "title": "Execute a DBA plan (requires confirmation token)",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },
)
async def dba_execute(
    plan_json: str,
    dsn: Optional[str] = None,
    confirm_token: Optional[str] = None,
    dry_run: bool = True,
    statement_timeout_ms: int = 8000,
    lock_timeout_ms: int = 2000,
    max_rows: int = 500,
) -> str:
    """
    Execute a plan produced by dba_plan().

    Safety rails:
    - Defaults to dry_run=True (destructive steps are skipped).
    - To actually execute destructive steps, pass dry_run=False and confirm_token matching the plan.

    Connection:
    - Pass dsn directly, or set env var DB_DSN / DATABASE_URL.
    """
    resolved_dsn = dsn or os.environ.get("DB_DSN") or os.environ.get("DATABASE_URL") or ""
    return execute_dba_plan(
        plan_json,
        dsn=resolved_dsn,
        confirm_token=confirm_token,
        dry_run=dry_run,
        statement_timeout_ms=statement_timeout_ms,
        lock_timeout_ms=lock_timeout_ms,
        max_rows=max_rows,
    )


@mcp.tool(
    name="dba_help",
    annotations={
        "title": "Help for DBA natural-language executor",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def dba_help() -> str:
    return (
        "DBA NL Executor (Postgres)\n"
        "\n"
        "Workflow:\n"
        "1) Call dba_plan(request) to get a plan + confirm_token.\n"
        "2) Call dba_execute(plan_json, dry_run=True) to preview safely.\n"
        "3) Call dba_execute(plan_json, dry_run=False, confirm_token=...) to execute.\n"
        "\n"
        "Environment:\n"
        "- Set DB_DSN (or DATABASE_URL) to a Postgres DSN.\n"
        "- Optional: set DBA_EXECUTOR_SECRET to stabilize confirm tokens across processes.\n"
        "\n"
        "Supported intents:\n"
        "- list sessions\n"
        "- show blocking/locking\n"
        "- terminate sessions (requires filters; max_targets enforced)\n"
        "- cancel queries (requires filters; max_targets enforced)\n"
        "- copy data from <src_table> to <dest_table> (requires confirm)\n"
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")

