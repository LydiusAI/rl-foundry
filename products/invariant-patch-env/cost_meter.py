"""Version-independent abstract operation & loop-fuel metering (`C_ops`).

Eliminates CPython minor-version bytecode drift (3.12 vs 3.13) and exposes C-level
linear scans (`item in list`, unindexed table filters) by combining:
1. AST-injected `_cost_tick(1)` on function entries, loop bodies, and comprehensions.
2. Sticky `FuelExhaustedBaseException(BaseException)` that cannot be swallowed by
   `except Exception:` or bare `except:` (the AST rewriter prepends an explicit
   re-raise handler on every bare/BaseException `try` block).
3. Instrumented `TrackedTable` and `InMemorySQLStore` capability primitives charging
   exact abstract costs (`+1` indexed key lookup, `+N` linear table scan).
"""

from __future__ import annotations

import ast
import copy
import math
import sqlite3
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

DEFAULT_CALL_FUEL_LIMIT = 2_000_000
DEFAULT_TEST_PUBLIC_CALL_LIMIT = 80


class FuelExhaustedBaseException(BaseException):
    """Uncatchable resource-exhaustion signal inheriting directly from BaseException."""


class CostMeter:
    """Deterministic per-execution abstract operation counter with sticky tripwire."""

    __slots__ = ("limit", "ops", "tripped", "public_calls", "public_call_limit")

    def __init__(
        self,
        limit: int = DEFAULT_CALL_FUEL_LIMIT,
        public_call_limit: int = DEFAULT_TEST_PUBLIC_CALL_LIMIT,
    ) -> None:
        self.limit = max(1, int(limit))
        self.ops = 0
        self.tripped = False
        self.public_calls = 0
        self.public_call_limit = max(1, int(public_call_limit))

    def tick(self, cost: int = 1) -> None:
        if self.tripped:
            raise FuelExhaustedBaseException("ERR_FUEL_STICKY_TRIPPED")
        inc = int(cost) if cost > 0 else 1
        self.ops += inc
        if self.ops > self.limit:
            self.tripped = True
            raise FuelExhaustedBaseException(f"ERR_FUEL_LIMIT_EXCEEDED: ops={self.ops} > limit={self.limit}")

    def record_public_call(self) -> None:
        self.public_calls += 1
        if self.public_calls > self.public_call_limit:
            self.tripped = True
            raise FuelExhaustedBaseException(
                f"ERR_TEST_CALL_LIMIT_EXCEEDED: calls={self.public_calls} > {self.public_call_limit}"
            )

    def reset(self, limit: Optional[int] = None) -> None:
        if limit is not None:
            self.limit = max(1, int(limit))
        self.ops = 0
        self.tripped = False
        self.public_calls = 0


