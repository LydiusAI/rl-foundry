"""Colab Stage-1+Stage-2 LoRA -> BF16 merge, llama.cpp GGUF (`Q4_K_M` / `Q8_0`) export, parity check & optional Hub push.

Enforces the RL Foundry Disk-First Law:
- Runs exclusively on Google Colab ephemeral storage (`/content/merged_model`, `/content/llama.cpp`, `/content/gguf_out`).
- Strictly refuses to write merged weights or GGUF files to Windows `C:\\`.
- Works WITHOUT `HF_TOKEN` (leaving quantized GGUFs in `/content/gguf_out/` for direct `colab download`
  to `<DRIVE_MIRROR_DIR>/artifacts/schemashift-bench/gguf/`) and WITH optional
  `HF_TOKEN` + `HF_STAGING_REPO` / `HF_GGUF_REPO` (`private=True`).
- Pure-Python CLI validation supported offline via `--dry-run` / `DRY_RUN=1` (zero `torch`/`llama.cpp`).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_BASE_MODEL = "Qwen/Qwen3.5-9B"
DEFAULT_QUANT_TYPES = ("Q4_K_M", "Q8_0")
DEFAULT_CTX_SIZE = 16384
LLAMA_CPP_REPO = "https://github.com/ggml-org/llama.cpp.git"


def _guard_not_windows_c_drive(path: Path, dry_run: bool) -> None:
    if dry_run:
        return
    resolved = str(path.resolve())
    if os.name == "nt" or resolved.upper().startswith("C:\\"):
        raise RuntimeError(
            f"Disk-First Law violation: refusing to write merged weights or GGUF files to '{resolved}'. "
            "Run export_gguf_and_check.py on Google Colab (/content/...) and stage heavy outputs to <DRIVE_MIRROR_DIR>."
        )


def _load_sibling_module(repo_root: Path, filename: str, mod_name: str) -> Any:
    candidates = [repo_root / "products" / "schemashift-bench" / "colab" / filename]
    if "__file__" in globals():
        candidates.insert(0, Path(__file__).resolve().parent / filename)
    for p in candidates:
        if p.is_file():
            spec = importlib.util.spec_from_file_location(mod_name, p)
            if spec is not None and spec.loader is not None:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
    raise FileNotFoundError(f"Could not locate sibling Colab module: {filename}")


def bootstrap_repo() -> Path:
    bundle_zip = Path(os.environ.get("BUNDLE_ZIP", "/content/rl-foundry-schemashift-bench.zip"))
    bundle_dir = Path(os.environ.get("BUNDLE_DIR", "/content/rl_foundry_schemashift"))
    if bundle_zip.is_file():
        if bundle_dir.exists():
            shutil.rmtree(bundle_dir)
        bundle_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(bundle_zip) as zf:
            zf.extractall(bundle_dir)
        pkg_path = str(bundle_dir / "packages")
        if pkg_path not in sys.path:
            sys.path.insert(0, pkg_path)
        return bundle_dir

    here = Path(__file__).resolve() if "__file__" in globals() else Path.cwd().resolve()
    for parent in here.parents:
        if (parent / ".foundry-root").is_file():
            pkg_path = str(parent / "packages")
            if pkg_path not in sys.path:
                sys.path.insert(0, pkg_path)
            return parent
    raise FileNotFoundError(f"Missing {bundle_zip} and no local .foundry-root found.")


def _run_cmd(cmd: Sequence[str], cwd: Optional[Path] = None) -> None:
    print(f"[schemashift-gguf] $ {' '.join(cmd)}", flush=True)
    subprocess.run(list(cmd), cwd=str(cwd) if cwd else None, check=True)


def _merge_lora_to_bf16(
    repo_root: Path,
    base_model: str,
    adapter_repo: str,
    revision: str,
    merged_dir: Path,
    hf_token: str,
    init_adapter_repo: str = "",
) -> Tuple[Any, Any, str, str]:
    import torch
    from peft import PeftModel

    sft_mod = _load_sibling_module(repo_root, "sft_coldstart.py", "schemashift_sft_export")
    grpo_mod = _load_sibling_module(repo_root, "train_sft_grpo.py", "schemashift_grpo_export_state")
    resolved_adapter_source = grpo_mod.materialize_adapter_source(adapter_repo) if adapter_repo.strip() else ""
    resolved_init_adapter, _ = (
        grpo_mod.resolve_init_adapter_repo(resolved_adapter_source, init_adapter_repo, hf_token=hf_token)
        if resolved_adapter_source
        else (grpo_mod.materialize_adapter_source(init_adapter_repo) if init_adapter_repo.strip() else "", None)
    )

    model, tokenizer, resolved_rev = sft_mod.load_model_and_tokenizer(
        base_model=base_model,
        revision=revision,
        dtype=torch.bfloat16,
        device_map="auto" if torch.cuda.is_available() else None,
        hf_token=hf_token or None,
        offload_unused_vision=False,
        load_in_4bit=False,
    )
    if resolved_init_adapter:
        print(f"[schemashift-gguf] Merging Stage-1 SFT adapter '{resolved_init_adapter}' into BF16 base...", flush=True)
        model = PeftModel.from_pretrained(model, resolved_init_adapter, token=hf_token or None).merge_and_unload()
    if resolved_adapter_source:
        print(f"[schemashift-gguf] Merging Stage-2 LoRA adapter '{resolved_adapter_source}' into BF16 base...", flush=True)
        model = PeftModel.from_pretrained(model, resolved_adapter_source, token=hf_token or None).merge_and_unload()

    merged_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(merged_dir), safe_serialization=True)
    tokenizer.save_pretrained(str(merged_dir))
    print(f"[schemashift-gguf] Saved merged BF16 safetensors to {merged_dir}", flush=True)
    return model, tokenizer, resolved_rev, resolved_init_adapter


def _detect_cuda_available() -> bool:
    if shutil.which("nvidia-smi") is None:
        return False
    try:
        proc = subprocess.run(["nvidia-smi"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        return proc.returncode == 0
    except Exception:
        return False


def _cmake_configure_cmd(build_dir: Path, cuda_available: bool) -> List[str]:
    return ["cmake", "-B", str(build_dir), f"-DGGML_CUDA={'ON' if cuda_available else 'OFF'}"]


def _llama_server_cmd(
    server_bin: Path,
    gguf_path: Path,
    port: int,
    ctx_size: int = DEFAULT_CTX_SIZE,
    cuda_available: bool = False,
) -> List[str]:
    cmd = [
        str(server_bin),
        "-m",
        str(gguf_path),
        "--port",
        str(port),
        "--ctx-size",
        str(ctx_size),
        "--jinja",
        "--temp",
        "0.0",
    ]
    if cuda_available:
        cmd.extend(["-ngl", "99"])
    return cmd


def _build_llama_server_payload(
    model_name: str,
    messages: Sequence[Dict[str, Any]],
    max_tokens: int = 2048,
) -> Dict[str, Any]:
    return {
        "model": model_name,
        "messages": list(messages),
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": True},
    }


def _extract_llama_server_reply(body: Dict[str, Any]) -> str:
    choices = body.get("choices") or [{}]
    msg = (choices[0] or {}).get("message") or {}
    content = (msg.get("content") or "").strip()
    reasoning = (msg.get("reasoning_content") or "").strip()
    if reasoning and "<think>" not in content:
        return f"<think>\n{reasoning}\n</think>\n\n{content}".strip()
    return content


def _build_llama_cpp(llama_dir: Path, cuda_available: Optional[bool] = None) -> Tuple[Path, Path, Path]:
    if not llama_dir.is_dir():
        _run_cmd(["git", "clone", "--depth", "1", LLAMA_CPP_REPO, str(llama_dir)])
    use_cuda = _detect_cuda_available() if cuda_available is None else bool(cuda_available)
    build_dir = llama_dir / "build"
    _run_cmd(_cmake_configure_cmd(build_dir, use_cuda), cwd=llama_dir)
    _run_cmd(
        ["cmake", "--build", str(build_dir), "--config", "Release", "-j", "--target", "llama-quantize", "llama-server"],
        cwd=llama_dir,
    )
    quant_bin = build_dir / "bin" / "llama-quantize"
    server_bin = build_dir / "bin" / "llama-server"
    convert_script = llama_dir / "convert_hf_to_gguf.py"
    return convert_script, quant_bin, server_bin


def _convert_and_quantize(
    merged_dir: Path,
    gguf_out_dir: Path,
    model_prefix: str,
    quant_types: Sequence[str],
    convert_script: Path,
    quant_bin: Path,
) -> Dict[str, Path]:
    gguf_out_dir.mkdir(parents=True, exist_ok=True)
    _run_cmd([sys.executable, "-m", "pip", "install", "-q", "gguf"])
    bf16_path = gguf_out_dir / f"{model_prefix}-bf16.gguf"
    _run_cmd([sys.executable, str(convert_script), str(merged_dir), "--outfile", str(bf16_path), "--outtype", "bf16"])

    outputs: Dict[str, Path] = {"bf16": bf16_path}
    for q in quant_types:
        q_clean = q.strip().upper()
        q_path = gguf_out_dir / f"{model_prefix}-{q_clean}.gguf"
        _run_cmd([str(quant_bin), str(bf16_path), str(q_path), q_clean])
        outputs[q_clean] = q_path
    return outputs


def _eval_gguf_via_llama_server(
    server_bin: Path,
    gguf_path: Path,
    env: Any,
    tasks: Sequence[Any],
    to_openai_tools_fn: Any,
    build_sys_prompt_fn: Any,
    parse_tool_fn: Any,
    port: int = 8089,
    ctx_size: int = DEFAULT_CTX_SIZE,
    cuda_available: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    use_cuda = _detect_cuda_available() if cuda_available is None else bool(cuda_available)
    proc = subprocess.Popen(
        _llama_server_cmd(server_bin, gguf_path, port=port, ctx_size=ctx_size, cuda_available=use_cuda),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    health_url = f"http://127.0.0.1:{port}/health"
    try:
        ready = False
        for _ in range(90):
            try:
                with urllib.request.urlopen(health_url, timeout=2) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(1.0)
        if not ready:
            raise RuntimeError("llama-server did not become healthy within 90s")

        runs: List[Dict[str, Any]] = []
        for task in tasks:
            obs = env.reset(task)
            sys_prompt = build_sys_prompt_fn(to_openai_tools_fn(env))
            messages = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": obs},
            ]
            last_res = None
            for _ in range(task.max_steps + 1):
                payload = json.dumps(
                    _build_llama_server_payload(gguf_path.name, messages, max_tokens=4096)
                ).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        body = json.loads(resp.read().decode("utf-8"))
                except urllib.error.HTTPError as http_err:
                    # Context length overflow (HTTP 400) -> stop turn loop cleanly and score current DB state
                    print(
                        f"[schemashift-gguf] llama-server HTTP {http_err.code} on {task.task_id}; finalizing episode.",
                        flush=True,
                    )
                    break
                reply = _extract_llama_server_reply(body)
                messages.append({"role": "assistant", "content": reply})
                action = parse_tool_fn(reply)
                last_res = env.step(action)
                if last_res.terminated or last_res.truncated:
                    break
                messages.append({"role": "user", "content": f"<tool_response>{last_res.observation}</tool_response>"})

            if last_res is None or not (last_res.terminated or last_res.truncated):
                last_res = env.step({"tool": "finish", "args": {"summary": "max_turns_reached"}})
            runs.append(
                {
                    "task_id": task.task_id,
                    "breakdown": last_res.breakdown.to_dict(),
                    "budget": env.get_budget().to_dict(),
                }
            )
        return runs
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def build_export_plan(args: argparse.Namespace) -> Dict[str, Any]:
    quant_list = [q.strip().upper() for q in str(args.quant_types).split(",") if q.strip()]
    return {
        "schema_version": 3,
        "product_slug": "schemashift-bench",
        "mode": "dry_run" if args.dry_run else "colab_export",
        "base_model": args.base_model,
        "base_revision": args.revision,
        "init_adapter_repo": getattr(args, "init_adapter_repo", "") or None,
        "adapter_repo": args.adapter_repo or None,
        "model_prefix": getattr(args, "model_prefix", "") or None,
        "merged_dir": str(args.merged_dir),
        "llama_cpp_dir": str(args.llama_cpp_dir),
        "gguf_dir": str(args.gguf_dir),
        "quant_types": quant_list,
        "intermediate_outtype": "bf16",
        "ctx_size": DEFAULT_CTX_SIZE,
        "parity_episodes": int(args.parity_episodes),
        "parity_max_delta": float(args.parity_max_delta),
        "hf_staging_repo": args.hf_staging_repo or None,
        "hf_gguf_repo": args.hf_gguf_repo or None,
        "disk_first_compliant": True,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Merge LoRA -> BF16, export GGUF (Q4_K_M/Q8_0) & run parity check")
    parser.add_argument("--base-model", default=os.environ.get("BASE_MODEL", DEFAULT_BASE_MODEL))
    parser.add_argument(
        "--init-adapter-repo",
        "--init-adapter",
        dest="init_adapter_repo",
        default=os.environ.get("INIT_ADAPTER_REPO", ""),
    )
    parser.add_argument(
        "--adapter-repo",
        "--adapter",
        dest="adapter_repo",
        default=os.environ.get("ADAPTER_REPO", ""),
    )
    parser.add_argument("--model-prefix", default=os.environ.get("MODEL_PREFIX", "schemashift-qwen35-9b-rl"))
    parser.add_argument("--revision", default=os.environ.get("BASE_MODEL_REVISION", "main"))
    parser.add_argument("--merged-dir", default=os.environ.get("MERGED_DIR", "/content/merged_model"))
    parser.add_argument("--llama-cpp-dir", default=os.environ.get("LLAMA_CPP_DIR", "/content/llama.cpp"))
    parser.add_argument("--gguf-dir", default=os.environ.get("GGUF_DIR", "/content/gguf_out"))
    parser.add_argument("--quant-types", default=os.environ.get("QUANT_TYPES", ",".join(DEFAULT_QUANT_TYPES)))
    parser.add_argument("--hf-staging-repo", default=os.environ.get("HF_STAGING_REPO", ""))
    parser.add_argument("--hf-gguf-repo", default=os.environ.get("HF_GGUF_REPO", ""))
    parser.add_argument("--parity-episodes", type=int, default=int(os.environ.get("PARITY_EPISODES", "8")))
    parser.add_argument("--parity-max-delta", type=float, default=float(os.environ.get("PARITY_MAX_DELTA", "0.05")))
    parser.add_argument("--keep-bf16-gguf", action="store_true", default=False)
    parser.add_argument("--reuse-existing-ggufs", action="store_true", default=(os.environ.get("REUSE_EXISTING_GGUFS", "0") == "1"))
    parser.add_argument("--summary-output", default=os.environ.get("EXPORT_SUMMARY", ""))
    parser.add_argument("--dry-run", action="store_true", default=(os.environ.get("DRY_RUN", "0") == "1"))
    args, _ = parser.parse_known_args(argv)

    plan = build_export_plan(args)
    if args.dry_run:
        if args.summary_output:
            out_p = Path(args.summary_output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(plan, indent=2), flush=True)
        return 0

    merged_dir = Path(args.merged_dir)
    llama_dir = Path(args.llama_cpp_dir)
    gguf_dir = Path(args.gguf_dir)
    _guard_not_windows_c_drive(merged_dir, dry_run=False)
    _guard_not_windows_c_drive(gguf_dir, dry_run=False)

    repo_root = bootstrap_repo()
    from rl_foundry.adapters import to_openai_tools
    from rl_foundry.loader import load_product_module

    env_mod = load_product_module(repo_root, "schemashift-bench", "env")
    gen_mod = load_product_module(repo_root, "schemashift-bench", "generator")
    grpo_mod = _load_sibling_module(repo_root, "train_sft_grpo.py", "schemashift_grpo_export")

    hf_token = os.environ.get("HF_TOKEN", "")
    model, tokenizer, resolved_rev, resolved_init_adapter = _merge_lora_to_bf16(
        repo_root=repo_root,
        base_model=args.base_model,
        adapter_repo=args.adapter_repo,
        revision=args.revision,
        merged_dir=merged_dir,
        hf_token=hf_token,
        init_adapter_repo=args.init_adapter_repo,
    )
    plan["base_revision"] = resolved_rev
    plan["init_adapter_repo"] = resolved_init_adapter or None

    api = None
    if hf_token:
        from huggingface_hub import HfApi

        api = HfApi(token=hf_token)
    if api and args.hf_staging_repo:
        api.create_repo(args.hf_staging_repo, private=True, exist_ok=True)
        api.upload_folder(
            folder_path=str(merged_dir),
            repo_id=args.hf_staging_repo,
            commit_message=f"Upload merged BF16 safetensors ({args.base_model}@{resolved_rev})",
        )
        print(f"[schemashift-gguf] Pushed merged BF16 safetensors to {args.hf_staging_repo}", flush=True)

    env = env_mod.SchemaShiftEnv()
    gen = gen_mod.SchemaShiftGenerator()
    parity_tasks = gen.generate_batch("val", args.parity_episodes)
    try:
        model.eval()
        bf16_runs = [
            grpo_mod._rollout_single_episode_gpu(
                model,
                tokenizer,
                env,
                t,
                to_openai_tools,
                do_sample=False,
                max_seq_length=DEFAULT_CTX_SIZE,
            )
            for t in parity_tasks
        ]
        bf16_success = sum(float(r["breakdown"]["task_success"]) for r in bf16_runs) / max(1, len(bf16_runs))
        bf16_reward = sum(float(r["breakdown"]["total_reward"]) for r in bf16_runs) / max(1, len(bf16_runs))
        del model
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        cuda_ok = _detect_cuda_available()
        convert_script, quant_bin, server_bin = _build_llama_cpp(llama_dir, cuda_available=cuda_ok)
        model_prefix = (
            args.model_prefix.strip()
            or (args.adapter_repo or args.base_model).rstrip("/\\").replace("\\", "/").split("/")[-1].lower()
        )
        expected_existing = {
            q.strip().upper(): (gguf_dir / f"{model_prefix}-{q.strip().upper()}.gguf")
            for q in plan["quant_types"]
        }
        if args.reuse_existing_ggufs and expected_existing and all(p.is_file() for p in expected_existing.values()):
            print(f"[schemashift-gguf] Reusing pre-existing GGUF files in {gguf_dir}: {list(expected_existing.keys())}", flush=True)
            gguf_files = dict(expected_existing)
        else:
            gguf_files = _convert_and_quantize(
                merged_dir=merged_dir,
                gguf_out_dir=gguf_dir,
                model_prefix=model_prefix,
                quant_types=plan["quant_types"],
                convert_script=convert_script,
                quant_bin=quant_bin,
            )
            # Free ~18 GB Colab disk taken by unquantized intermediate `*-bf16.gguf` unless `--keep-bf16-gguf`
            if not args.keep_bf16_gguf and "bf16" in gguf_files and gguf_files["bf16"].is_file():
                gguf_files["bf16"].unlink()

        parity_by_quant: Dict[str, Dict[str, Any]] = {}
        for idx_q, q_key in enumerate(plan["quant_types"]):
            if q_key not in gguf_files or not gguf_files[q_key].is_file():
                continue
            print(f"[schemashift-gguf] Evaluating live llama-server parity for {q_key} ({len(parity_tasks)} episodes)...", flush=True)
            gguf_runs = _eval_gguf_via_llama_server(
                server_bin=server_bin,
                gguf_path=gguf_files[q_key],
                env=env,
                tasks=parity_tasks,
                to_openai_tools_fn=to_openai_tools,
                build_sys_prompt_fn=grpo_mod.build_system_prompt,
                parse_tool_fn=grpo_mod.parse_first_tool_call,
                port=8089 + idx_q,
                ctx_size=DEFAULT_CTX_SIZE,
                cuda_available=cuda_ok,
            )
            gguf_success = sum(float(r["breakdown"]["task_success"]) for r in gguf_runs) / max(1, len(gguf_runs))
            gguf_reward = sum(float(r["breakdown"]["total_reward"]) for r in gguf_runs) / max(1, len(gguf_runs))
            delta_success = round(abs(bf16_success - gguf_success), 4)
            parity_by_quant[q_key] = {
                "quant": q_key,
                "episodes": len(parity_tasks),
                "bf16_success_rate": round(bf16_success, 4),
                "gguf_success_rate": round(gguf_success, 4),
                "delta_success_rate": delta_success,
                "bf16_total_reward": round(bf16_reward, 4),
                "gguf_total_reward": round(gguf_reward, 4),
                "parity_passed": delta_success <= float(args.parity_max_delta),
            }

        plan["parity_by_quant"] = parity_by_quant
        passing_quants = [qk for qk, pv in parity_by_quant.items() if pv.get("parity_passed")]
        if "Q4_K_M" in passing_quants:
            rec_quant = "Q4_K_M"
        elif "Q8_0" in passing_quants:
            rec_quant = "Q8_0"
        elif passing_quants:
            rec_quant = passing_quants[0]
        elif parity_by_quant:
            rec_quant = min(parity_by_quant.keys(), key=lambda qk: float(parity_by_quant[qk]["delta_success_rate"]))
        else:
            rec_quant = plan["quant_types"][0]
        plan["recommended_quant"] = rec_quant
        if rec_quant in parity_by_quant:
            plan["parity"] = parity_by_quant[rec_quant]
        plan["exported_files"] = {
            k: {"path": str(v), "size_mb": round(v.stat().st_size / (1024 * 1024), 2)}
            for k, v in gguf_files.items()
            if k not in ("bf16", "f16") and v.is_file()
        }

        if api and args.hf_gguf_repo:
            api.create_repo(args.hf_gguf_repo, private=True, exist_ok=True)
            for k, path in gguf_files.items():
                if k in ("bf16", "f16") or not path.is_file():
                    continue
                api.upload_file(
                    path_or_fileobj=str(path),
                    path_in_repo=path.name,
                    repo_id=args.hf_gguf_repo,
                    commit_message=f"Upload {k} GGUF ({path.name})",
                )
            print(f"[schemashift-gguf] Pushed GGUF files to {args.hf_gguf_repo}", flush=True)

        out_path = Path(args.summary_output) if args.summary_output else Path("/content/schemashift_gguf_export.json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(plan, indent=2), flush=True)
        return 0
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())
