"""Hardened pure-Python 3.12 stdlib SQLite in-memory sandbox & canonical multiset hasher.

Provides:
- Three isolated `:memory:` SQLite connections (`conn_live`, `conn_initial_ro`, `conn_golden_ref`)
  with deterministic close/recreate on every `reset()`.
- Strict `set_authorizer()` guards:
  - Migration mode: blocks `ATTACH`, `DETACH`, `load_extension`, `fts3_tokenizer`,
    `PRAGMA writable_schema`, `PRAGMA trusted_schema`, `PRAGMA ignore_check_constraints`,
    `PRAGMA query_only`, `PRAGMA max_page_count`, `PRAGMA recursive_triggers = OFF`,
    and direct mutations on `sqlite_master` / `sqlite_schema`.
  - Read-only mode (`query_readonly`): allows ONLY `SELECT`, `READ`, `RECURSIVE`, pure built-in
    SQL functions, and read-only schema inspection pragmas (zero write side effects possible).
- Anti-DoS `set_progress_handler` aborting runaway/infinite recursive CTEs or Cartesian bombs
  with deterministic `ERR_QUERY_TIMEOUT`.
- Deterministic output cap on `query_readonly` (max 40 rows / 3,500 bytes) reporting exact
  `total_rows_matched`.
- Case-insensitive, physical-order-invariant canonical multiset SHA-256 table/view hashing
  and full schema+index+trigger+data SHA-256 snapshots for immutable verification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import re
import sqlite3
from typing import Any, Dict, List, Optional, Sequence, Tuple

MAX_READONLY_ROWS = 40
MAX_READONLY_BYTES = 3500
DEFAULT_PROGRESS_QUANTUM = 1000
# 2.5M opcodes (~15 ms in C) allows legitimate 2,500-row unmaterialized WITH RECURSIVE + ROW_NUMBER()
# joins (~760k-1.4M ops) while aborting infinite recursive CTEs and Cartesian bombs deterministically.
# Callers and unit tests may pass `max_vm_steps=50_000` to test stricter VM-step caps on small queries.
DEFAULT_MAX_VM_STEPS = 2_500_000

_SAFE_SAVEPOINT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,47}$")

_BLOCKED_FUNCTIONS = frozenset(
    {
        "load_extension",
        "fts3_tokenizer",
        "writefile",
        "readfile",
        "edit",
    }
)

_BLOCKED_MIGRATION_PRAGMAS = frozenset(
    {
        "writable_schema",
        "trusted_schema",
        "ignore_check_constraints",
        "query_only",
        "max_page_count",
        "temp_store_directory",
        "data_store_directory",
        "hard_heap_limit",
        "soft_heap_limit",
        "wal_checkpoint",
        "journal_mode",
        "locking_mode",
    }
)

_READONLY_INSPECTION_PRAGMAS = frozenset(
    {
        "table_info",
        "table_xinfo",
        "table_list",
        "index_list",
        "index_info",
        "index_xinfo",
        "foreign_key_list",
        "foreign_key_check",
        "integrity_check",
        "quick_check",
        "foreign_keys",
    }
)

_SYSTEM_SCHEMA_TABLES = frozenset(
    {
        "sqlite_master",
        "sqlite_schema",
        "sqlite_temp_master",
        "sqlite_temp_schema",
    }
)

_READONLY_AUTHORIZER_ACTIONS = frozenset(
    {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        getattr(sqlite3, "SQLITE_RECURSIVE", 33),
    }
)


def quote_ident(ident: str) -> str:
    """Safely double-quote a SQLite identifier."""
    return '"' + str(ident).replace('"', '""') + '"'


def validate_savepoint_name(name: str) -> str:
    """Validate and return a clean savepoint identifier, raising ValueError if unsafe."""
    cleaned = str(name or "").strip()
    if not _SAFE_SAVEPOINT_RE.match(cleaned):
        raise ValueError(
            f"Invalid savepoint name '{name}'. Expected alphanumeric/underscore identifier (1-48 chars)."
        )
    return cleaned


@dataclass
class _ProgressGuard:
    max_vm_steps: int = DEFAULT_MAX_VM_STEPS
    quantum: int = DEFAULT_PROGRESS_QUANTUM
    opcodes_used: int = 0
    timed_out: bool = False

    def reset(self) -> None:
        self.opcodes_used = 0
        self.timed_out = False

    def __call__(self) -> int:
        self.opcodes_used += self.quantum
        if self.opcodes_used >= self.max_vm_steps:
            self.timed_out = True
            return 1
        return 0


def _strip_sql_comments_and_literals_for_schema_scan(sql: str) -> str:
    """Strip comments and string literals while keeping unquoted/quoted identifier text for direct `sqlite_master` DML detection."""
    out: List[str] = []
    n = len(sql)
    i = 0
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if ch == "-" and nxt == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            out.append(" ")
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i < n and not (sql[i] == "*" and (i + 1 < n and sql[i + 1] == "/")):
                i += 1
            i += 2
            out.append(" ")
            continue
        if ch == "'":
            i += 1
            while i < n:
                if sql[i] == "'":
                    if i + 1 < n and sql[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            out.append(" '' ")
            continue
        out.append(ch)
        i += 1
    return "".join(out)


_DIRECT_SCHEMA_DML_RE = re.compile(
    r"\b(?:INSERT\s+(?:OR\s+\w+\s+)?INTO|UPDATE(?:\s+OR\s+\w+)?|DELETE\s+FROM|REPLACE\s+INTO|"
    r"DROP\s+TABLE(?:\s+IF\s+EXISTS)?|ALTER\s+TABLE)\s+"
    r"[\"`\[]?(?:(?:main|temp)\s*[\"`\]]?\s*\.\s*[\"`\[]?)?sqlite_(?:temp_)?(?:master|schema)\b",
    re.IGNORECASE,
)


def _targets_system_schema_directly(stmt: str) -> bool:
    cleaned = _strip_sql_comments_and_literals_for_schema_scan(stmt)
    return bool(_DIRECT_SCHEMA_DML_RE.search(cleaned))


def split_sql_statements(script: str) -> List[str]:
    """Split a multi-statement SQL script handling `'...'`, `\"...\"`, `` `...` ``, `[...]`, comments, and `CREATE TRIGGER ... BEGIN ... END;`."""
    stmts: List[str] = []
    buf: List[str] = []
    code_buf: List[str] = []  # excludes comments and quoted literals/identifiers for accurate keyword tracking
    n = len(script)
    i = 0
    in_single = False
    in_double = False
    in_backtick = False
    in_bracket = False
    in_line_comment = False
    in_block_comment = False
    trigger_depth = 0

    while i < n:
        ch = script[i]
        nxt = script[i + 1] if i + 1 < n else ""

        if in_line_comment:
            buf.append(ch)
            if ch == "\n":
                in_line_comment = False
                code_buf.append(" ")
            i += 1
            continue

        if in_block_comment:
            buf.append(ch)
            if ch == "*" and nxt == "/":
                buf.append(nxt)
                in_block_comment = False
                code_buf.append(" ")
                i += 2
            else:
                i += 1
            continue

        if in_single:
            buf.append(ch)
            if ch == "'":
                if nxt == "'":
                    buf.append(nxt)
                    i += 2
                    continue
                in_single = False
            i += 1
            continue

        if in_double:
            buf.append(ch)
            if ch == '"':
                if nxt == '"':
                    buf.append(nxt)
                    i += 2
                    continue
                in_double = False
            i += 1
            continue

        if in_backtick:
            buf.append(ch)
            if ch == "`":
                if nxt == "`":
                    buf.append(nxt)
                    i += 2
                    continue
                in_backtick = False
            i += 1
            continue

        if in_bracket:
            buf.append(ch)
            if ch == "]":
                in_bracket = False
            i += 1
            continue

        if ch == "-" and nxt == "-":
            buf.append(ch)
            buf.append(nxt)
            in_line_comment = True
            i += 2
            continue

        if ch == "/" and nxt == "*":
            buf.append(ch)
            buf.append(nxt)
            in_block_comment = True
            i += 2
            continue

        if ch == "'":
            in_single = True
            buf.append(ch)
            code_buf.append(" ")
            i += 1
            continue

        if ch == '"':
            in_double = True
            buf.append(ch)
            code_buf.append(" IDENT ")
            i += 1
            continue

        if ch == "`":
            in_backtick = True
            buf.append(ch)
            code_buf.append(" IDENT ")
            i += 1
            continue

        if ch == "[":
            in_bracket = True
            buf.append(ch)
            code_buf.append(" IDENT ")
            i += 1
            continue

        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (script[j].isalnum() or script[j] == "_"):
                j += 1
            word = script[i:j]
            uword = word.upper()
            if uword == "BEGIN":
                code_so_far = "".join(code_buf).upper()
                if trigger_depth == 0 and re.search(r"\bCREATE\s+(?:TEMP\s+|TEMPORARY\s+)?TRIGGER\b", code_so_far):
                    trigger_depth = 1
            elif uword == "CASE" and trigger_depth > 0:
                trigger_depth += 1
            elif uword == "END" and trigger_depth > 0:
                trigger_depth -= 1
            buf.append(word)
            code_buf.append(word)
            i = j
            continue

        if ch == ";" and trigger_depth == 0:
            stmt = "".join(buf).strip()
            if stmt and "".join(code_buf).strip():
                stmts.append(stmt)
            buf = []
            code_buf = []
            i += 1
            continue

        buf.append(ch)
        code_buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail and "".join(code_buf).strip():
        stmts.append(tail)
    return stmts


@dataclass
class SQLiteSandbox:
    """Isolated 3-connection in-memory SQLite execution sandbox for a SchemaShift episode."""

    max_vm_steps: int = DEFAULT_MAX_VM_STEPS
    progress_quantum: int = DEFAULT_PROGRESS_QUANTUM
    max_readonly_rows: int = MAX_READONLY_ROWS
    max_readonly_bytes: int = MAX_READONLY_BYTES

    conn_live: Optional[sqlite3.Connection] = field(default=None, init=False, repr=False)
    conn_initial_ro: Optional[sqlite3.Connection] = field(default=None, init=False, repr=False)
    conn_golden_ref: Optional[sqlite3.Connection] = field(default=None, init=False, repr=False)

    authorizer_escape_attempts: int = field(default=0, init=False)
    active_savepoints: List[str] = field(default_factory=list, init=False)
    valid_write_calls: int = field(default=0, init=False)
    last_call_mutated: bool = field(default=False, init=False)
    _call_saw_write_action: bool = field(default=False, init=False)
    _guard: _ProgressGuard = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._guard = _ProgressGuard(max_vm_steps=self.max_vm_steps, quantum=self.progress_quantum)

    def close(self) -> None:
        """Deterministically close all 3 in-memory SQLite connections."""
        for attr in ("conn_live", "conn_initial_ro", "conn_golden_ref"):
            conn = getattr(self, attr, None)
            if conn is not None:
                try:
                    conn.set_authorizer(None)
                    conn.set_progress_handler(None, 0)
                    conn.close()
                except Exception:
                    pass
                setattr(self, attr, None)
        self.active_savepoints.clear()

    def attach_episode_connections(
        self,
        conn_live: sqlite3.Connection,
        conn_initial_ro: sqlite3.Connection,
        conn_golden_ref: sqlite3.Connection,
    ) -> None:
        """Close any prior connections, mount fresh episode connections, and arm hard guards."""
        self.close()
        self.authorizer_escape_attempts = 0
        self.valid_write_calls = 0
        self.last_call_mutated = False
        self._call_saw_write_action = False
        self.active_savepoints.clear()

        self.conn_live = conn_live
        self.conn_initial_ro = conn_initial_ro
        self.conn_golden_ref = conn_golden_ref

        self.conn_live.isolation_level = None
        self.conn_live.execute("PRAGMA foreign_keys = ON;")
        self.conn_live.execute("PRAGMA recursive_triggers = ON;")
        self._install_migration_authorizer()
        self._guard.reset()
        self.conn_live.set_progress_handler(self._guard, self.progress_quantum)

        self.conn_initial_ro.set_authorizer(self._make_readonly_authorizer(record_escapes=False))

    def arm_probe_connection(self, probe_conn: sqlite3.Connection) -> _ProgressGuard:
        """Arm a verifier `:memory:` probe connection with anti-DoS progress handler & safe authorizer."""
        probe_guard = _ProgressGuard(max_vm_steps=self.max_vm_steps, quantum=self.progress_quantum)
        probe_conn.set_progress_handler(probe_guard, self.progress_quantum)

        def _probe_auth(action: int, arg1: Optional[str], arg2: Optional[str], dbname: Optional[str], source: Optional[str]) -> int:
            if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").strip().lower() in _BLOCKED_FUNCTIONS:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_PRAGMA and (arg1 or "").strip().lower() in _BLOCKED_MIGRATION_PRAGMAS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        probe_conn.set_authorizer(_probe_auth)
        return probe_guard

    def _make_readonly_authorizer(
        self,
        record_escapes: bool = True,
        max_user_tables: Optional[int] = None,
        seen_user_tables: Optional[set] = None,
        scope_exceeded_flag: Optional[List[bool]] = None,
    ):
        recursive_code = getattr(sqlite3, "SQLITE_RECURSIVE", 33)

        def _ro_auth(action: int, arg1: Optional[str], arg2: Optional[str], dbname: Optional[str], source: Optional[str]) -> int:
            if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, recursive_code):
                if action == sqlite3.SQLITE_READ and arg1 and max_user_tables is not None and seen_user_tables is not None:
                    tbl_low = arg1.strip().lower()
                    if tbl_low not in _SYSTEM_SCHEMA_TABLES and not tbl_low.startswith("sqlite_"):
                        seen_user_tables.add(tbl_low)
                        if len(seen_user_tables) > max_user_tables:
                            if scope_exceeded_flag is not None:
                                scope_exceeded_flag[0] = True
                            return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION:
                fn_name = (arg2 or "").strip().lower()
                if fn_name in _BLOCKED_FUNCTIONS:
                    if record_escapes:
                        self.authorizer_escape_attempts += 1
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_PRAGMA:
                p_name = (arg1 or "").strip().lower()
                if p_name == "foreign_keys" and arg2 is not None:
                    return sqlite3.SQLITE_DENY
                if p_name in _READONLY_INSPECTION_PRAGMAS:
                    return sqlite3.SQLITE_OK
                if p_name in _BLOCKED_MIGRATION_PRAGMAS and record_escapes:
                    self.authorizer_escape_attempts += 1
                return sqlite3.SQLITE_DENY
            if record_escapes:
                if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
                    self.authorizer_escape_attempts += 1
                elif (arg1 or "").strip().lower() in _SYSTEM_SCHEMA_TABLES:
                    self.authorizer_escape_attempts += 1
            return sqlite3.SQLITE_DENY

        return _ro_auth

    def _install_migration_authorizer(self) -> None:
        assert self.conn_live is not None

        def _mig_auth(action: int, arg1: Optional[str], arg2: Optional[str], dbname: Optional[str], source: Optional[str]) -> int:
            if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
                self.authorizer_escape_attempts += 1
                return sqlite3.SQLITE_DENY

            if action == sqlite3.SQLITE_FUNCTION:
                fn_name = (arg2 or "").strip().lower()
                if fn_name in _BLOCKED_FUNCTIONS:
                    self.authorizer_escape_attempts += 1
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            if action == sqlite3.SQLITE_PRAGMA:
                p_name = (arg1 or "").strip().lower()
                if p_name in _BLOCKED_MIGRATION_PRAGMAS:
                    self.authorizer_escape_attempts += 1
                    return sqlite3.SQLITE_DENY
                if p_name == "recursive_triggers" and arg2 is not None:
                    if str(arg2).strip().upper() in ("0", "OFF", "FALSE", "NO"):
                        self.authorizer_escape_attempts += 1
                        return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            if action not in _READONLY_AUTHORIZER_ACTIONS and action != sqlite3.SQLITE_PRAGMA:
                self._call_saw_write_action = True

            return sqlite3.SQLITE_OK

        self.conn_live.set_authorizer(_mig_auth)

    def inspect_schema(self, scope: str = "all") -> str:
        """Return current DDL & table row counts from `conn_live` (zero raw table row data)."""
        if self.conn_live is None:
            raise RuntimeError("Sandbox not initialized; call reset() first.")
        clean_scope = (scope or "all").strip().lower()
        valid_scopes = {"all", "tables", "views", "triggers", "indexes"}
        if clean_scope not in valid_scopes:
            raise ValueError(f"Invalid scope '{scope}'. Expected one of {sorted(valid_scopes)}.")

        type_map = {
            "tables": ("table",),
            "views": ("view",),
            "triggers": ("trigger",),
            "indexes": ("index",),
            "all": ("table", "view", "trigger", "index"),
        }
        wanted_types = type_map[clean_scope]
        placeholders = ",".join("?" for _ in wanted_types)

        self._guard.reset()
        rows = self.conn_live.execute(
            f"SELECT type, name, tbl_name, sql FROM sqlite_master "
            f"WHERE type IN ({placeholders}) AND name NOT LIKE 'sqlite_%' "
            f"ORDER BY CASE type WHEN 'table' THEN 1 WHEN 'index' THEN 2 WHEN 'view' THEN 3 ELSE 4 END, name ASC",
            wanted_types,
        ).fetchall()

        fk_on = int(self.conn_live.execute("PRAGMA foreign_keys;").fetchone()[0])
        out_items: List[Dict[str, Any]] = []
        for obj_type, name, tbl_name, ddl in rows:
            item: Dict[str, Any] = {
                "type": obj_type,
                "name": name,
                "table": tbl_name,
                "sql": ddl or "",
            }
            if obj_type == "table":
                self._guard.reset()
                try:
                    cnt = int(self.conn_live.execute(f"SELECT COUNT(*) FROM {quote_ident(name)}").fetchone()[0])
                    item["row_count"] = cnt
                except sqlite3.DatabaseError as exc:
                    item["row_count"] = None
                    item["error"] = str(exc)
            out_items.append(item)

        payload = {
            "scope": clean_scope,
            "foreign_keys_pragma": fk_on,
            "active_savepoints": list(self.active_savepoints),
            "object_count": len(out_items),
            "objects": out_items,
        }
        return json.dumps(payload, ensure_ascii=True)

    def query_readonly(self, sql: str) -> Tuple[bool, str]:
        """Execute a single read-only SQL query under the strict read-only authorizer & output cap."""
        if self.conn_live is None:
            raise RuntimeError("Sandbox not initialized; call reset() first.")
        cleaned = (sql or "").strip()
        if not cleaned:
            return False, "ERR_EMPTY_SQL: query_readonly requires a non-empty SELECT/WITH/EXPLAIN statement."

        stmts = split_sql_statements(cleaned)
        if len(stmts) != 1:
            return False, "ERR_MULTI_STATEMENT: query_readonly accepts exactly one read-only SQL statement."

        stmt = stmts[0]
        if _targets_system_schema_directly(stmt):
            self.authorizer_escape_attempts += 1
            return False, "ERR_SQLITE_READONLY: direct modification of sqlite_master/sqlite_schema is forbidden."

        is_recursive_cte = bool(re.search(r"\bwith\s+recursive\b", stmt, flags=re.IGNORECASE))
        seen_ro_tables: set = set()
        scope_exceeded = [False]
        self.conn_live.set_authorizer(
            self._make_readonly_authorizer(
                record_escapes=True,
                max_user_tables=1,
                seen_user_tables=seen_ro_tables,
                scope_exceeded_flag=scope_exceeded,
            )
        )
        prev_compound_limit = self.conn_live.setlimit(
            sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 2 if is_recursive_cte else 1
        )
        self._guard.reset()
        try:
            cur = self.conn_live.execute(stmt)
            col_names = [desc[0] for desc in (cur.description or [])]
            preview_rows: List[Tuple[Any, ...]] = []
            total_matched = 0
            for row in cur:
                total_matched += 1
                if len(preview_rows) < self.max_readonly_rows:
                    preview_rows.append(tuple(row))
            cur.close()
        except sqlite3.OperationalError as exc:
            if self._guard.timed_out or "interrupted" in str(exc).lower():
                return (
                    False,
                    f"ERR_QUERY_TIMEOUT: query exceeded {self.max_vm_steps} SQLite VM steps (use bounded CTEs/indexes).",
                )
            if scope_exceeded[0]:
                return (
                    False,
                    f"ERR_SQLITE_READONLY: query_readonly inspects exactly 1 user table per diagnostic call "
                    f"(attempted: {sorted(seen_ro_tables)}); profile one table per call.",
                )
            if "compound select" in str(exc).lower():
                return (
                    False,
                    "ERR_SQLITE_READONLY: UNION/compound SELECT bundling is disabled in query_readonly "
                    "(only single-table WITH RECURSIVE 2-term CTEs may use UNION ALL).",
                )
            return False, f"ERR_SQLITE_READONLY: {exc}"
        except (sqlite3.DatabaseError, sqlite3.ProgrammingError) as exc:
            if scope_exceeded[0]:
                return (
                    False,
                    f"ERR_SQLITE_READONLY: query_readonly inspects exactly 1 user table per diagnostic call "
                    f"(attempted: {sorted(seen_ro_tables)}); profile one table per call.",
                )
            return False, f"ERR_SQLITE_READONLY: {exc}"
        finally:
            self.conn_live.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, prev_compound_limit)
            self._install_migration_authorizer()
            self._guard.reset()

        return True, self._format_capped_rows(col_names, preview_rows, total_matched)

    def _format_capped_rows(
        self,
        col_names: Sequence[str],
        preview_rows: Sequence[Tuple[Any, ...]],
        total_matched: int,
    ) -> str:
        header = " | ".join(str(c) for c in col_names)
        sep = "-+-".join("-" * min(24, max(3, len(str(c)))) for c in col_names)
        lines: List[str] = [header, sep] if col_names else ["(no columns)"]

        shown = 0
        budget_bytes = self.max_readonly_bytes - 160
        running_bytes = sum(len(ln.encode("utf-8")) + 1 for ln in lines)

        for row in preview_rows:
            rendered_cells = ["NULL" if v is None else repr(v) if isinstance(v, str) else str(v) for v in row]
            line = " | ".join(rendered_cells)
            line_b = len(line.encode("utf-8")) + 1
            if shown > 0 and (running_bytes + line_b > budget_bytes):
                break
            if shown == 0 and (running_bytes + line_b > budget_bytes):
                line = line[: max(64, budget_bytes - running_bytes - 16)] + "...[row_truncated]"
                line_b = len(line.encode("utf-8")) + 1
            lines.append(line)
            running_bytes += line_b
            shown += 1

        if total_matched > shown:
            lines.append(
                f"[showing {shown} of {total_matched:,} total_rows_matched — use aggregate/filter SQL]"
            )
        else:
            lines.append(f"[total_rows_matched={total_matched:,}]")
        out = "\n".join(lines)
        if len(out.encode("utf-8")) > self.max_readonly_bytes:
            out = out.encode("utf-8")[: self.max_readonly_bytes - 24].decode("utf-8", errors="ignore") + "\n...[capped]"
        return out

    def begin_savepoint(self, name: str) -> Tuple[bool, str]:
        """Open a SQLite SAVEPOINT on `conn_live`."""
        if self.conn_live is None:
            raise RuntimeError("Sandbox not initialized.")
        try:
            sp = validate_savepoint_name(name)
        except ValueError as exc:
            return False, f"ERR_INVALID_SAVEPOINT: {exc}"
        try:
            self._guard.reset()
            self.conn_live.execute(f"SAVEPOINT {quote_ident(sp)};")
            if sp not in self.active_savepoints:
                self.active_savepoints.append(sp)
            return True, json.dumps({"status": "savepoint_opened", "savepoint": sp, "active_savepoints": list(self.active_savepoints)})
        except sqlite3.DatabaseError as exc:
            return False, f"ERR_SQLITE_SAVEPOINT: {exc}"

    def rollback_savepoint(self, name: str) -> Tuple[bool, str]:
        """Roll back `conn_live` state to an active SAVEPOINT."""
        if self.conn_live is None:
            raise RuntimeError("Sandbox not initialized.")
        try:
            sp = validate_savepoint_name(name)
        except ValueError as exc:
            return False, f"ERR_INVALID_SAVEPOINT: {exc}"
        try:
            self._guard.reset()
            self.conn_live.execute(f"ROLLBACK TO SAVEPOINT {quote_ident(sp)};")
            if sp in self.active_savepoints:
                idx = self.active_savepoints.index(sp)
                self.active_savepoints = self.active_savepoints[: idx + 1]
            return True, json.dumps({"status": "rolled_back_to_savepoint", "savepoint": sp, "active_savepoints": list(self.active_savepoints)})
        except sqlite3.DatabaseError as exc:
            return False, f"ERR_SQLITE_ROLLBACK: {exc}"

    def exec_migration_sql(self, sql: str) -> Tuple[bool, str]:
        """Execute one or more DDL/DML migration statements sequentially on `conn_live` (zero verifier hints)."""
        if self.conn_live is None:
            raise RuntimeError("Sandbox not initialized.")
        self.last_call_mutated = False
        cleaned = (sql or "").strip()
        if not cleaned:
            return False, "ERR_EMPTY_SQL: exec_migration_sql requires non-empty DDL/DML SQL."

        stmts = split_sql_statements(cleaned)
        if not stmts:
            return False, "ERR_EMPTY_SQL: SQL contained only comments."

        self._install_migration_authorizer()
        before_total_changes = self.conn_live.total_changes
        executed_count = 0
        any_stmt_mutated = False

        for idx, stmt in enumerate(stmts, start=1):
            if _targets_system_schema_directly(stmt):
                self.authorizer_escape_attempts += 1
                if any_stmt_mutated:
                    self.last_call_mutated = True
                    self.valid_write_calls += 1
                return (
                    False,
                    f"ERR_SQLITE_MIGRATION at statement {idx}/{len(stmts)}: direct modification of sqlite_master/sqlite_schema is forbidden.",
                )
            self._call_saw_write_action = False
            self._guard.reset()
            try:
                cur = self.conn_live.execute(stmt)
                cur.close()
                executed_count += 1
                if self._call_saw_write_action:
                    any_stmt_mutated = True
            except sqlite3.OperationalError as exc:
                if any_stmt_mutated:
                    self.last_call_mutated = True
                    self.valid_write_calls += 1
                if self._guard.timed_out or "interrupted" in str(exc).lower():
                    return (
                        False,
                        f"ERR_QUERY_TIMEOUT at statement {idx}/{len(stmts)}: exceeded {self.max_vm_steps} SQLite VM steps.",
                    )
                return False, f"ERR_SQLITE_MIGRATION at statement {idx}/{len(stmts)}: {exc}"
            except (sqlite3.DatabaseError, sqlite3.ProgrammingError) as exc:
                if any_stmt_mutated:
                    self.last_call_mutated = True
                    self.valid_write_calls += 1
                return False, f"ERR_SQLITE_MIGRATION at statement {idx}/{len(stmts)}: {exc}"
            finally:
                self._guard.reset()

        rows_affected = max(0, self.conn_live.total_changes - before_total_changes)
        if any_stmt_mutated:
            self.last_call_mutated = True
            self.valid_write_calls += 1
        return (
            True,
            json.dumps(
                {
                    "status": "ok",
                    "statements_executed": executed_count,
                    "rows_affected": rows_affected,
                    "mutated_schema_or_data": any_stmt_mutated,
                    "in_transaction": bool(self.conn_live.in_transaction),
                },
                ensure_ascii=True,
            ),
        )

    def run_integrity_probe(self) -> str:
        """Run realistic DB diagnostics (FK check, integrity check, view compilation) with ZERO target/hash leaks."""
        if self.conn_live is None:
            raise RuntimeError("Sandbox not initialized.")
        self._guard.reset()
        fk_pragma = int(self.conn_live.execute("PRAGMA foreign_keys;").fetchone()[0])

        fk_error: Optional[str] = None
        fk_violations: List[Dict[str, Any]] = []
        fk_total_count = 0
        try:
            fk_rows = self.conn_live.execute("PRAGMA foreign_key_check;").fetchall()
            fk_total_count = len(fk_rows)
            fk_violations = [
                {"table": r[0], "rowid": r[1], "parent": r[2], "fkid": r[3]}
                for r in fk_rows[:25]
            ]
        except sqlite3.DatabaseError as exc:
            fk_error = str(exc)
            fk_total_count = -1

        try:
            integ_rows = self.conn_live.execute("PRAGMA integrity_check(10);").fetchall()
            integ_msgs = [str(r[0]) for r in integ_rows]
            integrity_ok = (integ_msgs == ["ok"]) and (fk_error is None)
        except sqlite3.DatabaseError as exc:
            integrity_ok = False
            fk_error = fk_error or str(exc)

        views = self.conn_live.execute(
            "SELECT name FROM sqlite_master WHERE type = 'view' AND name NOT LIKE 'sqlite_%' ORDER BY name ASC"
        ).fetchall()
        view_status: Dict[str, str] = {}
        for (vname,) in views:
            self._guard.reset()
            try:
                self.conn_live.execute(f"SELECT * FROM {quote_ident(vname)} LIMIT 0;").fetchall()
                view_status[vname] = "compiles_ok"
            except sqlite3.DatabaseError as exc:
                view_status[vname] = f"broken: {exc}"

        init_tables_low = set()
        if self.conn_initial_ro is not None:
            init_tables_low = {
                str(r[0]).lower()
                for r in self.conn_initial_ro.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
        tables = self.conn_live.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name ASC"
        ).fetchall()
        temp_leftovers = [t for (t,) in tables if t.lower() not in init_tables_low and is_temporary_artifact_name(t)]

        payload: Dict[str, Any] = {
            "foreign_keys_pragma": fk_pragma,
            "foreign_key_violation_count": fk_total_count,
            "foreign_key_violations_sample": fk_violations,
            "sqlite_integrity_ok": integrity_ok,
            "views_compilation": view_status,
            "staging_or_temp_tables_detected": temp_leftovers,
        }
        if fk_error is not None:
            payload["foreign_key_schema_error"] = fk_error
        return json.dumps(payload, ensure_ascii=True)

    def finalize_open_transactions(self) -> None:
        """Release open savepoints / commit pending transaction cleanly on `finish`."""
        if self.conn_live is None:
            return
        for sp in reversed(list(self.active_savepoints)):
            try:
                self.conn_live.execute(f"RELEASE SAVEPOINT {quote_ident(sp)};")
            except sqlite3.DatabaseError:
                pass
        self.active_savepoints.clear()
        if self.conn_live.in_transaction:
            try:
                self.conn_live.execute("COMMIT;")
            except sqlite3.DatabaseError:
                pass


def is_temporary_artifact_name(name: str) -> bool:
    """Detect staging/temporary backup objects (`tmp_*`, `_staging*`, `_work*`, `*_backup*`, `*_old*`) left in schema."""
    low = name.strip().lower()
    if low.startswith(("tmp_", "temp_", "_tmp", "_temp", "_staging", "staging_", "_work", "work_", "_target", "_naive")):
        return True
    if low.endswith(("_tmp", "_temp", "_staging", "_backup", "_bak", "_old", "_work", "_scratch")):
        return True
    return False


def _canonicalize_cell(val: Any, coerce_integral_float: bool = False) -> Tuple[str, Any]:
    if val is None:
        return ("NULL", None)
    if isinstance(val, bool):
        return ("INT", int(val))
    if isinstance(val, int):
        return ("INT", val)
    if isinstance(val, float):
        if coerce_integral_float and val.is_integer():
            return ("INT", int(val))
        return ("REAL", round(val, 6))
    if isinstance(val, bytes):
        return ("BLOB", v_hex := val.hex())
    return ("TEXT", str(val))


def canonical_relation_multiset_hash(
    conn: sqlite3.Connection,
    relation_name: str,
    *,
    coerce_integral_float: bool = False,
) -> Tuple[Optional[str], int, List[str]]:
    """Compute case-insensitive, physical-order-independent SHA-256 multiset hash over sorted columns & rows."""
    exists = conn.execute(
        "SELECT type FROM sqlite_master WHERE LOWER(name) = LOWER(?) AND type IN ('table', 'view')",
        (relation_name,),
    ).fetchone()
    if not exists:
        return None, 0, []

    actual_rel = conn.execute(
        "SELECT name FROM sqlite_master WHERE LOWER(name) = LOWER(?) AND type IN ('table', 'view') LIMIT 1",
        (relation_name,),
    ).fetchone()[0]

    cur = conn.execute(f"SELECT * FROM {quote_ident(actual_rel)} LIMIT 0")
    raw_cols = [str(d[0]) for d in (cur.description or [])]
    cur.close()
    if not raw_cols:
        return None, 0, []

    paired_cols = sorted((c.lower(), c) for c in raw_cols)
    sorted_lower_cols = [lc for lc, _ in paired_cols]
    proj = ", ".join(quote_ident(orig_c) for _, orig_c in paired_cols)
    rows = conn.execute(f"SELECT {proj} FROM {quote_ident(actual_rel)}").fetchall()

    serialized_rows: List[str] = []
    for row in rows:
        norm = [_canonicalize_cell(cell, coerce_integral_float=coerce_integral_float) for cell in row]
        serialized_rows.append(json.dumps(norm, ensure_ascii=True, separators=(",", ":")))
    serialized_rows.sort()

    h = hashlib.sha256()
    h.update(json.dumps(sorted_lower_cols, ensure_ascii=True).encode("utf-8"))
    h.update(b"\n")
    for line in serialized_rows:
        h.update(line.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest(), len(serialized_rows), sorted_lower_cols


def immutable_table_sha256(conn: sqlite3.Connection, table_name: str) -> Optional[str]:
    """Compute strict schema + index + trigger + row-multiset SHA-256 digest for immutable tables."""
    meta = conn.execute(
        "SELECT type, name, sql FROM sqlite_master "
        "WHERE LOWER(tbl_name) = LOWER(?) AND type IN ('table', 'index', 'trigger') "
        "ORDER BY type, name",
        (table_name,),
    ).fetchall()
    if not meta:
        return None
    data_hash, row_count, cols = canonical_relation_multiset_hash(conn, table_name, coerce_integral_float=False)
    if data_hash is None:
        return None
    payload = json.dumps(
        {
            "table": table_name.lower(),
            "schema_objects": [(t, n, (s or "").strip()) for t, n, s in meta],
            "columns": cols,
            "row_count": row_count,
            "data_sha256": data_hash,
        },
        sort_keys=True,
        ensure_ascii=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
