"""Natural Language DBA Command Executor (Oracle + OpenAI).

You type intent in plain English; the tool proposes ONE SQL statement (or PL/SQL block)
with structured metadata, applies local safety checks, and only executes after an
explicit confirmation.

Configuration (env vars):
- OPENAI_API_KEY: OpenAI API key
- ORACLE_USER / ORACLE_PASSWORD / ORACLE_DSN: Oracle connection

Examples:
- Dry-run (no DB needed):
  python3 2_openai/community_contributions/nl_oracle_dba_executor/nl_oracle_dba_executor.py --dry-run

- Interactive, read-only (default):
  ORACLE_USER=scott ORACLE_PASSWORD=tiger ORACLE_DSN=localhost/orclpdb1 \
  python3 2_openai/community_contributions/nl_oracle_dba_executor/nl_oracle_dba_executor.py

- Allow writes (still requires confirmation):
  ... python3 .../nl_oracle_dba_executor.py --allow-write

Notes:
- This tool intentionally blocks multi-statement payloads.
- By default it only executes read-only queries.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import getpass
import json
import os
import re
import sys
import textwrap
from typing import Any, Dict, List, Literal, Optional, Tuple


def _now_utc_iso() -> str:
    return _dt.datetime.now(tz=_dt.timezone.utc).isoformat()


def _eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


def _compact(s: str, max_len: int = 4000) -> str:
    s2 = re.sub(r"\s+", " ", s).strip()
    if len(s2) <= max_len:
        return s2
    return s2[: max_len - 3] + "..."


def _load_env(name: str, default: Optional[str] = None) -> Optional[str]:
    v = os.getenv(name)
    if v is None or v.strip() == "":
        return default
    return v


def _is_probably_multistatement(sql: str) -> bool:
    # Conservative: disallow semicolon and SQL*Plus slash terminator.
    # Oracle allows semicolons in some contexts (rare in single statement), but
    # blocking them keeps the executor safer.
    stripped = sql.strip()
    if ";" in stripped:
        return True
    if re.search(r"(^|\n)\s*/\s*(\n|$)", stripped):
        return True
    return False


def _first_token(sql: str) -> str:
    m = re.match(r"\s*([A-Za-z_]+)", sql)
    return (m.group(1) if m else "").upper()


_BLOCK_KEYWORDS = {
    # DDL / destructive
    "DROP",
    "TRUNCATE",
    "FLASHBACK",
    "PURGE",
    "RENAME",
    "ALTER",
    "CREATE",
    "REPLACE",
    # DML
    "INSERT",
    "UPDATE",
    "DELETE",
    "MERGE",
    # Transaction control
    "COMMIT",
    "ROLLBACK",
    "SAVEPOINT",
    # Privileges / security
    "GRANT",
    "REVOKE",
    "AUDIT",
    "NOAUDIT",
    # Admin-ish
    "SHUTDOWN",
    "STARTUP",
    "RECOVER",
}


def _looks_write_or_admin(sql: str) -> bool:
    tok = _first_token(sql)
    if tok in _BLOCK_KEYWORDS:
        return True
    # Catch common Oracle admin phrases even if token is BEGIN/DECLARE.
    up = sql.upper()
    if "ALTER SYSTEM" in up or "ALTER DATABASE" in up:
        return True
    if "DBMS_SCHEDULER" in up or "DBMS_JOB" in up:
        return True
    if "UTL_HTTP" in up or "UTL_TCP" in up or "UTL_FILE" in up:
        return True
    return False


def _render_table(headers: List[str], rows: List[Tuple[Any, ...]], max_rows: int = 200) -> str:
    rows2 = rows[:max_rows]
    cols = len(headers)
    widths = [len(h) for h in headers]
    for r in rows2:
        for i in range(cols):
            widths[i] = max(widths[i], len(str(r[i]) if r[i] is not None else ""))

    def fmt_row(r: List[str]) -> str:
        return " | ".join(s.ljust(widths[i]) for i, s in enumerate(r))

    lines = [fmt_row(headers), "-+-".join("-" * w for w in widths)]
    for r in rows2:
        lines.append(fmt_row([str(v) if v is not None else "" for v in r]))
    if len(rows) > max_rows:
        lines.append(f"… ({len(rows) - max_rows} more rows)")
    return "\n".join(lines)


@dataclasses.dataclass(frozen=True)
class Plan:
    kind: Literal["sql", "plsql", "refuse"]
    sql: str
    binds: Dict[str, Any]
    read_only: bool
    risk: Literal["low", "medium", "high"]
    rationale: str
    notes: str


_ORACLE_SQL_JSON_SCHEMA: Dict[str, Any] = {
    "name": "oracle_dba_plan",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "kind": {"type": "string", "enum": ["sql", "plsql", "refuse"]},
            "sql": {"type": "string"},
            "binds": {"type": "object", "additionalProperties": True},
            "read_only": {"type": "boolean"},
            "risk": {"type": "string", "enum": ["low", "medium", "high"]},
            "rationale": {"type": "string"},
            "notes": {"type": "string"},
        },
        "required": ["kind", "sql", "binds", "read_only", "risk", "rationale", "notes"],
    },
}


_SYSTEM_PROMPT = """You translate a user's natural-language DBA request into a single Oracle SQL statement or a single PL/SQL block.

