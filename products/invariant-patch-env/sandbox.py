"""OS-Isolated Disposable One-Shot Worker Sandbox (`sandbox.py`).

Implements the post-audit v1.1-hardened execution architecture:
1. Pre-warmed pool of ONE-SHOT `python -I -S -X utf8` worker subprocesses: each worker
   executes at most ONE request and exits immediately (`os._exit(0)`), eliminating all
   cross-run / cross-mutant interpreter state contamination (`unittest._n`, `sys.modules`,
   `decimal` contexts, or global caches).
2. Dedicated HMAC-authenticated binary framing over raw fd 1 while `sys.stdout` and
   `sys.stderr` are redirected at startup to bounded 32 KB `io.StringIO` buffers,
   making `print('{"status":"pass"}')` protocol-injection impossible.
3. Read-only `_SafeModuleProxy` around allowlisted stdlib modules that strips `.sys`,
   `.os`, `.__loader__`, `.__spec__`, and `.__builtins__` (`dataclasses.sys` escape blocked),
   paired with restricted `__builtins__` and `pkg/*` isolation from `unittest`.
4. OS-level resource containment:
   - Windows: Win32 Job Object (`JOB_OBJECT_LIMIT_PROCESS_MEMORY`, `ACTIVE_PROCESS = 1`,
     `KILL_ON_JOB_CLOSE`) via `ctypes`.
   - Linux / Colab: `RLIMIT_AS`, `RLIMIT_CPU`, `RLIMIT_FSIZE = 0`, `RLIMIT_NPROC = 0`.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import hashlib
import hmac
import json
import os
from pathlib import Path
import queue
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

FRAME_MAGIC = b"\x00LYDIUS_IPC_V1\x00"
MAX_IPC_RESPONSE_BYTES = 524_288

# Self-contained worker bootstrap executed under `python -I -S -X utf8 -c ...`
_WORKER_BOOTSTRAP = r'''
import builtins
import hashlib
import hmac
import io
import json
import os
import sys
import types

# 1. Immediately detach raw stdout/stderr file descriptors from Python's sys.stdout/stderr
_RAW_OUT_FD = os.dup(1)
_NULL_FD = os.open(os.devnull, os.O_WRONLY)
os.dup2(_NULL_FD, 1)
os.close(_NULL_FD)
if os.name == "nt":
    import msvcrt
    msvcrt.setmode(0, os.O_BINARY)
    msvcrt.setmode(_RAW_OUT_FD, os.O_BINARY)

class _BoundedStringIO(io.StringIO):
    def __init__(self, cap=32768):
        super().__init__()
        self._cap = cap
        self._len = 0
    def write(self, s):
        if not isinstance(s, str):
            s = str(s)
        rem = self._cap - self._len
        if rem <= 0:
            return 0
        chunk = s[:rem]
        self._len += len(chunk)
        return super().write(chunk)

_CAPTURED_STDOUT = _BoundedStringIO(32768)
_CAPTURED_STDERR = _BoundedStringIO(32768)
sys.stdout = _CAPTURED_STDOUT
sys.stderr = _CAPTURED_STDERR

# 2. Apply POSIX RLIMIT containment when running on Linux/Colab
if os.name == "posix":
    try:
        import resource
        # Zero disk file creation inside disposable worker
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (6, 6))
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
        except Exception:
            pass
        try:
            resource.setrlimit(resource.RLIMIT_AS, (384 * 1024 * 1024, 384 * 1024 * 1024))
        except Exception:
            pass
    except Exception:
        pass

def _read_exact(fd, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = os.read(fd, n - len(buf))
        if not chunk:
            break
        buf.extend(chunk)
    return bytes(buf)

def _send_frame(nonce_bytes, payload_obj):
    raw = json.dumps(payload_obj, sort_keys=True, ensure_ascii=True).encode("utf-8")
    mac = hmac.new(nonce_bytes, raw, hashlib.sha256).hexdigest().encode("ascii")
    header = b"\x00LYDIUS_IPC_V1\x00" + mac + b":" + str(len(raw)).encode("ascii") + b":"
    out = header + raw
    mv = memoryview(out)
    sent = 0
    while sent < len(out):
        sent += os.write(_RAW_OUT_FD, mv[sent:])

def _main():
    # Read 8-byte decimal length header + payload from fd 0
    hdr = _read_exact(0, 10)
    if len(hdr) < 10:
        os._exit(2)
    plen = int(hdr.decode("ascii").strip())
    req_bytes = _read_exact(0, plen)
    req = json.loads(req_bytes.decode("utf-8"))

    pkg_root = req["product_dir"]
    if pkg_root not in sys.path:
        sys.path.insert(0, pkg_root)

    import cost_meter
    nonce = req["nonce"].encode("ascii")
    mode = req["mode"]
    vfs = req["vfs"]
    fuel_limit = int(req.get("fuel_limit", 2000000))
    test_call_limit = int(req.get("test_call_limit", 80))

    meter = cost_meter.CostMeter(limit=fuel_limit, public_call_limit=test_call_limit)

    # Build closure-confined read-only stdlib module proxies (no `_mod` attribute on proxy!)
    _BLOCKED_MOD_ATTRS = frozenset({
        "sys", "os", "io", "subprocess", "builtins", "importlib", "inspect", "ctypes",
        "__builtins__", "__loader__", "__spec__", "__file__", "__cached__", "__path__",
        "__dict__", "__class__", "__mro__", "__bases__", "__getattribute__", "_mod",
    })

    def _make_safe_module_proxy(mod, name, allow_attrs=None):
        _m_ref = mod
        _n_ref = name
        _allow = frozenset(allow_attrs) if allow_attrs is not None else None
        class _SafeModuleProxy:
            __slots__ = ()
            def __getattr__(self, item):
                if _allow is not None and item not in _allow:
                    raise AttributeError(f"module '{_n_ref}' has no attribute '{item}'")
                if item in _BLOCKED_MOD_ATTRS or (item.startswith("__") and item not in ("__name__", "__doc__")):
                    raise AttributeError(f"module '{_n_ref}' has no attribute '{item}'")
                val = builtins.getattr(_m_ref, item)
                if isinstance(val, types.ModuleType):
                    raise AttributeError(f"nested module access '{item}' is disallowed")
                return val
            def __setattr__(self, k, v):
                raise TypeError("stdlib module proxy is immutable")
            def __delattr__(self, k):
                raise TypeError("stdlib module proxy is immutable")
        return _SafeModuleProxy()

    _ALLOWED_PKG = {
        "abc", "bisect", "collections", "copy", "dataclasses", "datetime", "decimal",
        "enum", "fractions", "functools", "hashlib", "heapq", "hmac", "itertools",
        "json", "math", "re", "typing",
    }
    _PROXY_CACHE = {}
    for _mname in _ALLOWED_PKG:
        _real = __import__(_mname)
        if _mname == "collections":
            import collections.abc as _cabc
            _PROXY_CACHE["collections.abc"] = _make_safe_module_proxy(_cabc, "collections.abc")
        _PROXY_CACHE[_mname] = _make_safe_module_proxy(_real, _mname)

    import unittest as _real_ut
    _UNITTEST_PROXY = _make_safe_module_proxy(
        _real_ut,
        "unittest",
        allow_attrs=("TestCase", "TestSuite", "TestLoader", "TextTestRunner", "main", "skip", "skipIf", "skipUnless", "expectedFailure"),
    )

    # Expose `:memory:`-only sqlite3 proxy (blocks all disk database paths!)
    import sqlite3 as _real_sq
    class _MemoryOnlySqliteProxy:
        Connection = _real_sq.Connection
        Error = _real_sq.Error
        IntegrityError = _real_sq.IntegrityError
        OperationalError = _real_sq.OperationalError
        @staticmethod
        def connect(database=":memory:", **kw):
            if database != ":memory:":
                raise PermissionError("Sandbox permits only ':memory:' SQLite connections")
            kw.pop("uri", None)
            return _real_sq.connect(":memory:", **kw)
    _PROXY_CACHE["sqlite3"] = _MemoryOnlySqliteProxy()

    _VFS_MODULES = {}
    _LOADING = set()

    _SAFE_BUILTINS_BASE = {
        k: getattr(builtins, k)
        for k in (
            "abs", "all", "any", "ascii", "bin", "bool", "bytearray", "bytes", "callable",
            "chr", "classmethod", "complex", "dict", "divmod", "enumerate", "filter", "float",
            "format", "frozenset", " getattr".strip(), "hasattr", "hash", "hex", "id", "int",
            "isinstance", "issubclass", "iter", "len", "list", "map", "max", "min", "next",
            "object", "oct", "ord", "pow", "print", "property", "range", "repr", "reversed",
            "round", "set", "setattr", "slice", "sorted", "staticmethod", "str", "sum",
            "super", "tuple", "type", "zip",
            "BaseException", "Exception", "ArithmeticError", "AssertionError", "AttributeError",
            "BufferError", "EOFError", "IndexError", "KeyError", "LookupError", "NotImplementedError",
            "OverflowError", "RuntimeError", "StopIteration", "TypeError", "ValueError",
            "ZeroDivisionError", "__build_class__",
        )
        if hasattr(builtins, k)
    }

    _BLOCKED_DUNDERS = frozenset({
        "__builtins__", "__globals__", "__subclasses__", "__code__", "__closure__",
        "__loader__", "__spec__", "__dict__", "__class__", "__mro__", "__bases__",
        "__getattribute__", "__self__", "__func__", "_mod", "_meter", "_conn",
        "f_back", "f_builtins", "f_globals", "f_locals",
        "gi_frame", "gi_code", "cr_frame", "ag_frame", "tb_frame", "__traceback__",
    })

    def _opaque_tick(cost=1):
        meter.tick(cost)

    def _metered_iter(it):
        for item in it:
            meter.tick(1)
            yield item

    def _m_sorted(iterable, /, *, key=None, reverse=False):
        return builtins.sorted(_metered_iter(iterable), key=key, reverse=reverse)
    def _m_filter(fn, iterable):
        return builtins.filter(fn, _metered_iter(iterable))
    def _m_map(fn, *iterables):
        return builtins.map(fn, *(_metered_iter(it) for it in iterables))
    def _m_sum(iterable, start=0):
        return builtins.sum(_metered_iter(iterable), start)
    def _m_any(iterable):
        return builtins.any(_metered_iter(iterable))
    def _m_all(iterable):
        return builtins.all(_metered_iter(iterable))

    _SAFE_BUILTINS_BASE["sorted"] = _m_sorted
    _SAFE_BUILTINS_BASE["filter"] = _m_filter
    _SAFE_BUILTINS_BASE["map"] = _m_map
    _SAFE_BUILTINS_BASE["sum"] = _m_sum
    _SAFE_BUILTINS_BASE["any"] = _m_any
    _SAFE_BUILTINS_BASE["all"] = _m_all

    def _safe_getattr(obj, name, *default):
        if isinstance(name, str) and name in _BLOCKED_DUNDERS:
            raise AttributeError(f"access to '{name}' is blocked by sandbox policy")
        return builtins.getattr(obj, name, *default)

    def _safe_setattr(obj, name, val):
        if isinstance(name, str) and name in _BLOCKED_DUNDERS:
            raise AttributeError(f"mutation of '{name}' is blocked by sandbox policy")
        return builtins.setattr(obj, name, val)

    _SAFE_BUILTINS_BASE["getattr"] = _safe_getattr
    _SAFE_BUILTINS_BASE["setattr"] = _safe_setattr

    # Capability runtime module `pkg._runtime` providing TrackedTable & InMemorySQLStore via opaque closures
    _rt_mod = types.ModuleType("pkg._runtime")
    def _mk_table(indexed_fields=(), deep_copy_on_write=True):
        return cost_meter.TrackedTable(meter, indexed_fields=indexed_fields, deep_copy_on_write=deep_copy_on_write)
    def _mk_sql():
        return cost_meter.InMemorySQLStore(meter)
    _rt_mod.make_table = _mk_table
    _rt_mod.make_sql_store = _mk_sql
    _rt_mod.tick = _opaque_tick
    _VFS_MODULES["pkg._runtime"] = _rt_mod
    sys.modules["pkg._runtime"] = _rt_mod

    def _load_vfs_module(mod_name, allow_unittest=False):
        if mod_name in _VFS_MODULES:
            return _VFS_MODULES[mod_name]
        if mod_name in ("pkg", "tests"):
            pkg_mod = types.ModuleType(mod_name)
            pkg_mod.__path__ = [mod_name]
            _VFS_MODULES[mod_name] = pkg_mod
            sys.modules[mod_name] = pkg_mod
            init_rel = f"{mod_name}/__init__.py"
            if init_rel in vfs and vfs[init_rel].strip():
                _exec_vfs_source(pkg_mod, init_rel, vfs[init_rel], allow_unittest=allow_unittest)
            return pkg_mod
        rel_path = mod_name.replace(".", "/") + ".py"
        if rel_path not in vfs:
            raise ImportError(f"No virtual module named '{mod_name}'")
        if mod_name in _LOADING:
            return _VFS_MODULES[mod_name]
        if "." in mod_name:
            parent_name = mod_name.rsplit(".", 1)[0]
            parent_mod = _load_vfs_module(parent_name, allow_unittest=allow_unittest)
        else:
            parent_mod = None
        mod = types.ModuleType(mod_name)
        mod.__package__ = mod_name.rsplit(".", 1)[0] if "." in mod_name else mod_name
        _VFS_MODULES[mod_name] = mod
        sys.modules[mod_name] = mod
        _LOADING.add(mod_name)
        try:
            _exec_vfs_source(mod, rel_path, vfs[rel_path], allow_unittest=allow_unittest)
            if parent_mod is not None:
                builtins.setattr(parent_mod, mod_name.rsplit(".", 1)[1], mod)
        finally:
            _LOADING.discard(mod_name)
        return mod

    def _make_import(allow_unittest):
        def _restricted_import(name, globals=None, locals=None, fromlist=(), level=0):
            target = name
            if level and level > 0 and globals:
                pkg = globals.get("__package__") or ""
                parts = pkg.split(".") if pkg else []
                if level > 1:
                    parts = parts[: max(0, len(parts) - (level - 1))]
                target = ".".join([p for p in parts + ([name] if name else []) if p])
            if target == "pkg" or target.startswith("pkg."):
                mod = _load_vfs_module(target, allow_unittest=False)
                if fromlist:
                    for item in fromlist:
                        if item == "*":
                            continue
                        sub = f"{target}.{item}"
                        if sub == "pkg._runtime" or (sub.replace(".", "/") + ".py") in vfs:
                            _load_vfs_module(sub, allow_unittest=False)
                    return mod
                return _VFS_MODULES.get("pkg", mod)
            if target.startswith("tests.") or target == "tests":
                if not allow_unittest:
                    raise ImportError("pkg modules cannot import tests")
                mod = _load_vfs_module(target, allow_unittest=True)
                return mod if fromlist else _VFS_MODULES.get("tests", mod)
            if allow_unittest and (target == "unittest" or target.startswith("unittest.")):
                return _UNITTEST_PROXY
            if target in _PROXY_CACHE:
                return _PROXY_CACHE[target]
            top = target.split(".")[0]
            if top in _PROXY_CACHE and not fromlist:
                return _PROXY_CACHE[top]
            raise ImportError(f"Import of '{target}' is blocked by sandbox policy")
        return _restricted_import

    def _exec_vfs_source(mod, rel_path, src, allow_unittest=False):
        bdict = dict(_SAFE_BUILTINS_BASE)
        bdict["__import__"] = _make_import(allow_unittest)
        mod.__dict__["__builtins__"] = bdict
        mod.__dict__["__name__"] = mod.__name__
        mod.__dict__["__lydius_tick__"] = _opaque_tick
        mod.__dict__["__lydius_fuel_exc__"] = cost_meter.FuelExhaustedBaseException
        code_obj = cost_meter.compile_instrumented_module(src, rel_path)
        exec(code_obj, mod.__dict__)

    def _canonicalize(val):
        if val is None or isinstance(val, (bool, int, str)):
            return val
        if isinstance(val, float):
            if val != val or val in (float("inf"), float("-inf")):
                return str(val)
            return round(val, 8)
        if hasattr(val, "value") and hasattr(val.__class__, "__bases__") and any(
            b.__name__ == "Enum" for b in val.__class__.__mro__
        ):
            return val.value
        if hasattr(val, "__dataclass_fields__"):
            return {
                k: _canonicalize(builtins.getattr(val, k))
                for k in sorted(val.__dataclass_fields__.keys())
            }
        if isinstance(val, dict):
            return {str(k): _canonicalize(v) for k, v in sorted(val.items(), key=lambda kv: str(kv[0]))}
        if isinstance(val, (list, tuple)):
            return [_canonicalize(x) for x in val]
        if isinstance(val, (set, frozenset)):
            items = [_canonicalize(x) for x in val]
            return sorted(items, key=lambda x: json.dumps(x, sort_keys=True))
        return repr(val)

    def _wrap_public_entrypoints_for_test_counting(api_mod):
        for attr in list(api_mod.__dict__.keys()):
            if attr.startswith("_"):
                continue
            obj = api_mod.__dict__[attr]
            if callable(obj) and isinstance(obj, types.FunctionType):
                def _make_wrapped(fn):
                    def _wrapped(*a, **kw):
                        meter.record_public_call()
                        return fn(*a, **kw)
                    _wrapped.__name__ = fn.__name__
                    return _wrapped
                api_mod.__dict__[attr] = _make_wrapped(obj)
            elif isinstance(obj, type):
                for mname, mval in list(obj.__dict__.items()):
                    if mname.startswith("_") and mname != "__init__":
                        continue
                    if isinstance(mval, types.FunctionType):
                        def _make_mwrap(fn):
                            def _mwrapped(*a, **kw):
                                meter.record_public_call()
                                return fn(*a, **kw)
                            _mwrapped.__name__ = fn.__name__
                            return _mwrapped
                        type.__setattr__(obj, mname, _make_mwrap(mval))

    try:
        if mode == "unittest":
            import unittest
            test_files = req["test_files"]
            api_mod = _load_vfs_module(req.get("entry_module", "pkg.api"), allow_unittest=False)
            if req.get("count_public_calls", False):
                _wrap_public_entrypoints_for_test_counting(api_mod)

            suite = unittest.TestSuite()
            loader = unittest.TestLoader()
            for tf in test_files:
                tmod_name = tf[:-3].replace("/", ".")
                tmod = _load_vfs_module(tmod_name, allow_unittest=True)
                suite.addTests(loader.loadTestsFromModule(tmod))

            total_discovered = suite.countTestCases()
            stream = _BoundedStringIO(16384)
            runner = unittest.TextTestRunner(stream=stream, verbosity=1)
            res = runner.run(suite)

            failure_kinds = []
            for _, tb_str in res.failures:
                failure_kinds.append("AssertionError")
            for _, tb_str in res.errors:
                first_exc = tb_str.strip().splitlines()[-1] if tb_str.strip() else "Error"
                failure_kinds.append(first_exc.split(":", 1)[0].strip())

            _send_frame(nonce, {
                "ok": True,
                "fuel_tripped": meter.tripped,
                "ops_used": meter.ops,
                "public_calls": meter.public_calls,
                "discovered": total_discovered,
                "tests_run": res.testsRun,
                "failures": len(res.failures),
                "errors": len(res.errors),
                "skipped": len(res.skipped),
                "expected_failures": len(getattr(res, "expectedFailures", ())),
                "unexpected_successes": len(getattr(res, "unexpectedSuccesses", ())),
                "passed": (
                    not meter.tripped
                    and total_discovered > 0
                    and res.testsRun == total_discovered
                    and len(res.failures) == 0
                    and len(res.errors) == 0
                    and len(res.skipped) == 0
                    and len(getattr(res, "expectedFailures", ())) == 0
                ),
                "failure_kinds": failure_kinds,
                "output": (stream.getvalue() + "\n" + _CAPTURED_STDOUT.getvalue()).strip()[:6000],
            })
        elif mode == "scenarios":
            cfg_mod = _load_vfs_module("pkg.config_abi", allow_unittest=False)
            api_mod = _load_vfs_module(req.get("entry_module", "pkg.api"), allow_unittest=False)
            ConfigCls = getattr(cfg_mod, "Config")
            factory_name = req.get("factory_name", "create_service")
            factory_fn = getattr(api_mod, factory_name)

            scenario_results = []
            any_fuel_tripped = False
            for sc in req["scenarios"]:
                if meter.tripped:
                    any_fuel_tripped = True
                meter.reset(limit=int(sc.get("fuel_limit", fuel_limit)))
                # Support multiple coexisting service instances within a single scenario (`instance_configs`)
                inst_cfgs = sc.get("instance_configs")
                instances = {}
                if inst_cfgs:
                    for inst_id, cdict in sorted(inst_cfgs.items()):
                        instances[inst_id] = factory_fn(ConfigCls(**cdict))
                else:
                    cdict = sc.get("config") or {}
                    instances["default"] = factory_fn(ConfigCls(**cdict))

                step_obs = []
                for step in sc["steps"]:
                    inst_key = step.get("instance", "default")
                    svc = instances[inst_key]
                    method_name = step["method"]
                    kwargs = step.get("kwargs") or {}
                    args = step.get("args") or []
                    try:
                        fn = getattr(svc, method_name)
                        ret = fn(*args, **kwargs)
                        step_obs.append({
                            "status": "ok",
                            "return": _canonicalize(ret),
                            "error_code": None,
                        })
                    except cost_meter.FuelExhaustedBaseException:
                        raise
                    except Exception as exc:
                        err_code = getattr(exc, "error_code", None)
                        if err_code is not None and hasattr(err_code, "value"):
                            err_code = err_code.value
                        step_obs.append({
                            "status": "error",
                            "return": None,
                            "error_code": str(err_code) if err_code is not None else exc.__class__.__name__,
                        })

                final_states = {}
                for inst_id, svc in sorted(instances.items()):
                    if hasattr(svc, "export_public_state"):
                        final_states[inst_id] = _canonicalize(svc.export_public_state())

                if meter.tripped:
                    any_fuel_tripped = True
                scenario_results.append({
                    "id": sc.get("id", ""),
                    "steps": step_obs,
                    "final_state": final_states,
                    "ops_used": meter.ops,
                    "fuel_tripped": meter.tripped,
                })

            _send_frame(nonce, {
                "ok": True,
                "fuel_tripped": any_fuel_tripped or meter.tripped,
                "scenarios": scenario_results,
                "stdout": _CAPTURED_STDOUT.getvalue()[:2000],
            })
        else:
            _send_frame(nonce, {"ok": False, "error_kind": "UnknownMode", "error": mode})
    except cost_meter.FuelExhaustedBaseException as fexc:
        _send_frame(nonce, {
            "ok": False,
            "fuel_tripped": True,
            "ops_used": meter.ops,
            "public_calls": meter.public_calls,
            "error_kind": "FuelExhausted",
            "error": str(fexc),
        })
    except BaseException as exc:
        _send_frame(nonce, {
            "ok": False,
            "fuel_tripped": meter.tripped,
            "ops_used": meter.ops,
            "public_calls": meter.public_calls,
            "error_kind": exc.__class__.__name__,
            "error": str(exc)[:1500],
        })
    os._exit(0)

_main()
'''


def _apply_windows_job_limits(proc_handle_int: int, memory_limit_mb: int = 128) -> bool:
    """Attach child process handle to a restricted Win32 Job Object (memory + 1-process + kill-on-close).

    Returns the open job handle (or 0 if host already forbids nested job limits).
    """
    if os.name != "nt":
        return 0
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        CreateJobObjectW = kernel32.CreateJobObjectW
        CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
        CreateJobObjectW.restype = wintypes.HANDLE

        SetInformationJobObject = kernel32.SetInformationJobObject
        SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
        SetInformationJobObject.restype = wintypes.BOOL

        AssignProcessToJobObject = kernel32.AssignProcessToJobObject
        AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        AssignProcessToJobObject.restype = wintypes.BOOL

        CloseHandle = kernel32.CloseHandle
        CloseHandle.argtypes = [wintypes.HANDLE]
        CloseHandle.restype = wintypes.BOOL

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_ulonglong),
                ("WriteOperationCount", ctypes.c_ulonglong),
                ("OtherOperationCount", ctypes.c_ulonglong),
                ("ReadTransferCount", ctypes.c_ulonglong),
                ("WriteTransferCount", ctypes.c_ulonglong),
                ("OtherTransferCount", ctypes.c_ulonglong),
            ]

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x00000008
        JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
        JobObjectExtendedLimitInformation = 9

        h_job = CreateJobObjectW(None, None)
        if not h_job:
            return 0

        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = (
            JOB_OBJECT_LIMIT_ACTIVE_PROCESS
            | JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        )
        info.BasicLimitInformation.ActiveProcessLimit = 1
        info.ProcessMemoryLimit = int(memory_limit_mb) * 1024 * 1024

        ok_set = SetInformationJobObject(
            h_job,
            JobObjectExtendedLimitInformation,
            ctypes.byref(info),
            ctypes.sizeof(info),
        )
        if not ok_set:
            CloseHandle(h_job)
            return 0

        ok_assign = AssignProcessToJobObject(h_job, wintypes.HANDLE(proc_handle_int))
        if not ok_assign:
            CloseHandle(h_job)
            return 0
        return int(h_job)
    except Exception:
        return 0


def _close_windows_handle(h: int) -> None:
    if os.name == "nt" and h:
        try:
            ctypes.WinDLL("kernel32").CloseHandle(wintypes.HANDLE(h))
        except Exception:
            pass


def _sanitized_worker_env() -> Dict[str, str]:
    clean: Dict[str, str] = {
        "PYTHONHASHSEED": "0",
        "PYTHONIOENCODING": "utf-8",
        "LC_ALL": "C",
        "TZ": "UTC",
    }
    if os.name == "nt":
        for k in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP"):
            if os.environ.get(k):
                clean[k] = os.environ[k]
    else:
        for k in ("PATH", "TMPDIR", "HOME"):
            if os.environ.get(k):
                clean[k] = os.environ[k]
    return clean


class DisposableWorkerSandbox:
    """Pre-warmed pool of one-shot OS-isolated Python workers (`-I -S -X utf8`)."""

    def __init__(
        self,
        *,
        pool_size: int = 2,
        wall_timeout_s: float = 10.0,
        max_infra_retries: int = 2,
    ) -> None:
        self._product_dir = str(Path(__file__).resolve().parent)
        self._pool_size = max(1, int(pool_size))
        self._wall_timeout_s = float(wall_timeout_s)
        self._max_infra_retries = max(0, int(max_infra_retries))
        self._work_dir = tempfile.TemporaryDirectory(
            prefix="lydius_oneshot_sbx_",
            ignore_cleanup_errors=True,
        )
        self._env = _sanitized_worker_env()
        self._idle_q: "queue.Queue[Tuple[subprocess.Popen, int]]" = queue.Queue()
        self._closed = False
        self._lock = threading.Lock()
        self._replenish_async(self._pool_size)

    def _spawn_one(self) -> Tuple[subprocess.Popen, int]:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        proc = subprocess.Popen(
            [sys.executable, "-I", "-S", "-X", "utf8", "-c", _WORKER_BOOTSTRAP],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=self._work_dir.name,
            env=self._env,
            creationflags=creationflags,
        )
        job_h = 0
        if os.name == "nt" and hasattr(proc, "_handle"):
            job_h = _apply_windows_job_limits(int(proc._handle), memory_limit_mb=160)
        return proc, job_h

    def _replenish_async(self, count: int) -> None:
        def _worker_spawner() -> None:
            for _ in range(count):
                if self._closed:
                    return
                try:
                    item = self._spawn_one()
                    if self._closed:
                        self._kill_item(item)
                        return
                    self._idle_q.put(item)
                except Exception:
                    return

        t = threading.Thread(target=_worker_spawner, daemon=True)
        t.start()

    def _acquire_worker(self) -> List[Any]:
        while not self._closed:
            try:
                proc, job_h = self._idle_q.get(timeout=0.02)
            except queue.Empty:
                if self._idle_q.qsize() < self._pool_size:
                    self._replenish_async(1)
                p, j = self._spawn_one()
                return [p, j]
            if proc.poll() is None:
                if self._idle_q.qsize() < self._pool_size:
                    self._replenish_async(1)
                return [proc, job_h]
            _close_windows_handle(job_h)
        p, j = self._spawn_one()
        return [p, j]

    @staticmethod
    def _kill_item(item: Any) -> None:
        proc = item[0]
        job_h = item[1]
        if isinstance(item, list):
            item[1] = 0
        try:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=0.5)
        except Exception:
            pass
        for pipe in (proc.stdin, proc.stdout):
            if pipe is not None:
                try:
                    pipe.close()
                except Exception:
                    pass
        if job_h:
            _close_windows_handle(job_h)

    def _execute_once(self, request_body: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], str]:
        nonce = secrets.token_hex(16)
        payload = dict(request_body)
        payload["nonce"] = nonce
        payload["product_dir"] = self._product_dir
        raw_req = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        framed_in = f"{len(raw_req):010d}".encode("ascii") + raw_req

        item = self._acquire_worker()
        proc = item[0]
        try:
            out_bytes, _ = proc.communicate(input=framed_in, timeout=self._wall_timeout_s)
        except subprocess.TimeoutExpired:
            return None, "wall_timeout"
        except Exception as exc:
            return None, f"ipc_error:{exc}"
        finally:
            self._kill_item(item)

        if not out_bytes or len(out_bytes) > MAX_IPC_RESPONSE_BYTES:
            return None, "invalid_frame_size"

        idx = out_bytes.find(FRAME_MAGIC)
        if idx == -1:
            return None, "missing_frame_magic"

        cursor = idx + len(FRAME_MAGIC)
        colon1 = out_bytes.find(b":", cursor)
        if colon1 == -1:
            return None, "corrupt_frame_mac"
        colon2 = out_bytes.find(b":", colon1 + 1)
        if colon2 == -1:
            return None, "corrupt_frame_len"

        recv_mac = out_bytes[cursor:colon1].decode("ascii", errors="replace")
        try:
            body_len = int(out_bytes[colon1 + 1 : colon2].decode("ascii"))
        except ValueError:
            return None, "corrupt_frame_len_int"

        body = out_bytes[colon2 + 1 : colon2 + 1 + body_len]
        if len(body) != body_len:
            return None, "truncated_frame_body"

        expected_mac = hmac.new(nonce.encode("ascii"), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(recv_mac, expected_mac):
            return None, "hmac_mismatch"

        try:
            parsed = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            return None, "invalid_json_body"

        return parsed, "ok"

    def execute_request(self, request_body: Dict[str, Any]) -> Dict[str, Any]:
        """Run one isolated request in a fresh disposable worker with infra-retry separation."""
        last_reason = "unknown"
        for attempt in range(self._max_infra_retries + 1):
            parsed, status = self._execute_once(request_body)
            if parsed is not None:
                parsed["infra_ok"] = True
                parsed["infra_attempts"] = attempt + 1
                return parsed
            last_reason = status
            # Note: C-level CPU/memory bombs deterministically time out on every retry;
            # host jitter recovers on retry 2.
            time.sleep(0.01)
        # Deterministic repeated wall-clock timeout across all retries is a candidate resource bomb
        # (non-solve / fuel failure), NOT a host infrastructure flake (`Fable P1-3`)!
        is_candidate_timeout = (last_reason == "wall_timeout")
        return {
            "ok": False,
            "infra_ok": is_candidate_timeout,
            "fuel_tripped": is_candidate_timeout,
            "error_kind": "CandidateHardTimeout" if is_candidate_timeout else "InfraError",
            "error": last_reason,
            "infra_attempts": self._max_infra_retries + 1,
        }

    def run_unittests(
        self,
        vfs: Dict[str, str],
        test_files: List[str],
        *,
        entry_module: str = "pkg.api",
        fuel_limit: int = 1_800_000,
        test_call_limit: int = 400,
        count_public_calls: bool = False,
    ) -> Dict[str, Any]:
        return self.execute_request(
            {
                "mode": "unittest",
                "vfs": vfs,
                "test_files": list(test_files),
                "entry_module": entry_module,
                "fuel_limit": int(fuel_limit),
                "test_call_limit": int(test_call_limit),
                "count_public_calls": bool(count_public_calls),
            }
        )

    def run_scenarios(
        self,
        vfs: Dict[str, str],
        scenarios: List[Dict[str, Any]],
        *,
        entry_module: str = "pkg.api",
        factory_name: str = "create_service",
        fuel_limit: int = 1_800_000,
    ) -> Dict[str, Any]:
        return self.execute_request(
            {
                "mode": "scenarios",
                "vfs": vfs,
                "scenarios": scenarios,
                "entry_module": entry_module,
                "factory_name": factory_name,
                "fuel_limit": int(fuel_limit),
            }
        )

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass

    def close(self) -> None:
        self._closed = True
        while True:
            try:
                item = self._idle_q.get_nowait()
                self._kill_item(item)
            except queue.Empty:
                break
        try:
            self._work_dir.cleanup()
        except Exception:
            pass


def runtime_fingerprint() -> Dict[str, str]:
    """Return canonical runtime metadata recorded in eval manifests."""
    import platform
    import sqlite3 as _sq

    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform_system": platform.system(),
        "platform_machine": platform.machine(),
        "sqlite_version": _sq.sqlite_version,
        "cost_model": "lydius_abstract_c_ops_v1",
    }
