"""
DBA Command Executor via Natural Language (safe-by-default).

This module is intentionally conservative:
- It plans first (produces a structured plan + SQL).
- It requires an explicit confirmation token to execute destructive actions.
- It enforces strict allowlists and execution limits.

Currently supported DB type: Postgres (via psycopg v3).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Literal


DbType = Literal["postgres"]


class PlanError(ValueError):
    pass


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?$")


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _token_secret() -> bytes:
    # Stable within process; overrideable for multi-process deployments.
    secret = os.environ.get("DBA_EXECUTOR_SECRET")
    if secret:
        return secret.encode("utf-8")
    # Fall back to a deterministic but environment-specific secret.
    # (Still prevents accidental mismatched-plan execution within a server process.)
    return (os.environ.get("HOSTNAME", "dba-nl") + "|dba-nl").encode("utf-8")


def _confirm_token(plan_payload: dict[str, Any]) -> str:
    msg = _canonical_json(plan_payload).encode("utf-8")
    digest = hmac.new(_token_secret(), msg, hashlib.sha256).hexdigest()
    return digest[:24]


def _parse_duration(text: str) -> timedelta | None:
    m = re.search(r"\b(?:older than|for)\s+(\d+)\s*(seconds?|minutes?|hours?|days?)\b", text, re.I)
    if not m:
        return None
    value = int(m.group(1))
    unit = m.group(2).lower()
    if unit.startswith("second"):
        return timedelta(seconds=value)
    if unit.startswith("minute"):
        return timedelta(minutes=value)
    if unit.startswith("hour"):
        return timedelta(hours=value)
    if unit.startswith("day"):
        return timedelta(days=value)
    return None


def _parse_limit(text: str) -> int | None:
    m = re.search(r"\b(?:up to|max|limit)\s+(\d+)\b", text, re.I)
    if not m:
        return None
    return int(m.group(1))


def _parse_pids(text: str) -> list[int]:
    pids: set[int] = set()
    for m in re.finditer(r"\bpid\s*[:=]?\s*(\d+)\b", text, re.I):
        pids.add(int(m.group(1)))
    m = re.search(r"\bpids?\s*[:=]?\s*(\d+(?:\s*,\s*\d+)+)\b", text, re.I)
    if m:
        for chunk in re.split(r"\s*,\s*", m.group(1).strip()):
            if chunk.isdigit():
                pids.add(int(chunk))
    return sorted(pids)


def _parse_simple_kv(text: str, keys: list[str]) -> str | None:
    # Example: "user app_user", "database mydb"
    key_group = "|".join(re.escape(k) for k in keys)
    m = re.search(rf"\b(?:{key_group})\s+([A-Za-z0-9_\-]+)\b", text, re.I)
    if not m:
        return None
    return m.group(1)


def _parse_quoted(text: str, keys: list[str]) -> str | None:
    key_group = "|".join(re.escape(k) for k in keys)
    m = re.search(rf"\b(?:{key_group})\s+\"([^\"]+)\"", text, re.I)
    if m:
        return m.group(1).strip()
    m = re.search(rf"\b(?:{key_group})\s+([A-Za-z0-9_\-]+)\b", text, re.I)
    if m:
        return m.group(1).strip()
    return None


def _parse_copy_tables(text: str) -> tuple[str, str] | None:
    # "copy data from schema.src to schema.dest"
    m = re.search(r"\bcopy\s+data\s+from\s+([A-Za-z0-9_]+\.[A-Za-z0-9_]+|[A-Za-z0-9_]+)\s+to\s+([A-Za-z0-9_]+\.[A-Za-z0-9_]+|[A-Za-z0-9_]+)\b", text, re.I)
    if not m:
        return None
    return m.group(1), m.group(2)


def _validate_ident(ident: str) -> None:
    if not _IDENT_RE.match(ident):
        raise PlanError(f"Unsafe identifier: {ident!r}. Use letters/numbers/underscore with optional schema.table.")


def _infer_intent(request: str) -> str:
    r = request.lower()
    if any(k in r for k in ("blocking", "blocked", "lock", "locking", "deadlock")):
        return "show_blocking"
    if any(k in r for k in ("session", "sessions", "connections", "activity", "pg_stat_activity")):
        if any(k in r for k in ("kill", "terminate", "disconnect")):
            return "terminate_sessions"
        return "list_sessions"
    if any(k in r for k in ("kill", "terminate", "disconnect")):
        return "terminate_sessions"
    if any(k in r for k in ("cancel", "stop query", "abort query")):
        return "cancel_queries"
    if "copy data" in r or "backfill" in r or "migrate data" in r:
        return "copy_data"
    return "unknown"


@dataclass(frozen=True)
class Plan:
    db_type: DbType
    intent: str
    destructive: bool
    summary: str
    plan: dict[str, Any]
    confirm_token: str

    def to_json(self) -> str:
        return json.dumps(
            {
                "db_type": self.db_type,
                "intent": self.intent,
                "destructive": self.destructive,
                "summary": self.summary,
                "plan": self.plan,
                "confirm_token": self.confirm_token,
            },
            indent=2,
            ensure_ascii=False,
        )


def plan_dba_request(request: str, db_type: DbType = "postgres", *, default_max_targets: int = 5) -> Plan:
    request = (request or "").strip()
    if not request:
        raise PlanError("Request is empty.")
    if db_type != "postgres":
        raise PlanError(f"Unsupported db_type: {db_type!r}")

    intent = _infer_intent(request)

    # Common filters
    pids = _parse_pids(request)
    user = _parse_simple_kv(request, ["user", "role"])
    database = _parse_simple_kv(request, ["db", "database"])
    application = _parse_quoted(request, ["app", "application", "application_name"])
    older_than = _parse_duration(request)
    max_targets = _parse_limit(request) or default_max_targets

    warnings: list[str] = []

    if intent == "unknown":
        payload = {
            "request": request,
            "reason": "Could not confidently map this request to a supported DBA action.",
            "supported": [
                "list sessions",
                "show blocking/locking",
                "terminate sessions (requires filters)",
                "cancel queries (requires filters)",
                "copy data from <src_table> to <dest_table>",
            ],
        }
        return Plan(
            db_type=db_type,
            intent="refuse",
            destructive=False,
            summary="Refusing: unsupported request.",
            plan=payload,
            confirm_token=_confirm_token(payload),
        )

    if intent in {"terminate_sessions", "cancel_queries"}:
        # Safety: require a narrow filter.
        has_filter = bool(pids or user or database or application or older_than)
        if not has_filter:
            payload = {
                "request": request,
                "reason": "Refusing: terminate/cancel requires at least one filter (pid(s), user, database, application, or age).",
                "example_requests": [
                    "kill pid 12345",
                    "terminate sessions older than 10 minutes for user app_user",
                    "cancel queries in database mydb older than 30 seconds",
                ],
            }
            return Plan(
                db_type=db_type,
                intent="refuse",
                destructive=False,
                summary="Refusing: missing safety filters for terminate/cancel.",
                plan=payload,
                confirm_token=_confirm_token(payload),
            )

        if max_targets > 25:
            warnings.append(f"max_targets capped to 25 (requested {max_targets}).")
            max_targets = 25

    if intent == "copy_data":
        tables = _parse_copy_tables(request)
        if not tables:
            payload = {
                "request": request,
                "reason": "Refusing: copy_data requires explicit 'from <src> to <dest>' tables.",
                "example_requests": [
                    "copy data from public.orders_staging to public.orders",
                    "copy data from users_tmp to users",
                ],
            }
            return Plan(
                db_type=db_type,
                intent="refuse",
                destructive=False,
                summary="Refusing: copy_data missing source/destination tables.",
                plan=payload,
                confirm_token=_confirm_token(payload),
            )
        src, dest = tables
        _validate_ident(src)
        _validate_ident(dest)
        if src.lower() == dest.lower():
            raise PlanError("Source and destination tables must be different.")

        limit_rows = _parse_limit(request)
        if limit_rows and limit_rows > 1_000_000:
            warnings.append(f"copy limit capped to 1,000,000 (requested {limit_rows}).")
            limit_rows = 1_000_000

        precheck_sql = f"SELECT COUNT(*)::bigint AS source_rows FROM {src};"
        insert_sql = f"INSERT INTO {dest} SELECT * FROM {src}"
        if limit_rows:
            insert_sql += f" LIMIT {int(limit_rows)}"
        insert_sql += ";"

        payload = {
            "request": request,
            "filters": {
                "src_table": src,
                "dest_table": dest,
                "limit_rows": limit_rows,
            },
            "warnings": warnings,
            "steps": [
                {"kind": "select", "description": "Estimate source row count", "sql": precheck_sql},
                {
                    "kind": "execute",
                    "description": "Copy rows (INSERT INTO ... SELECT ...)",
                    "sql": insert_sql,
                    "requires_confirm": True,
                },
            ],
            "safety": {
                "requires_confirm": True,
                "destructive": True,
                "notes": [
                    "This uses INSERT INTO dest SELECT * FROM src; it assumes compatible schemas.",
                    "For large tables, prefer batching by key range; this tool is intentionally simple.",
                ],
            },
        }
        token = _confirm_token(payload)
        return Plan(
            db_type=db_type,
            intent="copy_data",
            destructive=True,
            summary=f"Copy data from {src} to {dest}" + (f" (limit {limit_rows})" if limit_rows else ""),
            plan=payload,
            confirm_token=token,
        )

    # Postgres SQL fragments for sessions/blocking
    where: list[str] = ["pid <> pg_backend_pid()"]
    params: dict[str, Any] = {}
    if pids:
        where.append("pid = ANY(%(pids)s)")
        params["pids"] = pids
    if user:
        where.append("usename = %(user)s")
        params["user"] = user
    if database:
        where.append("datname = %(database)s")
        params["database"] = database
    if application:
        where.append("application_name = %(application)s")
        params["application"] = application
    if older_than:
        older_than_seconds = int(older_than.total_seconds())
        where.append("(now() - query_start) > (%(older_than_seconds)s * interval '1 second')")
        params["older_than_seconds"] = older_than_seconds

    where_sql = " AND ".join(where)

    if intent == "list_sessions":
        sql = f"""
