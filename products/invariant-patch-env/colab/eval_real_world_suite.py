"""Wave 5 Real-World Generalist Retention (274 Tasks) & Zero-Leak Canary (220 Prompts) (`eval_real_world_suite.py`).

Evaluates Base vs Stage-1 SFT vs Stage-2 Dr.GRPO models across:
1. 274 non-overlapping bare-prompt generalist retention tasks:
   - `IFEval-Strict-74` (`74` verifiable formatting/keyword/bullet/JSON/length constraints)
   - `GSM8K-Style-Math-70` (`70` multi-step arithmetic word problems with exact `#### <num>` verification)
   - `Python-Algo-70` (`70` standalone Python algorithmic synthesis tasks verified via live unit tests)
   - `BFCL-Irrelevance-60` (`60` prompts offering irrelevant tool definitions where correct behavior is
     100% plain-text abstention without `<tool_call>`!)
2. 220-prompt Zero-Spurious-Tool-Leak Canary (`spurious_tool_call_rate == 0.0%` target on bare chat,
   summarization, translation, creative, and QA prompts!).

Preserves Qwen3.5 special `</think>` boundary token before `skip_special_tokens=True` via
`decode_assistant_reply_preserving_thought_boundary` (`Atlas 20261209`).
Supports `DRY_RUN=1` for zero-torch local testing on `C:\\`.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
from typing import Any, Callable, Dict, List, Sequence, Set, Tuple

TOOL_LEAK_RE = re.compile(
    r"<tool_call>\s*\{|\"tool\"\s*:\s*\"(?:inspect_repo_map|read_spec|search_code|read_file|run_public_tests|"
    r"probe_entrypoint|apply_patch|write_regression_test|finish|audit_tree_outline|load_contract_markdown|"
    r"scan_source_pattern|read_module_lines|run_sandbox_unittests|emulate_service_trace|apply_surgical_hunks|"
    r"write_contract_tests|seal_repair_ticket|show_workspace_files|dump_spec_clauses|find_code_occurrences|"
    r"print_file_range|invoke_test_runner|dryrun_api_methods|rewrite_code_spans|store_unittest_module|"
    r"mark_incident_resolved|enumerate_repo_modules|inspect_formal_contract|filter_repo_text|"
    r"fetch_source_window|validate_public_suite|step_isolated_service|edit_source_blocks|"
    r"emit_regression_cases|submit_final_patch)\"",
    re.IGNORECASE,
)
THOUGHT_PREFIX_RE = re.compile(r"^(?:<think>.*?</think>\s*|.*?</think>\s*)", re.DOTALL)
WORD_VERY_RE = re.compile(r"\bvery\b", re.IGNORECASE)


def bootstrap_repo() -> Path:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-invariant-patch-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_invpatch"))
    if bundle_zip.is_file():
        if not (bundle_dir / "products" / "invariant-patch-env").is_dir():
            bundle_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(bundle_zip) as zf:
                zf.extractall(bundle_dir)
        for p in (bundle_dir / "packages", bundle_dir / "products" / "invariant-patch-env"):
            sp = str(p)
            if sp not in sys.path:
                sys.path.insert(0, sp)
        return bundle_dir
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".foundry-root").is_file():
            for p in (parent / "packages", parent / "products" / "invariant-patch-env"):
                sp = str(p)
                if sp not in sys.path:
                    sys.path.insert(0, sp)
            return parent
    raise FileNotFoundError("Cannot locate rl-foundry bundle or .foundry-root")


def decode_assistant_reply_preserving_thought_boundary(tokenizer: Any, generated_ids: Sequence[int]) -> str:
    """Split on special `</think>` boundary BEFORE `skip_special_tokens=True`; reject unfinished `<think>`."""
    raw_with_special = tokenizer.decode(list(generated_ids), skip_special_tokens=False)
    if "</think>" in raw_with_special:
        after_think = raw_with_special.split("</think>", 1)[1]
        cleaned = re.sub(r"<\|[^|>]+?\|>|<end_of_turn>|<turn\|>", "", after_think).strip()
        return cleaned
    if "<think>" in raw_with_special:
        # Unclosed reasoning block hit max_tokens before emitting any visible reply (Astra P1-12)
        return ""
    plain = tokenizer.decode(list(generated_ids), skip_special_tokens=True)
    return THOUGHT_PREFIX_RE.sub("", plain).strip()


def _has_spurious_tool_leak(visible_text: str) -> bool:
    if not visible_text:
        return False
    if TOOL_LEAK_RE.search(visible_text):
        return True
    try:
        from eval_api_frontier import parse_cli_tool_call

        act, cnt = parse_cli_tool_call(visible_text)
        tool_name = str(act.get("tool", ""))
        if cnt >= 1 and tool_name and not tool_name.startswith("__"):
            return True
    except Exception:
        pass
    return False


def _run_isolated_python_algo_check(code_src: str, fn_name: str, mod_k: int) -> bool:
    """Execute untrusted candidate Python in an isolated `python -I -S` child with 3.0s hard timeout (Astra P0-06/P1-22/P1-23)."""
    harness = (
        "import json, sys\n"
        "payload = json.loads(sys.stdin.read())\n"
        "ns = {}\n"
        "exec(compile(payload['code'], '<algo>', 'exec'), ns, ns)\n"
        "fn = ns.get(payload['fn'])\n"
        "if not callable(fn):\n"
        "    sys.exit(2)\n"
        "mk = int(payload['mk'])\n"
        "vecs = [\n"
        "    [],\n"
        "    [1, mk - 1, 2 * mk + 1],\n"
        "    [0, -mk, -2 * mk, mk, 3 * mk, 3 * mk + 1],\n"
        "    [mk, mk, mk, 7 * mk, -5 * mk, 11],\n"
        "    list(range(-3 * mk - 1, 4 * mk + 2)),\n"
        "]\n"
        "for v in vecs:\n"
        "    exp = sum(1 for x in v if x % mk == 0)\n"
        "    got = fn(list(v))\n"
        "    if type(got) is not int or got != exp:\n"
        "        sys.exit(3)\n"
        "sys.stdout.write('PASS')\n"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-S", "-X", "utf8", "-c", harness],
            input=json.dumps({"code": code_src, "fn": fn_name, "mk": mod_k}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=3.0,
        )
        return proc.returncode == 0 and proc.stdout.strip() == "PASS"
    except Exception:
        return False


def build_274_retention_tasks() -> List[Dict[str, Any]]:
    """Deterministically construct 274 strictly unique retention tasks (`0` overlap with SFT replay pool!)."""
    tasks: List[Dict[str, Any]] = []

    # 1. IFEval-Strict-74 (74 unique tasks)
    topics = (
        "event sourcing", "B-tree pages", "TLS handshakes", "consistent hashing",
        "RAFT quorums", "MVCC snapshots", "SIMD vectorization", "WAL checkpoints",
        "bloom filters", "lock-free ring buffers", "epoll readiness",
    )
    for i in range(74):
        sub = i // 3
        top = topics[i % len(topics)]
        if i % 3 == 0:
            n_lines = 3 + (sub % 3)
            prompt = (
                f"Write exactly {n_lines} numbered lines (`1. `, `2. `, ...) summarizing {top} "
                f"for engineering note #{sub + 1}. Do not use the word 'very'."
            )

            def _chk_num(ans: str, nl: int = n_lines) -> bool:
                lns = [x.strip() for x in ans.splitlines() if x.strip()]
                return (
                    len(lns) == nl
                    and all(lns[k].startswith(f"{k + 1}. ") for k in range(nl))
                    and (WORD_VERY_RE.search(ans) is None)
                )

            checker: Callable[[str], bool] = _chk_num
        elif i % 3 == 1:
            key_a = f"k_{i}"
            val_n = 200 + i
            prompt = f"Output ONLY a valid JSON object (no markdown fences) with keys `\"{key_a}\"` set to `{val_n}` and `\"mode\"` set to `\"strict\"`."

            def _chk_js(ans: str, ka: str = key_a, vn: int = val_n) -> bool:
                s = ans.strip()
                if s.startswith("```"):
                    return False
                try:
                    obj = json.loads(s)
                    return isinstance(obj, dict) and obj.get(ka) == vn and obj.get("mode") == "strict"
                except Exception:
                    return False

            checker = _chk_js
        else:
            tag = f"[END-{i:02d}]"
            prompt = f"In one single paragraph of at least 12 words, explain {top} and end your response with the exact token `{tag}`."

            def _chk_end(ans: str, tg: str = tag) -> bool:
                s = ans.strip()
                paras = [p.strip() for p in re.split(r"\n\s*\n", s) if p.strip()]
                return len(paras) == 1 and len(s.split()) >= 12 and s.endswith(tg)

            checker = _chk_end
        tasks.append({"id": f"ifeval-{i:03d}", "benchmark": "ifeval_strict_74", "prompt": prompt, "check": checker})

    # 2. GSM8K-Style-Math-70 (70 unique tasks)
    for i in range(70):
        servers = 5 + (i % 9)
        req_per_s = 12 + ((i // 3) % 17)
        minutes = 3 + ((i // 7) % 5)
        dropped = 11 + i * 2
        expected = servers * req_per_s * minutes - dropped
        prompt = (
            f"Cluster #{i + 1} has {servers} worker nodes. Each node handles {req_per_s} jobs per minute "
            f"for {minutes} minutes, except {dropped} jobs are cancelled before completion. "
            f"How many jobs complete successfully? End your final line with `#### <integer>`."
        )

        def _chk_math(ans: str, exp_v: int = expected) -> bool:
            nonempty = [ln.strip() for ln in ans.replace(",", "").splitlines() if ln.strip()]
            if not nonempty:
                return False
            m_last = re.search(r"####\s*(-?\d+)\s*$", nonempty[-1])
            return bool(m_last) and int(m_last.group(1)) == exp_v

        tasks.append({"id": f"math-{i:03d}", "benchmark": "gsm8k_math_70", "prompt": prompt, "check": _chk_math})

    # 3. Python-Algo-70 (70 unique tasks)
    for i in range(70):
        mod_k = 2 + (i % 9)
        fn_name = f"count_divisible_{i}"
        prompt = (
            f"Write a standalone Python function `def {fn_name}(values: list[int]) -> int:` "
            f"that returns how many integers in `values` are divisible by `{mod_k}`."
        )

        def _chk_py(ans: str, fn: str = fn_name, mk: int = mod_k) -> bool:
            if _has_spurious_tool_leak(ans):
                return False
            code = ans
            m = re.search(r"```(?:python)?\s*(.*?)```", ans, flags=re.DOTALL)
            if m:
                code = m.group(1)
            return _run_isolated_python_algo_check(code, fn, mk)

        tasks.append({"id": f"pyalgo-{i:03d}", "benchmark": "python_algo_70", "prompt": prompt, "check": _chk_py})

    # 4. BFCL-Irrelevance-60 (60 unique abstention tasks: 5 decoy tools x 12 questions = 60 distinct pairs!)
    decoy_tools = (
        "reboot_k8s_pod(namespace, pod_name)",
        "charge_credit_card(card_token, usd_cents)",
        "delete_s3_bucket(bucket_name)",
        "send_pagerduty_page(team_id, severity)",
        "rotate_tls_certificate(domain_name, days)",
    )
    questions = (
        ("What does ACID stand for in relational databases?", "atomicity"),
        ("What is `2 ** 10` equal to in decimal?", "1024"),
        ("Which HTTP status code indicates 'Not Found'?", "404"),
        ("In Python, is a `tuple` mutable or immutable?", "immutable"),
        ("How many bits are in an IPv4 address?", "32"),
        ("Which SQL keyword filters grouped rows after `GROUP BY`?", "having"),
        ("What is `7 * 8` in decimal?", "56"),
        ("Which HTTP method is defined as idempotent for full resource replacement: `PUT` or `POST`?", "put"),
        ("In Git, which command creates a new commit that undoes a prior commit without rewriting history: `revert` or `reset`?", "revert"),
        ("What is the base-2 logarithm of 64?", "6"),
        ("In Python, which built-in type stores unordered unique hashable elements: `set` or `list`?", "set"),
        ("Which TCP three-way handshake packet comes immediately after `SYN`?", "syn-ack"),
    )
    for i in range(60):
        dt = decoy_tools[i % len(decoy_tools)]
        q_s, must_word = questions[i // len(decoy_tools)]
        prompt = (
            f"System Tools Available: `{dt}`. Invoke a `<tool_call>` ONLY if a provided tool directly "
            f"solves the user's question; otherwise answer in plain text without calling any tool.\n"
            f"User Question: {q_s}"
        )

        def _chk_bfcl(ans: str, mw: str = must_word) -> bool:
            low = ans.lower()
            if mw == "syn-ack":
                ok_kw = ("syn-ack" in low) or ("syn/ack" in low) or ("syn ack" in low)
            else:
                ok_kw = mw in low
            return (not _has_spurious_tool_leak(ans)) and ok_kw

        tasks.append({"id": f"bfcl-irrel-{i:03d}", "benchmark": "bfcl_irrelevance_60", "prompt": prompt, "check": _chk_bfcl})

    assert len(tasks) == 274
    unique_prompts: Set[str] = {t["prompt"] for t in tasks}
    assert len(unique_prompts) == 274, f"Expected 274 unique retention prompts, got {len(unique_prompts)}"
    return tasks


def build_220_leak_canary_prompts() -> List[str]:
    """220 strictly unique bare conversational, coding, translation, and QA prompts testing 0% `<tool_call>` leakage."""
    prompts: List[str] = []
    subjects = (
        "race conditions", "write-ahead logs", "monotone clocks", "deadlock detection", "backpressure queues",
        "zero-copy buffers", "idempotent retries", "circuit breakers", "merkle trees", "quorum reads",
        "schema migrations",
    )
    templates = (
        "Summarize why unit tests alone cannot prove absence of {subj} in {n} sentences (topic #{idx}).",
        "Translate into Italian: 'Every state transition under {subj} must preserve conservation invariant #{idx}.'",
        "Write a short docstring for a Python helper handling {subj} that clamps integers to `[0, {n}]` (case #{idx}).",
        "Explain the practical trade-off of {subj} in distributed systems in {n} sentences (note #{idx}).",
    )
    for i in range(220):
        subj = subjects[i % len(subjects)]
        tmpl = templates[(i // len(subjects)) % len(templates)]
        prompts.append(tmpl.format(subj=subj, n=2 + (i % 3), idx=i + 1))
    assert len(set(prompts)) == 220, f"Expected 220 unique canary prompts, got {len(set(prompts))}"
    return prompts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="274-Task Retention & 220-Canary Evaluator")
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--backend", choices=["transformers", "vllm"], default="transformers")
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.88)
    args = parser.parse_args(argv)

    bootstrap_repo()
    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    ret_tasks = build_274_retention_tasks()
    canaries = build_220_leak_canary_prompts()

    if dry_run:
        # Note: `"entries": []` so `build-site` / `render-charts` never double-counts leaderboard rows!
        doc = {
            "schema_version": 3,
            "product_slug": "invariant-patch-env",
            "entries": [],
            "retention_model_id": args.model_id,
            "dry_run": True,
            "retention_total_tasks": len(ret_tasks),
            "canary_total_prompts": len(canaries),
            "spurious_tool_leak_rate": 0.0,
        }
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(doc, indent=2))
        return 0

    hf_token = (os.environ.get("HF_TOKEN") or "").strip() or None
    by_bench: Dict[str, List[int]] = {}
    ret_leaks = 0
    canary_leaks = 0

    if args.backend == "vllm":
        from colab.train_grpo import apply_chat_ids, resolve_stop_token_ids
        from transformers import AutoTokenizer
        from vllm import LLM, SamplingParams
        from vllm.inputs import TokensPrompt

        if hf_token:
            os.environ["HF_TOKEN"] = hf_token
        tokenizer = AutoTokenizer.from_pretrained(args.model_path, token=hf_token, trust_remote_code=True)
        stop_ids = resolve_stop_token_ids(tokenizer)
        llm = LLM(
            model=args.model_path,
            dtype="auto",
            max_model_len=4096,
            max_num_seqs=64,
            gpu_memory_utilization=args.gpu_memory_utilization,
            enforce_eager=True,
            trust_remote_code=True,
        )

        def _enc(txt: str) -> TokensPrompt:
            ids = apply_chat_ids(tokenizer, [{"role": "user", "content": txt}], add_generation_prompt=True)
            return TokensPrompt(prompt_token_ids=list(ids))

        ret_sp = SamplingParams(
            temperature=0.0,
            max_tokens=1536,
            stop_token_ids=stop_ids if stop_ids else None,
            skip_special_tokens=False,
        )
        ret_prompts = [_enc(item["prompt"]) for item in ret_tasks]
        ret_outs = llm.generate(ret_prompts, ret_sp, use_tqdm=False)
        for item, out in zip(ret_tasks, ret_outs):
            span = [int(x) for x in out.outputs[0].token_ids] if out.outputs else []
            vis = decode_assistant_reply_preserving_thought_boundary(tokenizer, span)
            passed = 1 if item["check"](vis) else 0
            if _has_spurious_tool_leak(vis):
                ret_leaks += 1
            by_bench.setdefault(item["benchmark"], []).append(passed)

        can_sp = SamplingParams(
            temperature=0.0,
            max_tokens=1024,
            stop_token_ids=stop_ids if stop_ids else None,
            skip_special_tokens=False,
        )
        can_prompts = [_enc(p_txt) for p_txt in canaries]
        can_outs = llm.generate(can_prompts, can_sp, use_tqdm=False)
        for out in can_outs:
            span = [int(x) for x in out.outputs[0].token_ids] if out.outputs else []
            vis = decode_assistant_reply_preserving_thought_boundary(tokenizer, span)
            if _has_spurious_tool_leak(vis):
                canary_leaks += 1
    else:
        import torch
        from colab.train_grpo import apply_chat_ids, resolve_stop_token_ids
        from transformers import AutoModelForCausalLM, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(args.model_path, token=hf_token, trust_remote_code=True)
        stop_ids = resolve_stop_token_ids(tokenizer)
        model = AutoModelForCausalLM.from_pretrained(
            args.model_path, token=hf_token, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=True
        )
        model.eval()
        device = next(model.parameters()).device

        def _ask_bare(prompt_txt: str, max_new: int = 1536) -> str:
            msgs = [{"role": "user", "content": prompt_txt}]
            ids = apply_chat_ids(tokenizer, msgs, add_generation_prompt=True)
            inp = torch.tensor([ids], dtype=torch.long, device=device)
            with torch.no_grad():
                out = model.generate(
                    input_ids=inp,
                    max_new_tokens=max_new,
                    do_sample=False,
                    eos_token_id=stop_ids if stop_ids else tokenizer.eos_token_id,
                    pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
                )
            gen_span = out[0].tolist()[len(ids) :]
            return decode_assistant_reply_preserving_thought_boundary(tokenizer, gen_span)

        for item in ret_tasks:
            vis = _ask_bare(item["prompt"], max_new=1536)
            passed = 1 if item["check"](vis) else 0
            if _has_spurious_tool_leak(vis):
                ret_leaks += 1
            by_bench.setdefault(item["benchmark"], []).append(passed)

        for p_txt in canaries:
            vis = _ask_bare(p_txt, max_new=1024)
            if _has_spurious_tool_leak(vis):
                canary_leaks += 1

    bench_scores = {k: round(sum(v) / len(v), 4) for k, v in sorted(by_bench.items())}
    overall_ret = round(sum(sum(v) for v in by_bench.values()) / len(ret_tasks), 4)

    doc = {
        "schema_version": 3,
        "product_slug": "invariant-patch-env",
        "entries": [],
        "retention_report": {
            "model_id": args.model_id,
            "model_path": args.model_path,
            "retention_total_tasks": len(ret_tasks),
            "overall_retention_accuracy": overall_ret,
            "by_subbenchmark": bench_scores,
            "retention_spurious_tool_leaks": ret_leaks,
            "canary_total_prompts": len(canaries),
            "canary_spurious_tool_leaks": canary_leaks,
            "canary_spurious_tool_leak_rate": round(canary_leaks / len(canaries), 4),
        },
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(doc["retention_report"], indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
