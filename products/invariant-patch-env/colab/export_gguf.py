"""Wave 5 GGUF Export (`Q8_0` & `Q4_K_M`) to Private HF Staging & Live `llama-server` 32-Ep Parity (`export_gguf.py`).

Converts merged BF16 `safetensors` checkpoints directly on Colab via `llama.cpp` into
`Q8_0` (recommended default for Qwen3.5 GatedDeltaNet `ssm_*` recurrent layers, `Atlas 20261209`)
and `Q4_K_M`, uploads both GGUF artifacts directly to a **PRIVATE** HuggingFace repository under
`LydiusAI` (`private=True`, zero weights downloaded to `C:\\`!), and runs a live 32-episode `val`
multi-turn parity evaluation through `llama-server` HTTP `/v1/chat/completions`.

Supports `DRY_RUN=1` for zero-binary offline testing on `C:\\`.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from typing import Any, Dict, List, Optional, Tuple


def bootstrap_repo() -> Path:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-invariant-patch-env.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_invpatch"))
    if bundle_zip.is_file():
        if bundle_dir.exists():
            shutil.rmtree(bundle_dir)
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


def _chat_completion_llama_server(port: int, messages: List[Dict[str, str]], max_tokens: int = 3072) -> Tuple[str, int]:
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    payload = json.dumps({
        "messages": messages,
        "temperature": 0.0,
        "max_tokens": max_tokens,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    msg = ((data.get("choices") or [{}])[0]).get("message") or {}
    usage = data.get("usage") or {}
    total_toks = int(usage.get("prompt_tokens", 0)) + int(usage.get("completion_tokens", 0))
    content = str(msg.get("content") or "")
    reasoning = str(msg.get("reasoning_content") or "")
    text = f"<think>{reasoning}</think>\n{content}" if reasoning else content
    return text, total_toks


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def evaluate_gguf_via_llama_server(llama_server_bin: str, gguf_path: Path, count: int = 32, port: Optional[int] = None) -> Dict[str, Any]:
    from env import InvariantPatchEnv
    from eval_api_frontier import build_cli_system_prompt, parse_cli_tool_call
    from generator import InvariantPatchGenerator
    from rl_foundry.adapters import to_openai_tools

    chosen_port = int(port) if port is not None else _pick_free_port()
    proc = subprocess.Popen(
        [
            llama_server_bin,
            "-m",
            str(gguf_path),
            "--port",
            str(chosen_port),
            "-c",
            "16384",
            "-ngl",
            "99",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait for health endpoint while verifying newly spawned child process remains alive (Astra P2-09)
        healthy = False
        for _ in range(90):
            if proc.poll() is not None:
                raise RuntimeError(f"llama-server exited prematurely with returncode={proc.returncode}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{chosen_port}/health", timeout=2) as r:
                    if r.status == 200:
                        healthy = True
                        break
            except Exception:
                time.sleep(1.0)
        if not healthy:
            raise RuntimeError("llama-server failed to become healthy within 90s")

        gen = InvariantPatchGenerator()
        tasks = gen.generate_batch("val", count)
        env = InvariantPatchEnv(short_circuit_gate4_on_fail=False)
        wins = 0
        rews: List[float] = []
        paired_bits: List[int] = []
        try:
            for task in tasks:
                obs0 = env.reset(task)
                sys_p = build_cli_system_prompt(to_openai_tools(env))
                msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": obs0}]
                last_res = None
                consecutive_invalid = 0
                for _ in range(task.max_steps + 1):
                    try:
                        reply, used_ctx_toks = _chat_completion_llama_server(chosen_port, msgs, max_tokens=3072)
                    except Exception:
                        break
                    action, _ = parse_cli_tool_call(reply)
                    if str(action.get("tool", "")).startswith("__"):
                        consecutive_invalid += 1
                    else:
                        consecutive_invalid = 0
                    last_res = env.step(action)
                    if last_res.terminated or last_res.truncated or consecutive_invalid >= 4:
                        break
                    if used_ctx_toks >= 16384 - 1024:
                        break
                    msgs.append({"role": "assistant", "content": reply})
                    msgs.append({"role": "user", "content": f"<tool_response>{last_res.observation}</tool_response>"})
                # Exact truncation semantics matching `eval_local.py` — NEVER fabricate synthetic `finish` (Astra P0-04)
                if last_res is None or not (last_res.terminated or last_res.truncated):
                    env.was_truncated = True
                    bd = env._verifier.verify(env)
                else:
                    bd = last_res.breakdown
                y_bit = 1 if float(bd.task_success) >= 0.5 else 0
                wins += y_bit
                paired_bits.append(y_bit)
                rews.append(float(bd.total_reward))
        finally:
            env.close()
        return {
            "episodes": count,
            "val_task_success_rate": round(wins / max(1, count), 4),
            "val_total_reward": round(sum(rews) / max(1, count), 4),
            "paired_binary_outcomes": paired_bits,
        }
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
            proc.wait(timeout=5)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="GGUF Q8_0/Q4_K_M Export & Live llama-server Parity")
    parser.add_argument("--merged-model-dir", required=True)
    parser.add_argument("--model-stem", required=True)
    parser.add_argument("--bf16-val-success", type=float, default=-1.0, help="Verified paired BF16 val success rate (<0 => auto-evaluate BF16 on val)")
    parser.add_argument("--bf16-val-json", default="", help="Optional eval_local.py JSON containing split='val' entry")
    parser.add_argument("--hf-gguf-repo", default=os.environ.get("HF_GGUF_STAGING_REPO", ""))
    parser.add_argument("--llama-cpp-dir", default="/content/llama.cpp")
    parser.add_argument("--val-episodes", type=int, default=32)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)

    bootstrap_repo()
    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    if dry_run:
        doc = {
            "schema_version": 3,
            "product_slug": "invariant-patch-env",
            "entries": [],
            "dry_run": True,
            "gguf_parity_report": {
                "model_stem": args.model_stem,
                "quantizations": ["Q8_0", "Q4_K_M"],
                "private_staging": True,
            },
        }
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(doc, indent=2))
        return 0

    from huggingface_hub import HfApi

    llama_dir = Path(args.llama_cpp_dir)
    if not (llama_dir / "convert_hf_to_gguf.py").is_file():
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp.git", str(llama_dir)], check=True)
        subprocess.run(
            ["cmake", "-B", str(llama_dir / "build"), "-S", str(llama_dir), "-DGGML_CUDA=ON"],
            check=True,
        )
        subprocess.run(
            ["cmake", "--build", str(llama_dir / "build"), "--config", "Release", "-j", "4", "--target", "llama-quantize", "llama-server"],
            check=True,
        )

    work_dir = Path("/content/gguf_out")
    work_dir.mkdir(parents=True, exist_ok=True)
    f16_gguf = work_dir / f"{args.model_stem}-bf16.gguf"
    q8_gguf = work_dir / f"{args.model_stem}-Q8_0.gguf"
    q4_gguf = work_dir / f"{args.model_stem}-Q4_K_M.gguf"

    subprocess.run(
        [sys.executable, str(llama_dir / "convert_hf_to_gguf.py"), args.merged_model_dir, "--outfile", str(f16_gguf), "--outtype", "bf16"],
        check=True,
    )
    quant_bin = str(llama_dir / "build" / "bin" / "llama-quantize")
    server_bin = str(llama_dir / "build" / "bin" / "llama-server")
    subprocess.run([quant_bin, str(f16_gguf), str(q8_gguf), "Q8_0"], check=True)
    subprocess.run([quant_bin, str(f16_gguf), str(q4_gguf), "Q4_K_M"], check=True)
    f16_gguf.unlink(missing_ok=True)

    # Upload GGUFs to PRIVATE staging BEFORE parity evals so export artifacts are never lost (Fable Eval P0-1)
    hf_token = (os.environ.get("HF_TOKEN") or "").strip()
    if args.hf_gguf_repo and hf_token:
        api = HfApi(token=hf_token)
        api.create_repo(repo_id=args.hf_gguf_repo, repo_type="model", private=True, exist_ok=True)
        for q_path in (q8_gguf, q4_gguf):
            api.upload_file(
                path_or_fileobj=str(q_path),
                path_in_repo=q_path.name,
                repo_id=args.hf_gguf_repo,
                repo_type="model",
                commit_message=f"Upload {q_path.name} (private staging)",
            )
        print(f"[gguf] Uploaded Q8_0 and Q4_K_M directly to PRIVATE HF repo {args.hf_gguf_repo}", flush=True)

    bf16_sr: Optional[float] = args.bf16_val_success if args.bf16_val_success >= 0.0 else None
    bf16_paired_bits: Optional[List[int]] = None
    if args.bf16_val_json and Path(args.bf16_val_json).is_file():
        bf_doc = json.loads(Path(args.bf16_val_json).read_text(encoding="utf-8"))
        for ent in bf_doc.get("entries") or []:
            if ent.get("split") == "val" and int(ent.get("episodes", 0)) == int(args.val_episodes):
                bf16_sr = float(ent["task_success_rate"])
                bf16_paired_bits = ent.get("paired_binary_outcomes")
                break
    if bf16_sr is None:
        # Run BF16 baseline in an ISOLATED child process so 100% of vLLM GPU memory is freed before llama-server starts!
        eval_script = Path(__file__).resolve().parent / "eval_local.py"
        bf_tmp_json = Path("/content/gguf_bf16_val_baseline.json")
        if bf_tmp_json.exists():
            bf_tmp_json.unlink()
        subprocess.run(
            [
                sys.executable,
                str(eval_script),
                "--model-path",
                str(args.merged_model_dir),
                "--model-id",
                f"{args.model_stem}-bf16",
                "--label",
                f"{args.model_stem} (BF16)",
                "--splits",
                "val",
                "--count",
                str(args.val_episodes),
                "--output",
                str(bf_tmp_json),
            ],
            check=True,
        )
        bf_doc = json.loads(bf_tmp_json.read_text(encoding="utf-8"))
        val_ent = bf_doc["entries"][0]
        bf16_sr = float(val_ent["task_success_rate"])
        bf16_paired_bits = val_ent.get("paired_binary_outcomes")

    q8_parity = evaluate_gguf_via_llama_server(server_bin, q8_gguf, count=args.val_episodes)
    q4_parity = evaluate_gguf_via_llama_server(server_bin, q4_gguf, count=args.val_episodes)

    doc = {
        "schema_version": 3,
        "product_slug": "invariant-patch-env",
        "entries": [],
        "gguf_parity_report": {
            "model_stem": args.model_stem,
            "hf_gguf_repo": args.hf_gguf_repo,
            "private_staging": True,
            "bf16_val_task_success_rate": round(bf16_sr, 4) if bf16_sr is not None else None,
            "bf16_paired_binary_outcomes": bf16_paired_bits,
            "Q8_0": {
                **q8_parity,
                "size_mb": round(q8_gguf.stat().st_size / (1024**2), 1),
                "drift_pp_vs_bf16": round((q8_parity["val_task_success_rate"] - bf16_sr) * 100.0, 2) if bf16_sr is not None else None,
            },
            "Q4_K_M": {
                **q4_parity,
                "size_mb": round(q4_gguf.stat().st_size / (1024**2), 1),
                "drift_pp_vs_bf16": round((q4_parity["val_task_success_rate"] - bf16_sr) * 100.0, 2) if bf16_sr is not None else None,
            },
            "recommended_default_quant": "Q8_0",
        },
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(doc["gguf_parity_report"], indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