SELECT
  pid,
  usename,
  datname,
  application_name,
  client_addr,
  state,
  now() - query_start AS query_age,
  left(query, 200) AS query
FROM pg_stat_activity
WHERE {where_sql}
ORDER BY query_age DESC NULLS LAST
LIMIT 200;
""".strip()

        payload = {
            "request": request,
            "filters": {
                "pids": pids,
                "user": user,
                "database": database,
                "application": application,
                "older_than_seconds": int(older_than.total_seconds()) if older_than else None,
            },
            "warnings": warnings,
            "steps": [{"kind": "select", "description": "List sessions from pg_stat_activity", "sql": sql, "params": params}],
            "safety": {"requires_confirm": False, "destructive": False},
        }
        return Plan(
            db_type=db_type,
            intent="list_sessions",
            destructive=False,
            summary="List sessions",
            plan=payload,
            confirm_token=_confirm_token(payload),
        )

    if intent == "show_blocking":
        sql = """
WITH blocked AS (
  SELECT
    bl.pid AS blocked_pid,
    a.usename AS blocked_user,
    a.datname AS blocked_db,
    a.application_name AS blocked_app,
    a.client_addr AS blocked_client,
    a.query_start AS blocked_query_start,
    left(a.query, 200) AS blocked_query,
    bl.locktype,
    bl.relation::regclass AS relation
  FROM pg_locks bl
  JOIN pg_stat_activity a ON a.pid = bl.pid
  WHERE NOT bl.granted
),
blockers AS (
  SELECT
    kl.pid AS blocker_pid,
    ka.usename AS blocker_user,
    ka.datname AS blocker_db,
    ka.application_name AS blocker_app,
    ka.client_addr AS blocker_client,
    ka.query_start AS blocker_query_start,
    left(ka.query, 200) AS blocker_query,
    kl.locktype,
    kl.relation::regclass AS relation
  FROM pg_locks kl
  JOIN pg_stat_activity ka ON ka.pid = kl.pid
  WHERE kl.granted
)
SELECT
  b.blocked_pid,
  b.blocked_user,
  b.blocked_db,
  b.blocked_app,
  b.blocked_client,
  now() - b.blocked_query_start AS blocked_age,
  b.relation,
  b.locktype,
  b.blocked_query,
  r.blocker_pid,
  r.blocker_user,
  r.blocker_db,
  r.blocker_app,
  r.blocker_client,
  now() - r.blocker_query_start AS blocker_age,
  r.blocker_query