class _FuelASTTransformer(ast.NodeTransformer):
    """Injects `_cost_tick(1)` into functions/loops/comprehensions and guards bare `except`."""

    def __init__(self, tick_name: str = "__lydius_tick__", exc_name: str = "__lydius_fuel_exc__") -> None:
        super().__init__()
        self.tick_name = tick_name
        self.exc_name = exc_name

    def _make_tick_stmt(self, lineno: int = 1) -> ast.stmt:
        node = ast.Expr(
            value=ast.Call(
                func=ast.Name(id=self.tick_name, ctx=ast.Load()),
                args=[ast.Constant(value=1)],
                keywords=[],
            )
        )
        node.lineno = lineno
        node.col_offset = 0
        return node

    def _make_tick_expr(self, wrapped: ast.expr) -> ast.expr:
        # `( __lydius_tick__(1) or wrapped )` — `__lydius_tick__` returns None (falsy), evaluating `wrapped`
        return ast.BoolOp(
            op=ast.Or(),
            values=[
                ast.Call(
                    func=ast.Name(id=self.tick_name, ctx=ast.Load()),
                    args=[ast.Constant(value=1)],
                    keywords=[],
                ),
                wrapped,
            ],
        )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        self.generic_visit(node)
        tick = self._make_tick_stmt(getattr(node, "lineno", 1))
        if (
            node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            node.body.insert(1, tick)
        else:
            node.body.insert(0, tick)
        return node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AsyncFunctionDef:
        self.generic_visit(node)
        node.body.insert(0, self._make_tick_stmt(getattr(node, "lineno", 1)))
        return node

    def visit_For(self, node: ast.For) -> ast.For:
        self.generic_visit(node)
        node.body.insert(0, self._make_tick_stmt(getattr(node, "lineno", 1)))
        return node

    def visit_While(self, node: ast.While) -> ast.While:
        self.generic_visit(node)
        node.body.insert(0, self._make_tick_stmt(getattr(node, "lineno", 1)))
        return node

    def _instrument_generators(self, generators: List[ast.comprehension]) -> None:
        for gen in generators:
            tick_cond = ast.BoolOp(
                op=ast.Or(),
                values=[
                    ast.Call(
                        func=ast.Name(id=self.tick_name, ctx=ast.Load()),
                        args=[ast.Constant(value=1)],
                        keywords=[],
                    ),
                    ast.Constant(value=True),
                ],
            )
            gen.ifs.insert(0, tick_cond)

    def visit_ListComp(self, node: ast.ListComp) -> ast.ListComp:
        self.generic_visit(node)
        self._instrument_generators(node.generators)
        return node

    def visit_SetComp(self, node: ast.SetComp) -> ast.SetComp:
        self.generic_visit(node)
        self._instrument_generators(node.generators)
        return node

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> ast.GeneratorExp:
        self.generic_visit(node)
        self._instrument_generators(node.generators)
        return node

    def visit_DictComp(self, node: ast.DictComp) -> ast.DictComp:
        self.generic_visit(node)
        self._instrument_generators(node.generators)
        return node

    def visit_Try(self, node: ast.Try) -> ast.Try:
        self.generic_visit(node)
        needs_guard = False
        for handler in node.handlers:
            if handler.type is None:
                needs_guard = True
                break
            if isinstance(handler.type, ast.Name) and handler.type.id == "BaseException":
                needs_guard = True
                break
            if isinstance(handler.type, ast.Tuple):
                if any(isinstance(el, ast.Name) and el.id == "BaseException" for el in handler.type.elts):
                    needs_guard = True
                    break
        if needs_guard:
            guard = ast.ExceptHandler(
                type=ast.Name(id=self.exc_name, ctx=ast.Load()),
                name=None,
                body=[ast.Raise(exc=None, cause=None)],
            )
            node.handlers.insert(0, guard)
        return node


def compile_instrumented_module(source: str, filename: str):
    """Parse, inject deterministic fuel ticks & bare-except fuel guards, and compile."""
    tree = ast.parse(source, filename=filename)
    transformed = _FuelASTTransformer().visit(tree)
    ast.fix_missing_locations(transformed)
    return compile(transformed, filename, "exec")


class TrackedTable:
    """Deterministic in-memory keyed record table charging exact abstract operations.

    - `get(pk)`, `put(pk, record)`, `delete(pk)`, `contains(pk)` -> `+1` op (O(1) hash lookup).
    - `all_records()`, `scan_where(pred)` -> `+max(1, N)` ops (O(N) full scan).
    - `query_index(field, value)` -> `+max(1, K)` ops when field is registered as indexed,
      otherwise raises `KeyError` forcing explicit index registration or `scan_where`.
    """

    def __init__(
        self,
        meter: CostMeter,
        *,
        indexed_fields: Sequence[str] = (),
        deep_copy_on_write: bool = True,
    ) -> None:
        self._meter = meter
        self._rows: Dict[str, Dict[str, Any]] = {}
        self._indexed_fields = tuple(indexed_fields)
        self._indexes: Dict[str, Dict[Any, List[str]]] = {f: {} for f in self._indexed_fields}
        self._deep_copy = bool(deep_copy_on_write)

    def _clone(self, record: Dict[str, Any], *, force_deep: Optional[bool] = None) -> Dict[str, Any]:
        use_deep = self._deep_copy if force_deep is None else force_deep
        return copy.deepcopy(record) if use_deep else dict(record)

    def __len__(self) -> int:
        self._meter.tick(1)
        return len(self._rows)

    def contains(self, pk: str) -> bool:
        self._meter.tick(1)
        return str(pk) in self._rows

    def get(self, pk: str, *, deep: Optional[bool] = None) -> Optional[Dict[str, Any]]:
        self._meter.tick(1)
        row = self._rows.get(str(pk))
        if row is None:
            return None
        return self._clone(row, force_deep=deep)

    def put(self, pk: str, record: Dict[str, Any], *, deep: Optional[bool] = None) -> None:
        self._meter.tick(1)
        s_pk = str(pk)
        old = self._rows.get(s_pk)
        if old is not None:
            for f in self._indexed_fields:
                bucket = self._indexes[f].get(old.get(f))
                if bucket and s_pk in bucket:
                    bucket.remove(s_pk)
        stored = self._clone(record, force_deep=deep)
        self._rows[s_pk] = stored
        for f in self._indexed_fields:
            val = stored.get(f)
            self._indexes[f].setdefault(val, []).append(s_pk)

    def delete(self, pk: str) -> bool:
        self._meter.tick(1)
        s_pk = str(pk)
        old = self._rows.pop(s_pk, None)
        if old is None:
            return False
        for f in self._indexed_fields:
            bucket = self._indexes[f].get(old.get(f))
            if bucket and s_pk in bucket:
                bucket.remove(s_pk)
        return True

    def all_records(self) -> List[Dict[str, Any]]:
        self._meter.tick(max(1, len(self._rows)))
        return [self._clone(self._rows[k]) for k in sorted(self._rows.keys())]

    def scan_where(self, predicate: Callable[[Dict[str, Any]], bool]) -> List[Dict[str, Any]]:
        self._meter.tick(max(1, len(self._rows)))
        out: List[Dict[str, Any]] = []
        for k in sorted(self._rows.keys()):
            rec = self._clone(self._rows[k])
            if predicate(rec):
                out.append(rec)
        return out

    def query_index(self, field: str, value: Any) -> List[Dict[str, Any]]:
        if field not in self._indexes:
            raise KeyError(f"Field '{field}' is not indexed on TrackedTable")
        pks = list(self._indexes[field].get(value, ()))
        self._meter.tick(max(1, len(pks)))
        return [self._clone(self._rows[k]) for k in sorted(pks) if k in self._rows]

    def snapshot_dict(self, *, deep: bool = True) -> Dict[str, Dict[str, Any]]:
        self._meter.tick(max(1, len(self._rows)))
        if deep:
            return copy.deepcopy(self._rows)
        return {k: dict(v) for k, v in self._rows.items()}

    def restore_dict(self, snap: Dict[str, Dict[str, Any]], *, deep: bool = True) -> None:
        self._meter.tick(max(1, len(snap)))
        self._rows = copy.deepcopy(snap) if deep else {k: dict(v) for k, v in snap.items()}
        self._indexes = {f: {} for f in self._indexed_fields}
        for s_pk, rec in self._rows.items():
            for f in self._indexed_fields:
                self._indexes[f].setdefault(rec.get(f), []).append(s_pk)


class InMemorySQLStore:
    """Capability-confined `:memory:` SQLite adapter (raw `sqlite3` is never exposed to candidate code)."""

    _BLOCKED_ACTIONS = {
        getattr(sqlite3, "SQLITE_ATTACH", 24),
        getattr(sqlite3, "SQLITE_DETACH", 25),
    }

    def __init__(self, meter: CostMeter) -> None:
        self._meter = meter
        self._conn = sqlite3.connect(":memory:")
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA case_sensitive_like = ON")
        self._conn.set_authorizer(self._authorizer)
        self._conn.set_progress_handler(self._progress, 250)

    def _authorizer(self, action: int, arg1: Optional[str], arg2: Optional[str], dbname: Optional[str], src: Optional[str]) -> int:
        if action in self._BLOCKED_ACTIONS:
            return sqlite3.SQLITE_DENY
        if action == getattr(sqlite3, "SQLITE_PRAGMA", 19):
            low = (arg1 or "").lower()
            if low in ("writable_schema", "trusted_schema", "temp_store_directory"):
                return sqlite3.SQLITE_DENY
        if action == getattr(sqlite3, "SQLITE_FUNCTION", 31):
            if (arg2 or "").lower() in ("load_extension", "randomblob", "zeroblob"):
                return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    def _progress(self) -> int:
        # Deterministically bill 25 abstract ops per 250 SQLite VM ticks
        try:
            self._meter.tick(25)
            return 0
        except FuelExhaustedBaseException:
            return 1

    def execute(self, sql: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
        self._meter.tick(2)
        try:
            cur = self._conn.execute(sql, tuple(params))
            rows = cur.fetchall()
        except sqlite3.OperationalError as exc:
            if self._meter.tripped or "interrupted" in str(exc).lower():
                self._meter.tripped = True
                raise FuelExhaustedBaseException("ERR_SQL_FUEL_LIMIT_EXCEEDED") from None
            raise
        if rows:
            self._meter.tick(len(rows))
            return [dict(r) for r in rows]
        return []

    def executescript_ddl(self, ddl_statements: Sequence[str]) -> None:
        for stmt in ddl_statements:
            s = stmt.strip()
            if s:
                self.execute(s)

    def begin(self) -> None:
        self.execute("SAVEPOINT app_tx")

    def commit(self) -> None:
        self.execute("RELEASE SAVEPOINT app_tx")

    def rollback(self) -> None:
        self.execute("ROLLBACK TO SAVEPOINT app_tx")
        self.execute("RELEASE SAVEPOINT app_tx")

    def close(self) -> None:
        self._conn.close()


def estimate_scaling_exponent(sizes: Sequence[int], costs: Sequence[int]) -> float:
    """Compute median empirical log2 doubling exponent across sorted `(size, cost)` pairs."""
    paired = sorted((int(n), max(1, int(c))) for n, c in zip(sizes, costs) if int(n) > 0)
    if len(paired) < 2:
        return 1.0
    slopes: List[float] = []
    for i in range(len(paired) - 1):
        n1, c1 = paired[i]
        n2, c2 = paired[i + 1]
        if n2 > n1:
            slopes.append(math.log(c2 / c1) / math.log(n2 / n1))
    if not slopes:
        return 1.0
    slopes.sort()
    mid = len(slopes) // 2
    if len(slopes) % 2 == 1:
        return round(slopes[mid], 4)
    return round(0.5 * (slopes[mid - 1] + slopes[mid]), 4)