Hard requirements:
- Output MUST be valid JSON per the provided schema.
- Produce exactly ONE statement/block in `sql` (no semicolons, no SQL*Plus slash terminators).
- Prefer read-only queries (SELECT) and dynamic performance views (V$, GV$) / DBA_ views.
- If the user requests destructive or privilege-changing work, set kind=refuse and explain why.
- Never invent table names; if unknown, query data dictionary views to discover them.
- Use bind variables in `sql` when user supplies values (e.g., :username) and include them in `binds`.

Safety classification:
- Set read_only=true only if it is strictly read-only.
- risk=low for safe read-only queries; medium for potentially sensitive reads (e.g., password hashes) or heavy queries; high for any write/admin intent.
"""


def _parse_plan(raw_json: str) -> Plan:
    try:
        obj = json.loads(raw_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON: {e}") from e

    for k in ["kind", "sql", "binds", "read_only", "risk", "rationale", "notes"]:
        if k not in obj:
            raise ValueError(f"Missing required field in model output: {k}")

    kind = obj["kind"]
    if kind not in ("sql", "plsql", "refuse"):
        raise ValueError(f"Invalid plan.kind: {kind}")

    risk = obj["risk"]
    if risk not in ("low", "medium", "high"):
        raise ValueError(f"Invalid plan.risk: {risk}")

    sql = str(obj["sql"] or "").strip()
    binds = obj.get("binds") or {}
    if not isinstance(binds, dict):
        raise ValueError("plan.binds must be an object")

    return Plan(
        kind=kind,
        sql=sql,
        binds=binds,
        read_only=bool(obj["read_only"]),
        risk=risk,
        rationale=str(obj["rationale"] or "").strip(),
        notes=str(obj["notes"] or "").strip(),
    )


def _get_openai_client():
    try:
        from openai import OpenAI
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "OpenAI SDK not available. Ensure `openai` is installed."
        ) from e
    return OpenAI()


def propose_plan(*, model: str, user_request: str) -> Plan:
    client = _get_openai_client()

    resp = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_request},
        ],
        text={"format": {"type": "json_schema", "json_schema": _ORACLE_SQL_JSON_SCHEMA}},
    )

    raw = getattr(resp, "output_text", None)
    if not raw:
        # Fallback: try to reconstruct text from outputs.
        try:
            raw = "".join(
                part.text
                for item in resp.output
                for part in getattr(item, "content", [])
                if getattr(part, "type", None) in ("output_text", "text")
            )
        except Exception:
            raw = None

    if not raw:
        raise RuntimeError("OpenAI response did not include output_text")

    return _parse_plan(raw)


def _confirm(prompt: str) -> bool:
    try:
        ans = input(prompt).strip().lower()
    except EOFError:
        return False
    return ans in {"y", "yes"}


def _connect_oracle(user: str, password: str, dsn: str):
    try:
        import oracledb
    except Exception as e:
        raise RuntimeError(
            "Oracle driver not available. Install `oracledb` (python-oracledb)."
        ) from e

    # Thin mode works without Oracle Client for most use cases.
    return oracledb.connect(user=user, password=password, dsn=dsn)


def execute_oracle(*, sql: str, binds: Dict[str, Any], commit: bool) -> Tuple[List[str], List[Tuple[Any, ...]], int]:
    user = _load_env("ORACLE_USER")
    password = _load_env("ORACLE_PASSWORD")
    dsn = _load_env("ORACLE_DSN")

    if not user:
        raise RuntimeError("Missing ORACLE_USER env var")
    if not password:
        # Allow prompting in interactive use.
        password = getpass.getpass("ORACLE_PASSWORD: ")
    if not dsn:
        raise RuntimeError("Missing ORACLE_DSN env var (e.g., localhost/orclpdb1)")

    conn = _connect_oracle(user=user, password=password, dsn=dsn)
    try:
        cur = conn.cursor()
        cur.execute(sql, binds or None)

        headers: List[str] = []
        rows: List[Tuple[Any, ...]] = []
        rowcount = cur.rowcount if cur.rowcount is not None else 0

        if cur.description:
            headers = [d[0] for d in cur.description]
            rows = cur.fetchall()
            rowcount = len(rows)

        if commit:
            conn.commit()
        else:
            conn.rollback()

        return headers, rows, rowcount
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(
        description="Natural language → safe Oracle DBA SQL executor (OpenAI + python-oracledb).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """\
            Environment:
              OPENAI_API_KEY must be set for OpenAI.
              ORACLE_USER / ORACLE_PASSWORD / ORACLE_DSN for execution.

            Safety:
              - Default is read-only execution.
              - Multi-statement payloads are blocked.
              - Writes require --allow-write plus confirmation.
            """
        ),
    )
    p.add_argument("--model", default=_load_env("OPENAI_MODEL", "gpt-4.1-mini"), help="OpenAI model")
    p.add_argument("--dry-run", action="store_true", help="Do not connect or execute; only propose")
    p.add_argument("--allow-write", action="store_true", help="Allow non-read-only statements (still confirmed)")
    p.add_argument("--yes", action="store_true", help="Skip interactive confirmation (dangerous)")
    p.add_argument(
        "--request",
        "-r",
        default=None,
        help="One-shot request (otherwise interactive)",
    )

    args = p.parse_args(argv)

    if not args.request:
        _eprint("Enter a DBA request in natural language (Ctrl-D to exit).")

    while True:
        if args.request is not None:
            user_request = args.request
        else:
            try:
                user_request = input("db> ").strip()
            except EOFError:
                _eprint("\nbye")
                return 0

        if not user_request:
            if args.request is not None:
                return 2
            continue

        try:
            plan = propose_plan(model=args.model, user_request=user_request)
        except Exception as e:
            _eprint(f"Failed to generate plan: {e}")
            return 1 if args.request is not None else 0

        print("\n=== Proposed Plan ===")
        print(f"time: {_now_utc_iso()}")
        print(f"kind: {plan.kind}")
        print(f"read_only: {plan.read_only}")
        print(f"risk: {plan.risk}")
        if plan.rationale:
            print(f"rationale: {_compact(plan.rationale, 800)}")
        if plan.notes:
            print(f"notes: {_compact(plan.notes, 800)}")

        if plan.kind == "refuse":
            print("\nModel refused to produce an executable statement for safety reasons.")
            if args.request is not None:
                return 3
            continue

        if not plan.sql:
            _eprint("Model returned empty SQL.")
            return 1 if args.request is not None else 0

        if _is_probably_multistatement(plan.sql):
            _eprint("Blocked: statement appears to contain multiple statements/terminators.")
            _eprint("Proposed SQL (blocked):")
            print(plan.sql)
            return 4 if args.request is not None else 0

        local_write = _looks_write_or_admin(plan.sql)
        if local_write and not args.allow_write:
            _eprint("Blocked: statement appears write/admin. Re-run with --allow-write if intended.")
            _eprint("Proposed SQL (blocked):")
            print(plan.sql)
            return 5 if args.request is not None else 0

        if plan.read_only is False and not args.allow_write:
            _eprint("Blocked: model marked statement as not read-only.")
            _eprint("Proposed SQL (blocked):")
            print(plan.sql)
            return 6 if args.request is not None else 0

        print("\n--- SQL ---")
        print(plan.sql)
        if plan.binds:
            print("\n--- Binds ---")
            print(json.dumps(plan.binds, indent=2, sort_keys=True, default=str))

        if args.dry_run:
            print("\n(dry-run) Not executing.")
            return 0 if args.request is not None else 0

        needs_confirm = True
        if args.yes:
            needs_confirm = False

        if needs_confirm:
            if local_write or (plan.risk == "high"):
                _eprint("\nHigh-risk operation detected.")
            if not _confirm("\nExecute this on Oracle now? [y/N]: "):
                print("Not executed.")
                if args.request is not None:
                    return 0
                continue

        try:
            headers, rows, rowcount = execute_oracle(
                sql=plan.sql,
                binds=plan.binds,
                commit=bool(args.allow_write and (not plan.read_only)),
            )
        except Exception as e:
            _eprint(f"Execution failed: {e}")
            return 1 if args.request is not None else 0

        print("\n=== Result ===")
        if headers:
            print(_render_table(headers, rows))
            print(f"\nrows: {rowcount}")
        else:
            print(f"OK (rowcount: {rowcount})")

        if args.request is not None:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