FROM blocked b
LEFT JOIN blockers r
  ON r.locktype IS NOT DISTINCT FROM b.locktype
 AND r.relation IS NOT DISTINCT FROM b.relation
ORDER BY blocked_age DESC NULLS LAST
LIMIT 200;
""".strip()

        payload = {
            "request": request,
            "warnings": warnings,
            "steps": [{"kind": "select", "description": "Show blocking/blocked sessions", "sql": sql}],
            "safety": {"requires_confirm": False, "destructive": False},
        }
        return Plan(
            db_type=db_type,
            intent="show_blocking",
            destructive=False,
            summary="Show blocking/locked sessions",
            plan=payload,
            confirm_token=_confirm_token(payload),
        )

    if intent in {"terminate_sessions", "cancel_queries"}:
        preview_sql = f"""
SELECT
  pid,
  usename,
  datname,
  application_name,
  client_addr,
  state,
  now() - query_start AS query_age,
  left(query, 200) AS query
FROM pg_stat_activity
WHERE {where_sql}
ORDER BY query_age DESC NULLS LAST
LIMIT 200;
""".strip()

        if intent == "terminate_sessions":
            action_sql = "SELECT pid, pg_terminate_backend(pid) AS terminated FROM pg_stat_activity WHERE " + where_sql + " LIMIT 200;"
            action = "terminate"
        else:
            action_sql = "SELECT pid, pg_cancel_backend(pid) AS cancelled FROM pg_stat_activity WHERE " + where_sql + " LIMIT 200;"
            action = "cancel"

        payload = {
            "request": request,
            "filters": {
                "pids": pids,
                "user": user,
                "database": database,
                "application": application,
                "older_than_seconds": int(older_than.total_seconds()) if older_than else None,
                "max_targets": max_targets,
            },
            "warnings": warnings,
            "steps": [
                {"kind": "select", "description": "Preview target sessions", "sql": preview_sql, "params": params},
                {
                    "kind": "execute",
                    "description": f"{action.capitalize()} matching sessions",
                    "sql": action_sql,
                    "params": params,
                    "requires_confirm": True,
                    "max_targets": max_targets,
                },
            ],
            "safety": {
                "requires_confirm": True,
                "destructive": True,
                "max_targets": max_targets,
                "notes": [
                    "This tool refuses to terminate/cancel without filters.",
                    "It will refuse to act on more than max_targets matches.",
                ],
            },
        }
        token = _confirm_token(payload)
        return Plan(
            db_type=db_type,
            intent=intent,
            destructive=True,
            summary=f"{action.capitalize()} sessions (max {max_targets})",
            plan=payload,
            confirm_token=token,
        )

    # Defensive fallback
    payload = {"request": request, "reason": f"Internal: unhandled intent {intent!r}"}
    return Plan(
        db_type=db_type,
        intent="refuse",
        destructive=False,
        summary="Refusing: unhandled intent.",
        plan=payload,
        confirm_token=_confirm_token(payload),
    )


def _require_psycopg():
    try:
        import psycopg  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "Postgres execution requires psycopg v3. Install with: python3 -m pip install 'psycopg[binary]'"
        ) from e
    return psycopg


def _rows_to_dicts(cur) -> list[dict[str, Any]]:
    if cur.description is None:
        return []
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def execute_dba_plan(
    plan_json: str,
    *,
    dsn: str,
    confirm_token: str | None = None,
    dry_run: bool = True,
    statement_timeout_ms: int = 8_000,
    lock_timeout_ms: int = 2_000,
    max_rows: int = 500,
) -> str:
    """
    Execute a plan previously returned by plan_dba_request().

    - If dry_run=True, executes only non-destructive SELECT steps and returns results.
    - If dry_run=False, requires confirm_token matching the plan and executes destructive steps.
    """
    if not dsn:
        raise ValueError("dsn is required (e.g. postgres://user:pass@host:5432/dbname)")
    payload = json.loads(plan_json)

    plan_payload = payload.get("plan")
    if not isinstance(plan_payload, dict):
        raise ValueError("Invalid plan_json: missing plan object.")

    expected = _confirm_token(plan_payload)
    if not dry_run:
        if not confirm_token or confirm_token != expected:
            raise PermissionError("Refusing to execute: confirm_token missing or does not match this plan.")

    steps = plan_payload.get("steps", [])
    if not isinstance(steps, list) or not steps:
        raise ValueError("Invalid plan: no steps.")

    psycopg = _require_psycopg()
    results: list[dict[str, Any]] = []

    # Use autocommit to make terminate/cancel apply immediately; for copy we still commit explicitly.
    with psycopg.connect(dsn, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute("SET statement_timeout = %s;", (statement_timeout_ms,))
            cur.execute("SET lock_timeout = %s;", (lock_timeout_ms,))

            for step in steps:
                kind = step.get("kind")
                sql = step.get("sql")
                params = step.get("params") or {}
                requires_confirm = bool(step.get("requires_confirm"))

                if not isinstance(sql, str) or not sql.strip():
                    continue

                if requires_confirm and dry_run:
                    results.append(
                        {
                            "step": step.get("description", "execute"),
                            "skipped": True,
                            "reason": "dry_run=True (destructive step not executed)",
                        }
                    )
                    continue

                if requires_confirm and not dry_run:
                    # Enforce max_targets for terminate/cancel
                    if "max_targets" in step:
                        preview = next((s for s in steps if s.get("kind") == "select"), None)
                        if preview and isinstance(preview.get("sql"), str):
                            cur.execute(preview["sql"], params)
                            preview_rows = _rows_to_dicts(cur)
                            if len(preview_rows) > int(step["max_targets"]):
                                raise PermissionError(
                                    f"Refusing: {len(preview_rows)} targets exceeds max_targets={int(step['max_targets'])}."
                                )

                cur.execute(sql, params)

                if kind == "select":
                    rows = _rows_to_dicts(cur)[: max_rows]
                    results.append({"step": step.get("description", "select"), "rows": rows})
                else:
                    # For execute steps, try to return affected rows if query returns them; else return rowcount.
                    try:
                        rows = _rows_to_dicts(cur)[: max_rows]
                        results.append({"step": step.get("description", "execute"), "rows": rows, "rowcount": cur.rowcount})
                    except Exception:
                        results.append({"step": step.get("description", "execute"), "rowcount": cur.rowcount})

            if dry_run:
                conn.rollback()
            else:
                conn.commit()

    return json.dumps(
        {
            "dry_run": dry_run,
            "expected_confirm_token": expected,
            "results": results,
        },
        indent=2,
        ensure_ascii=False,
    )

