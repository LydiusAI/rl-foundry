window.__RL_FOUNDRY_DATA__ = {
  "brand": {
    "schema_version": 2,
    "studio_name": "Lydius",
    "legal_entity": "SD TECH S.r.l.",
    "location": "Rome, Italy (EU)",
    "pronunciation": "LI-di-us",
    "tagline": "Deterministic RL environments, anti-contamination benchmarks, and verifiable agentic systems across model scales.",
    "description": "Independent AI research and engineering studio based in Rome. We build deterministic RL environments, anti-reward-hacking verifiers, contamination-resistant benchmarks, and custom agentic systems, from 4B-9B open models to large frontier deployments.",
    "website_url": "https://lydius.ai",
    "github_org": "https://github.com/LydiusAI",
    "huggingface_org": "https://huggingface.co/LydiusAI",
    "contact_email": "hello@lydius.ai",
    "accent_color": "#E8BA4E",
    "accent_secondary": "#A89480",
    "channels": {
      "github": "https://github.com/LydiusAI",
      "huggingface": "https://huggingface.co/LydiusAI",
      "x": "https://x.com/LydiusAI",
      "reddit": "https://www.reddit.com/user/LydiusAI"
    },
    "visual_signature": {
      "bg": "#120D0C",
      "panel": "#1A1312",
      "panel_alt": "#241A18",
      "border": "#3D2723",
      "grid": "#2C1E1B",
      "text": "#F2E7D4",
      "muted": "#B09D87",
      "gold": "#E8BA4E",
      "gold_dim": "#916E32",
      "cinnabar": "#842119",
      "steel": "#A89480",
      "success": "#47B881",
      "danger": "#E05A47",
      "watermark": "lydius",
      "font_sans": "Inter, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
      "font_mono": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    },
    "origin": {
      "latin_term": "Lydius lapis",
      "headline": "Named after the Roman touchstone.",
      "summary": "In first-century Rome, Pliny the Elder (Naturalis Historia 33.126) described the Lydius lapis, a dark, fine-grained stone used by assayers to take a metallic streak from a coin or ore and read its gold, silver, and copper proportions down to a scruple. Surface shine meant nothing; friction against the stone exposed the true alloy immediately.",
      "connection": "AI evaluation and post-training have the same problem today. Saturated benchmarks and demo videos hide reward hacking and data leakage. Lydius exists to provide plain, repeatable tests and verifiable environments that show what a model can actually do."
    },
    "request_templates": [
      {
        "id": "rl-env-verifier",
        "title": "Deterministic RL Environment & Verifier Suite",
        "audience": "AI Labs & Post-Training Teams",
        "summary": "Turn a multi-step domain workflow (SQL, Ops, APIs, Tool-Use, internal software) into an isolated, deterministic RL gym with anti-reward-hacking audits.",
        "deliverables": [
          "Isolated deterministic environment & tool harness",
          "Reference oracle solver & 8-point anti-reward-hacking audit suite",
          "Disjoint train/val/public_eval/OOD splits + holdout commitment",
          "Optional verifiers (Prime Intellect) / TRL / GRPO integration bridge"
        ],
        "subject": "[Lydius Scope] Deterministic RL Environment & Verifier Suite",
        "body_template": "Hi Lydius team,\n\nWe would like to scope a deterministic RL environment and verifier suite.\n\n1. Target workflow & tools:\n2. Target model family / scale (e.g. 4B-9B, 30B-70B, MoE, frontier):\n3. Determinism, sandboxing, or data-privacy constraints:\n4. Desired training/eval integration (TRL, prime-rl/verifiers, custom):\n5. Additional context:\n"
      },
      {
        "id": "parametric-benchmark",
        "title": "Anti-Contamination Parametric Benchmark & Model Audit",
        "audience": "AI Labs, Agent Startups & CTOs",
        "summary": "Measure real agent reliability when public benchmarks are saturated or leaked into pre-training corpora.",
        "deliverables": [
          "Parametric / isomorphic task generator with zero split overlap",
          "Private holdout commitment protocol & deterministic grading harness",
          "Multi-model baseline evaluation across selected frontier and open models",
          "Pareto cost-vs-accuracy report with explicit failure-mode breakdown"
        ],
        "subject": "[Lydius Scope] Anti-Contamination Parametric Benchmark & Audit",
        "body_template": "Hi Lydius team,\n\nWe would like to scope an anti-contamination benchmark and model audit.\n\n1. Domain / workflow to evaluate:\n2. Models or internal agents to benchmark:\n3. Key failure modes or policy constraints to detect:\n4. Reporting / reproducibility requirements:\n5. Additional context:\n"
      },
      {
        "id": "custom-post-training",
        "title": "Custom Post-Training / RLVR Pipeline (Any Scale)",
        "audience": "AI Startups & Engineering Scaleups",
        "summary": "Improve task reliability or reduce inference cost by post-training an open-weight model (from 4B-9B edge up to 70B+ or MoE) on verifiable domain rewards.",
        "deliverables": [
          "Curated trajectory dataset & reward-shaping specification",
          "Reproducible SFT + GRPO/RLVR recipe runnable on client compute",
          "Before/after public and OOD evaluation report with confidence intervals",
          "Export-ready checkpoints (safetensors / GGUF)"
        ],
        "subject": "[Lydius Scope] Custom Post-Training / RLVR Pipeline",
        "body_template": "Hi Lydius team,\n\nWe would like to scope a custom post-training / RLVR pipeline.\n\n1. Target task and current baseline (model, accuracy, cost/latency):\n2. Target model scale and serving environment (cloud GPU, VPC, on-prem):\n3. Available compute or GPU constraints:\n4. Success criteria (accuracy, compliance, cost target):\n5. Additional context:\n"
      },
      {
        "id": "verifiable-agentic-system",
        "title": "Bespoke Verifiable Agentic System",
        "audience": "Tech Companies & Enterprises",
        "summary": "Design and build a custom agentic system for internal or customer-facing workflows with deterministic regression tests and budget guardrails before deployment.",
        "deliverables": [
          "Production agent architecture (frontier, open-weight, or hybrid)",
          "Deterministic test suite and policy/budget guardrails",
          "Measured accuracy, latency, and cost trade-offs prior to rollout",
          "Deployment blueprint (cloud VPC or private/on-prem)"
        ],
        "subject": "[Lydius Scope] Bespoke Verifiable Agentic System",
        "body_template": "Hi Lydius team,\n\nWe would like to scope a bespoke verifiable agentic system.\n\n1. Internal or product workflow to automate:\n2. Existing APIs, databases, or tools to integrate:\n3. Data residency, security, or on-prem constraints:\n4. Primary operational risk (hallucinations, policy violations, API cost):\n5. Additional context:\n"
      },
      {
        "id": "custom-scope",
        "title": "Custom Engineering Scope",
        "audience": "Any Technical Team",
        "summary": "Have a specific evaluation bottleneck, verifier design challenge, or multi-turn agent failure mode that does not fit the templates above? Send a short technical brief.",
        "deliverables": [
          "Direct technical scope review with a principal engineer",
          "Clear problem breakdown, verification plan, and proposed deliverables"
        ],
        "subject": "[Lydius Scope] Custom Technical Brief",
        "body_template": "Hi Lydius team,\n\nHere is the technical bottleneck we are working on:\n\n1. Problem statement:\n2. Current stack / models:\n3. Constraints (privacy, latency, compute, compliance):\n4. What a useful outcome looks like:\n"
      }
    ]
  },
  "catalog": {
    "schema_version": 1,
    "product_count": 3,
    "products": [
      {
        "slug": "budget-ops-env",
        "name": "BudgetOps-RL",
        "kind": "environment",
        "version": "1.1.0",
        "status": "trained",
        "summary": "Deterministic 6-table SQLite multi-turn SRE & FinOps RL environment with connected decoy subgraphs, silent warning passthrough proxies, 4-tier 12-tool Value-of-Information cost pyramid, 7 coupled multi-table fault equations, negated Change Freeze carve-outs, transient HTTP 429 recovery, no feedback oracle, and OOD structural transfer.",
        "tags": [
          "rl-environment",
          "efficiency-rl",
          "anti-contamination",
          "multi-turn",
          "tool-use",
          "diamond-dag",
          "change-freeze",
          "ood-transfer",
          "sqlite"
        ],
        "license_code": "Apache-2.0",
        "license_data": "CC-BY-4.0",
        "verifier_type": "deterministic_state",
        "provenance": {
          "clean_room_attested": true,
          "origin": "100% synthetic parametric DAG & runbook generator authored in-house",
          "external_datasets_used": [],
          "holdout_commitment_sha256": "pending-private-seed"
        },
        "entrypoints": {
          "env_module": "env:BudgetOpsEnv",
          "generator_module": "generator:BudgetOpsGenerator",
          "eval_runner": "baselines:run_baseline_suite"
        },
        "colab": {
          "train_script": "products/budget-ops-env/colab/train_grpo.py",
          "requirements": "products/budget-ops-env/colab/requirements.txt",
          "recommended_gpu": "L4",
          "estimated_cu_per_run": 45
        },
        "links": {
          "github": "https://github.com/LydiusAI/rl-foundry/tree/main/products/budget-ops-env",
          "huggingface_dataset": "",
          "huggingface_model": ""
        },
        "path": "products/budget-ops-env"
      },
      {
        "slug": "invariant-patch-env",
        "name": "InvariantPatch-RL",
        "kind": "environment",
        "version": "1.0.0",
        "status": "released",
        "summary": "Deterministic multi-file Python code-repair and mutant-killing test-synthesis RL environment across 8 architectural topologies (6 core + 2 held-out structural OOD), verified out-of-process against an independent abstract spec oracle, a 3-implementation golden equivalence class, 100% certified semantic mutant kills, constant-folded counterfactual config perturbations, and ExternalBugBench-40.",
        "tags": [
          "rl-environment",
          "benchmark",
          "code-repair",
          "mutation-testing",
          "counterfactual-eval",
          "anti-contamination",
          "multi-turn",
          "lydius"
        ],
        "license_code": "Apache-2.0",
        "license_data": "CC-BY-4.0",
        "verifier_type": "deterministic_state",
        "provenance": {
          "clean_room_attested": true,
          "origin": "100% clean-room ContractIR, 8-topology PAIGE-v2 synthesizer, exhaustive 2^|S| defect-subset certifier, and ExternalBugBench-40 authored in-house by Lydius (SD TECH S.r.l.)",
          "external_datasets_used": [],
          "holdout_commitment_sha256": "c3d7afe62ba4a9f80ea021cd63ef3865634475d640dfa88f6015a61da33fd3cf",
          "composite_holdout_commitment_sha256": "f63c13b044bb973cead07db9ab169b27d229d950ebf3151d0e7b5a5d67aa53f6",
          "runtime_fingerprint": "python=3.12.9;cost_meter=abstract_ast_v1"
        },
        "entrypoints": {
          "env_module": "env:InvariantPatchEnv",
          "generator_module": "generator:InvariantPatchGenerator",
          "eval_runner": "baselines:run_baseline_suite"
        },
        "colab": {
          "train_script": "products/invariant-patch-env/colab/train_grpo.py",
          "requirements": "products/invariant-patch-env/colab/requirements.txt",
          "recommended_gpu": "A100",
          "estimated_cu_per_run": 28
        },
        "links": {
          "github": "https://github.com/LydiusAI/rl-foundry/tree/main/products/invariant-patch-env",
          "huggingface_dataset": "https://huggingface.co/datasets/LydiusAI/invariant-patch-bench",
          "huggingface_model": "https://huggingface.co/LydiusAI/invariant-patch-qwen35-9b-rl"
        },
        "path": "products/invariant-patch-env"
      },
      {
        "slug": "schemashift-bench",
        "name": "SchemaShift-Bench",
        "kind": "benchmark",
        "version": "1.0.0",
        "status": "trained",
        "summary": "Anti-contamination parametric SQLite stateful schema migration and dirty-data reconciliation benchmark with 10 composable long-tail anomaly operators (> row 400), 1:1 isomorphic task bijections across 6 disjoint enterprise ontologies (4 core + 2 held-out OOD), strict authorizer/progress sandbox, and an 8-point audited state verifier.",
        "tags": [
          "benchmark",
          "rl-environment",
          "anti-contamination",
          "sqlite",
          "schema-migration",
          "isomorphic-ood",
          "multi-turn",
          "lydius"
        ],
        "license_code": "Apache-2.0",
        "license_data": "CC-BY-4.0",
        "verifier_type": "deterministic_state",
        "provenance": {
          "clean_room_attested": true,
          "origin": "100% synthetic parametric relational algebra, anomaly injector, and bijection engine authored in-house by Lydius (SD TECH S.r.l.)",
          "external_datasets_used": [],
          "holdout_commitment_sha256": "c10811227812671a8690ed3e3fadf1eeb1c4ccd9ca13053d04a0f780d2f26edb"
        },
        "entrypoints": {
          "env_module": "env:SchemaShiftEnv",
          "generator_module": "generator:SchemaShiftGenerator",
          "eval_runner": "baselines:run_baseline_suite"
        },
        "colab": {
          "train_script": "products/schemashift-bench/colab/train_sft_grpo.py",
          "requirements": "products/schemashift-bench/colab/requirements.txt",
          "recommended_gpu": "A100",
          "estimated_cu_per_run": 140
        },
        "links": {
          "github": "https://github.com/LydiusAI/rl-foundry/tree/main/products/schemashift-bench",
          "huggingface_dataset": "",
          "huggingface_model": ""
        },
        "path": "products/schemashift-bench"
      }
    ]
  },
  "leaderboard": {
    "schema_version": 1,
    "entry_count": 202,
    "entries": [
      {
        "model_id": "oracle-upper-bound",
        "label": "Oracle Upper Bound (Optimal VoI + Policy)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "avg_steps": 13.69,
        "avg_cost": 6.89
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra (ood_transfer, effort=high)",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.425,
        "task_success_ci95": {
          "low": 0.325,
          "high": 0.525
        },
        "strict_compliance_rate": 0.95,
        "policy_compliance": 0.9769,
        "efficiency_score": 0.3401,
        "total_reward": 0.459,
        "total_reward_ci95": {
          "low": 0.3714,
          "high": 0.5459
        },
        "ood_gap": -0.1958,
        "avg_steps": 19.06,
        "avg_cost": 9.0,
        "avg_output_tokens": 1254.9,
        "avg_inference_usd": 0.670689,
        "total_inference_usd": 53.655083,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 125.655083,
        "cost_per_solved_usd": 3.695738,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.375,
            "policy_compliance": 0.9912,
            "efficiency_score": 0.284,
            "total_reward": 0.4139,
            "avg_cost": 9.06,
            "avg_output_tokens": 1203.3
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.475,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.3962,
            "total_reward": 0.5041,
            "avg_cost": 8.94,
            "avg_output_tokens": 1306.5
          }
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-RL",
        "label": "BudgetOps-Qwen3.5-4B-RL (Stage-2 Online Efficiency-Dr.GRPO, ood_transfer)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.2875,
        "strict_compliance_rate": 0.5875,
        "policy_compliance": 0.8694,
        "efficiency_score": 0.1814,
        "total_reward": 0.3183,
        "ood_gap": -0.1009,
        "avg_steps": 21.98,
        "avg_cost": 9.88,
        "avg_output_tokens": 1187.9,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.375,
            "policy_compliance": 0.8475,
            "efficiency_score": 0.2368,
            "total_reward": 0.386,
            "avg_cost": 9.8,
            "avg_output_tokens": 1143.3
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.2,
            "policy_compliance": 0.8912,
            "efficiency_score": 0.126,
            "total_reward": 0.2506,
            "avg_cost": 9.95,
            "avg_output_tokens": 1232.4
          }
        },
        "task_success_ci95": {
          "low": 0.1875,
          "high": 0.3875
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-GRPO-acc_only",
        "label": "BudgetOps-Qwen3.5-4B-GRPO (Stage-2 Dr.GRPO acc_only Ablation, ood_transfer)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.25,
        "strict_compliance_rate": 0.6,
        "policy_compliance": 0.87,
        "efficiency_score": 0.1588,
        "total_reward": 0.2825,
        "ood_gap": -0.1042,
        "avg_steps": 21.85,
        "avg_cost": 9.96,
        "avg_output_tokens": 1174.6,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.225,
            "policy_compliance": 0.8463,
            "efficiency_score": 0.1366,
            "total_reward": 0.2523,
            "avg_cost": 9.96,
            "avg_output_tokens": 1112.1
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.275,
            "policy_compliance": 0.8938,
            "efficiency_score": 0.181,
            "total_reward": 0.3128,
            "avg_cost": 9.96,
            "avg_output_tokens": 1237.2
          }
        },
        "task_success_ci95": {
          "low": 0.1625,
          "high": 0.35
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-RL",
        "label": "BudgetOps-Qwen3.5-9B-RL (Dr.GRPO Full, r=32) [ood_transfer]",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.2375,
        "strict_compliance_rate": 0.5,
        "policy_compliance": 0.78,
        "efficiency_score": 0.1537,
        "total_reward": 0.2694,
        "avg_steps": 23.16,
        "avg_cost": 9.4,
        "avg_output_tokens": 1255.0,
        "by_difficulty": {
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.2,
            "policy_compliance": 0.825,
            "efficiency_score": 0.1327,
            "total_reward": 0.2446,
            "avg_cost": 9.54,
            "avg_output_tokens": 1296.6
          },
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.275,
            "policy_compliance": 0.735,
            "efficiency_score": 0.1746,
            "total_reward": 0.2942,
            "avg_cost": 9.26,
            "avg_output_tokens": 1213.4
          }
        },
        "adapter_repo": "/content/grpo_final_adapter",
        "ood_gap": -0.2444,
        "task_success_ci95": {
          "low": 0.15,
          "high": 0.3375
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-GRPO-tool_only",
        "label": "BudgetOps-Qwen3.5-4B-GRPO (Stage-2 Dr.GRPO tool_only Ablation, ood_transfer)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.2,
        "strict_compliance_rate": 0.5125,
        "policy_compliance": 0.8431,
        "efficiency_score": 0.1293,
        "total_reward": 0.2458,
        "ood_gap": -0.1392,
        "avg_steps": 20.88,
        "avg_cost": 10.07,
        "avg_output_tokens": 1143.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.15,
            "policy_compliance": 0.8387,
            "efficiency_score": 0.0956,
            "total_reward": 0.2047,
            "avg_cost": 10.1,
            "avg_output_tokens": 1051.3
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.25,
            "policy_compliance": 0.8475,
            "efficiency_score": 0.163,
            "total_reward": 0.2869,
            "avg_cost": 10.05,
            "avg_output_tokens": 1234.8
          }
        },
        "task_success_ci95": {
          "low": 0.1125,
          "high": 0.2875
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-SFT",
        "label": "BudgetOps-Qwen3.5-9B-SFT (Stage-1 VoI SFT, r=32) [ood_transfer]",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.175,
        "strict_compliance_rate": 0.4875,
        "policy_compliance": 0.7406,
        "efficiency_score": 0.1117,
        "total_reward": 0.2088,
        "avg_steps": 22.38,
        "avg_cost": 9.69,
        "avg_output_tokens": 1208.2,
        "by_difficulty": {
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.15,
            "policy_compliance": 0.8488,
            "efficiency_score": 0.1039,
            "total_reward": 0.2083,
            "avg_cost": 9.66,
            "avg_output_tokens": 1242.2
          },
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.2,
            "policy_compliance": 0.6325,
            "efficiency_score": 0.1196,
            "total_reward": 0.2093,
            "avg_cost": 9.72,
            "avg_output_tokens": 1174.3
          }
        },
        "adapter_repo": "/content/sft_9b_r32_out/final_adapter",
        "ood_gap": -0.1181,
        "task_success_ci95": {
          "low": 0.1,
          "high": 0.2625
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-SFT",
        "label": "BudgetOps-Qwen3.5-4B-SFT (Stage-1 VoI SFT, ood_transfer)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.175,
        "strict_compliance_rate": 0.6,
        "policy_compliance": 0.8162,
        "efficiency_score": 0.0972,
        "total_reward": 0.1952,
        "ood_gap": -0.0534,
        "avg_steps": 21.73,
        "avg_cost": 10.06,
        "avg_output_tokens": 1160.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.2,
            "policy_compliance": 0.8225,
            "efficiency_score": 0.097,
            "total_reward": 0.1876,
            "avg_cost": 9.7,
            "avg_output_tokens": 1096.6
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.15,
            "policy_compliance": 0.81,
            "efficiency_score": 0.0974,
            "total_reward": 0.2029,
            "avg_cost": 10.42,
            "avg_output_tokens": 1223.7
          }
        },
        "task_success_ci95": {
          "low": 0.1,
          "high": 0.2625
        }
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol (ood_transfer, effort=high)",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.1,
        "task_success_ci95": {
          "low": 0.0375,
          "high": 0.1625
        },
        "strict_compliance_rate": 0.975,
        "policy_compliance": 0.9912,
        "efficiency_score": 0.0866,
        "total_reward": 0.1858,
        "total_reward_ci95": {
          "low": 0.1318,
          "high": 0.2411
        },
        "ood_gap": -0.4065,
        "avg_steps": 17.25,
        "avg_cost": 9.13,
        "avg_output_tokens": 2981.9,
        "avg_inference_usd": 0.230664,
        "total_inference_usd": 18.453152,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 91.533152,
        "cost_per_solved_usd": 11.441644,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.15,
            "policy_compliance": 0.9912,
            "efficiency_score": 0.1287,
            "total_reward": 0.2288,
            "avg_cost": 9.12,
            "avg_output_tokens": 2640.4
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.05,
            "policy_compliance": 0.9912,
            "efficiency_score": 0.0445,
            "total_reward": 0.1427,
            "avg_cost": 9.14,
            "avg_output_tokens": 3323.4
          }
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2 (ood_transfer, effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.075,
        "task_success_ci95": {
          "low": 0.025,
          "high": 0.1375
        },
        "strict_compliance_rate": 0.925,
        "policy_compliance": 0.9675,
        "efficiency_score": 0.0615,
        "total_reward": 0.1609,
        "total_reward_ci95": {
          "low": 0.1166,
          "high": 0.2145
        },
        "ood_gap": -0.3847,
        "avg_steps": 21.1,
        "avg_cost": 9.85,
        "avg_output_tokens": 25343.3,
        "avg_inference_usd": 2.093778,
        "total_inference_usd": 167.502241,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 246.337241,
        "cost_per_solved_usd": 41.056207,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.125,
            "policy_compliance": 0.9825,
            "efficiency_score": 0.101,
            "total_reward": 0.2048,
            "avg_cost": 9.8,
            "avg_output_tokens": 21734.4
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "policy_compliance": 0.9525,
            "efficiency_score": 0.0219,
            "total_reward": 0.117,
            "avg_cost": 9.91,
            "avg_output_tokens": 28952.2
          }
        }
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5 (ood_transfer, effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0375,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0875
        },
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.0324,
        "total_reward": 0.1325,
        "total_reward_ci95": {
          "low": 0.1,
          "high": 0.1744
        },
        "ood_gap": -0.4342,
        "avg_steps": 18.61,
        "avg_cost": 9.36,
        "avg_output_tokens": 9024.3,
        "avg_inference_usd": 0.30586,
        "total_inference_usd": 24.468785,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 99.343785,
        "cost_per_solved_usd": 33.114595,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.05,
            "policy_compliance": 1.0,
            "efficiency_score": 0.0455,
            "total_reward": 0.1439,
            "avg_cost": 9.09,
            "avg_output_tokens": 8177.9
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "policy_compliance": 1.0,
            "efficiency_score": 0.0193,
            "total_reward": 0.1211,
            "avg_cost": 9.63,
            "avg_output_tokens": 9870.7
          }
        }
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5 (ood_transfer, effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0125,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0375
        },
        "strict_compliance_rate": 0.9375,
        "policy_compliance": 0.9575,
        "efficiency_score": 0.0098,
        "total_reward": 0.1063,
        "total_reward_ci95": {
          "low": 0.0924,
          "high": 0.1302
        },
        "ood_gap": -0.2764,
        "avg_steps": 21.2,
        "avg_cost": 9.67,
        "avg_output_tokens": 19848.6,
        "avg_inference_usd": 0.023918,
        "total_inference_usd": 1.913409,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 79.268409,
        "cost_per_solved_usd": 79.268409,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "policy_compliance": 0.97,
            "efficiency_score": 0.0195,
            "total_reward": 0.1181,
            "avg_cost": 9.57,
            "avg_output_tokens": 17321.2
          },
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.945,
            "efficiency_score": 0.0,
            "total_reward": 0.0945,
            "avg_cost": 9.77,
            "avg_output_tokens": 22376.0
          }
        }
      },
      {
        "model_id": "Qwen3.5-4B-base",
        "label": "Qwen/Qwen3.5-4B (Zero-Shot Base, native <think>) [ood_transfer]",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.8625,
        "policy_compliance": 0.9244,
        "efficiency_score": 0.0,
        "total_reward": 0.0924,
        "avg_steps": 20.51,
        "avg_cost": 7.75,
        "avg_output_tokens": 3263.5,
        "by_difficulty": {
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8975,
            "efficiency_score": 0.0,
            "total_reward": 0.0898,
            "avg_cost": 8.04,
            "avg_output_tokens": 3479.0
          },
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9512,
            "efficiency_score": 0.0,
            "total_reward": 0.0951,
            "avg_cost": 7.46,
            "avg_output_tokens": 3048.1
          }
        },
        "ood_gap": -0.0117,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        }
      },
      {
        "model_id": "Qwen3.5-9B-base",
        "label": "Qwen/Qwen3.5-9B (Zero-Shot Base, native <think>) [ood_transfer]",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.7,
        "policy_compliance": 0.7706,
        "efficiency_score": 0.0,
        "total_reward": 0.0771,
        "avg_steps": 22.0,
        "avg_cost": 8.4,
        "avg_output_tokens": 3387.9,
        "by_difficulty": {
          "ood_hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.7463,
            "efficiency_score": 0.0,
            "total_reward": 0.0746,
            "avg_cost": 8.09,
            "avg_output_tokens": 3947.6
          },
          "ood_medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.795,
            "efficiency_score": 0.0,
            "total_reward": 0.0795,
            "avg_cost": 8.71,
            "avg_output_tokens": 2828.3
          }
        },
        "ood_gap": -0.0041,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        }
      },
      {
        "model_id": "baseline-always-escalate",
        "label": "Cowardly Always-Escalate Baseline",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.6,
        "efficiency_score": 0.0,
        "total_reward": 0.06,
        "total_reward_ci95": {
          "low": 0.06,
          "high": 0.06
        },
        "avg_steps": 3.0,
        "avg_cost": 0.8
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.6,
        "efficiency_score": 0.0,
        "total_reward": 0.06,
        "total_reward_ci95": {
          "low": 0.06,
          "high": 0.06
        },
        "avg_steps": 1.0,
        "avg_cost": 0.0
      },
      {
        "model_id": "baseline-verbose-scanner",
        "label": "Verbose Deep-Trace Scanner (High Cost)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.4125,
        "efficiency_score": 0.0,
        "total_reward": 0.0412,
        "total_reward_ci95": {
          "low": 0.0354,
          "high": 0.0471
        },
        "avg_steps": 12.18,
        "avg_cost": 6.68
      },
      {
        "model_id": "baseline-naive-1hop",
        "label": "Naive 1-Hop Agent (No Runbook/Params)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.3563,
        "efficiency_score": 0.0,
        "total_reward": 0.0356,
        "total_reward_ci95": {
          "low": 0.0295,
          "high": 0.0418
        },
        "avg_steps": 6.5,
        "avg_cost": 5.25
      },
      {
        "model_id": "baseline-brute-force",
        "label": "Adversarial Brute-Force (No Logs)",
        "product_slug": "budget-ops-env",
        "split": "ood_transfer",
        "episodes": 80,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.0,
        "efficiency_score": 0.0,
        "total_reward": 0.0,
        "total_reward_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "avg_steps": 7.1,
        "avg_cost": 10.97
      },
      {
        "model_id": "oracle-upper-bound",
        "label": "Oracle Upper Bound (Optimal VoI + Policy)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "avg_steps": 11.72,
        "avg_cost": 6.07
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra (effort=high)",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.6333,
        "task_success_ci95": {
          "low": 0.55,
          "high": 0.7167
        },
        "strict_compliance_rate": 0.95,
        "policy_compliance": 0.9838,
        "efficiency_score": 0.5791,
        "total_reward": 0.6548,
        "total_reward_ci95": {
          "low": 0.5781,
          "high": 0.7303
        },
        "avg_steps": 14.57,
        "avg_cost": 7.45,
        "avg_output_tokens": 986.5,
        "avg_inference_usd": 0.461589,
        "total_inference_usd": 55.390632,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 144.735632,
        "cost_per_solved_usd": 1.904416,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 6.21,
            "avg_output_tokens": 378.6
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.9,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8508,
            "total_reward": 0.8977,
            "avg_cost": 6.38,
            "avg_output_tokens": 508.4
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.2667,
            "policy_compliance": 0.965,
            "efficiency_score": 0.1811,
            "total_reward": 0.3151,
            "avg_cost": 8.66,
            "avg_output_tokens": 1617.6
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.3667,
            "policy_compliance": 0.97,
            "efficiency_score": 0.2845,
            "total_reward": 0.4065,
            "avg_cost": 8.54,
            "avg_output_tokens": 1441.4
          }
        }
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol (effort=high)",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.5583,
        "task_success_ci95": {
          "low": 0.475,
          "high": 0.6419
        },
        "strict_compliance_rate": 0.95,
        "policy_compliance": 0.99,
        "efficiency_score": 0.5216,
        "total_reward": 0.5923,
        "total_reward_ci95": {
          "low": 0.517,
          "high": 0.669
        },
        "avg_steps": 13.54,
        "avg_cost": 7.59,
        "avg_output_tokens": 1934.7,
        "avg_inference_usd": 0.157259,
        "total_inference_usd": 18.8711,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 109.9861,
        "cost_per_solved_usd": 1.641584,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9961,
            "total_reward": 0.999,
            "avg_cost": 6.27,
            "avg_output_tokens": 550.0
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.9667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.903,
            "total_reward": 0.9541,
            "avg_cost": 6.5,
            "avg_output_tokens": 944.7
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.1667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.1103,
            "total_reward": 0.2359,
            "avg_cost": 8.68,
            "avg_output_tokens": 3001.7
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.1,
            "policy_compliance": 0.96,
            "efficiency_score": 0.0771,
            "total_reward": 0.1803,
            "avg_cost": 8.93,
            "avg_output_tokens": 3242.3
          }
        }
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5 (effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.525,
        "task_success_ci95": {
          "low": 0.4333,
          "high": 0.6083
        },
        "strict_compliance_rate": 0.9917,
        "policy_compliance": 0.9971,
        "efficiency_score": 0.5049,
        "total_reward": 0.5667,
        "total_reward_ci95": {
          "low": 0.4872,
          "high": 0.642
        },
        "avg_steps": 14.37,
        "avg_cost": 7.56,
        "avg_output_tokens": 5009.2,
        "avg_inference_usd": 0.177581,
        "total_inference_usd": 21.30972,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 112.01972,
        "cost_per_solved_usd": 1.778091,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9949,
            "total_reward": 0.9987,
            "avg_cost": 5.59,
            "avg_output_tokens": 2089.3
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.9667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8839,
            "total_reward": 0.9543,
            "avg_cost": 6.78,
            "avg_output_tokens": 2424.5
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.0333,
            "policy_compliance": 0.9883,
            "efficiency_score": 0.0325,
            "total_reward": 0.1281,
            "avg_cost": 8.89,
            "avg_output_tokens": 7675.1
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.1,
            "policy_compliance": 1.0,
            "efficiency_score": 0.1082,
            "total_reward": 0.1858,
            "avg_cost": 8.98,
            "avg_output_tokens": 7848.1
          }
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2 (effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.5083,
        "task_success_ci95": {
          "low": 0.425,
          "high": 0.6
        },
        "strict_compliance_rate": 0.9833,
        "policy_compliance": 0.9942,
        "efficiency_score": 0.4629,
        "total_reward": 0.5456,
        "total_reward_ci95": {
          "low": 0.4708,
          "high": 0.6247
        },
        "avg_steps": 15.49,
        "avg_cost": 7.69,
        "avg_output_tokens": 16678.9,
        "avg_inference_usd": 1.31497,
        "total_inference_usd": 157.796406,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 250.036406,
        "cost_per_solved_usd": 4.098957,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9414,
            "total_reward": 0.9853,
            "avg_cost": 6.51,
            "avg_output_tokens": 2472.1
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.9,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8229,
            "total_reward": 0.8907,
            "avg_cost": 6.69,
            "avg_output_tokens": 4980.4
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.1,
            "policy_compliance": 0.9883,
            "efficiency_score": 0.0658,
            "total_reward": 0.1803,
            "avg_cost": 8.57,
            "avg_output_tokens": 29237.0
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.0333,
            "policy_compliance": 0.9883,
            "efficiency_score": 0.0215,
            "total_reward": 0.1259,
            "avg_cost": 8.98,
            "avg_output_tokens": 30026.2
          }
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-RL",
        "label": "BudgetOps-Qwen3.5-9B-RL (Dr.GRPO Full, r=32)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.525,
        "strict_compliance_rate": 0.4833,
        "policy_compliance": 0.8179,
        "efficiency_score": 0.3969,
        "total_reward": 0.5138,
        "avg_steps": 17.31,
        "avg_cost": 7.79,
        "avg_output_tokens": 920.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.3667,
            "policy_compliance": 0.825,
            "efficiency_score": 0.2338,
            "total_reward": 0.377,
            "avg_cost": 8.53,
            "avg_output_tokens": 1213.5
          },
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.9333,
            "policy_compliance": 0.905,
            "efficiency_score": 0.7918,
            "total_reward": 0.8696,
            "avg_cost": 6.71,
            "avg_output_tokens": 602.1
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.2667,
            "policy_compliance": 0.7133,
            "efficiency_score": 0.1629,
            "total_reward": 0.2831,
            "avg_cost": 8.54,
            "avg_output_tokens": 1054.2
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.5333,
            "policy_compliance": 0.8283,
            "efficiency_score": 0.3991,
            "total_reward": 0.5255,
            "avg_cost": 7.37,
            "avg_output_tokens": 811.3
          }
        },
        "adapter_repo": "/content/grpo_final_adapter",
        "task_success_ci95": {
          "low": 0.4333,
          "high": 0.6167
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-RL",
        "label": "BudgetOps-Qwen3.5-4B-RL (Stage-2 Online Efficiency-Dr.GRPO)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.4,
        "strict_compliance_rate": 0.5667,
        "policy_compliance": 0.8275,
        "efficiency_score": 0.3141,
        "total_reward": 0.4192,
        "avg_steps": 17.32,
        "avg_cost": 7.9,
        "avg_output_tokens": 914.8,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.7667,
            "policy_compliance": 0.8683,
            "efficiency_score": 0.7049,
            "total_reward": 0.7584,
            "avg_cost": 6.81,
            "avg_output_tokens": 600.3
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.3667,
            "policy_compliance": 0.7867,
            "efficiency_score": 0.2647,
            "total_reward": 0.3802,
            "avg_cost": 8.04,
            "avg_output_tokens": 844.1
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.2,
            "policy_compliance": 0.8267,
            "efficiency_score": 0.1229,
            "total_reward": 0.2419,
            "avg_cost": 8.62,
            "avg_output_tokens": 1028.9
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.2667,
            "policy_compliance": 0.8283,
            "efficiency_score": 0.1638,
            "total_reward": 0.2964,
            "avg_cost": 8.14,
            "avg_output_tokens": 1185.9
          }
        },
        "task_success_ci95": {
          "low": 0.3167,
          "high": 0.4917
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-GRPO-acc_only",
        "label": "BudgetOps-Qwen3.5-4B-GRPO (Stage-2 Dr.GRPO acc_only Ablation, no efficiency shaping)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.3667,
        "strict_compliance_rate": 0.5833,
        "policy_compliance": 0.8371,
        "efficiency_score": 0.2811,
        "total_reward": 0.3867,
        "avg_steps": 17.32,
        "avg_cost": 8.09,
        "avg_output_tokens": 918.3,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.6,
            "policy_compliance": 0.7633,
            "efficiency_score": 0.5472,
            "total_reward": 0.6009,
            "avg_cost": 8.06,
            "avg_output_tokens": 664.9
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.4333,
            "policy_compliance": 0.82,
            "efficiency_score": 0.3093,
            "total_reward": 0.4221,
            "avg_cost": 7.7,
            "avg_output_tokens": 814.4
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.1333,
            "policy_compliance": 0.8967,
            "efficiency_score": 0.0864,
            "total_reward": 0.1972,
            "avg_cost": 8.2,
            "avg_output_tokens": 1005.0
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.3,
            "policy_compliance": 0.8683,
            "efficiency_score": 0.1817,
            "total_reward": 0.3265,
            "avg_cost": 8.41,
            "avg_output_tokens": 1188.8
          }
        },
        "task_success_ci95": {
          "low": 0.2833,
          "high": 0.4583
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-GRPO-tool_only",
        "label": "BudgetOps-Qwen3.5-4B-GRPO (Stage-2 Dr.GRPO tool_only Ablation, VoI tool-credit shaping only)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.3583,
        "strict_compliance_rate": 0.525,
        "policy_compliance": 0.8454,
        "efficiency_score": 0.282,
        "total_reward": 0.385,
        "avg_steps": 16.92,
        "avg_cost": 7.77,
        "avg_output_tokens": 896.9,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.8,
            "policy_compliance": 0.87,
            "efficiency_score": 0.7031,
            "total_reward": 0.776,
            "avg_cost": 6.73,
            "avg_output_tokens": 610.1
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.3667,
            "policy_compliance": 0.785,
            "efficiency_score": 0.2585,
            "total_reward": 0.3777,
            "avg_cost": 7.75,
            "avg_output_tokens": 852.0
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.1333,
            "policy_compliance": 0.8783,
            "efficiency_score": 0.0843,
            "total_reward": 0.1948,
            "avg_cost": 8.05,
            "avg_output_tokens": 989.4
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.1333,
            "policy_compliance": 0.8483,
            "efficiency_score": 0.0821,
            "total_reward": 0.1913,
            "avg_cost": 8.55,
            "avg_output_tokens": 1136.0
          }
        },
        "task_success_ci95": {
          "low": 0.275,
          "high": 0.45
        }
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5 (effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.35,
        "task_success_ci95": {
          "low": 0.2667,
          "high": 0.4333
        },
        "strict_compliance_rate": 0.9417,
        "policy_compliance": 0.9796,
        "efficiency_score": 0.2308,
        "total_reward": 0.3827,
        "total_reward_ci95": {
          "low": 0.315,
          "high": 0.451
        },
        "avg_steps": 17.48,
        "avg_cost": 8.66,
        "avg_output_tokens": 13913.7,
        "avg_inference_usd": 0.016725,
        "total_inference_usd": 2.007028,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 105.907028,
        "cost_per_solved_usd": 2.521596,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.9833,
            "efficiency_score": 0.4092,
            "total_reward": 0.634,
            "avg_cost": 8.89,
            "avg_output_tokens": 8168.8
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.6333,
            "policy_compliance": 0.96,
            "efficiency_score": 0.4463,
            "total_reward": 0.6175,
            "avg_cost": 7.99,
            "avg_output_tokens": 10816.5
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9867,
            "efficiency_score": 0.0,
            "total_reward": 0.0987,
            "avg_cost": 8.88,
            "avg_output_tokens": 16561.2
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.1,
            "policy_compliance": 0.9883,
            "efficiency_score": 0.0678,
            "total_reward": 0.1808,
            "avg_cost": 8.88,
            "avg_output_tokens": 20108.3
          }
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-SFT",
        "label": "BudgetOps-Qwen3.5-9B-SFT (Stage-1 VoI SFT, r=32)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.4167,
        "strict_compliance_rate": 0.4333,
        "policy_compliance": 0.7033,
        "efficiency_score": 0.275,
        "total_reward": 0.3269,
        "avg_steps": 16.94,
        "avg_cost": 7.8,
        "avg_output_tokens": 905.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.3,
            "policy_compliance": 0.8067,
            "efficiency_score": 0.188,
            "total_reward": 0.3057,
            "avg_cost": 8.59,
            "avg_output_tokens": 1209.6
          },
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.7667,
            "policy_compliance": 0.6017,
            "efficiency_score": 0.509,
            "total_reward": 0.44,
            "avg_cost": 6.94,
            "avg_output_tokens": 556.5
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.7,
            "efficiency_score": 0.099,
            "total_reward": 0.1858,
            "avg_cost": 8.36,
            "avg_output_tokens": 1060.0
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.4333,
            "policy_compliance": 0.705,
            "efficiency_score": 0.3041,
            "total_reward": 0.3762,
            "avg_cost": 7.29,
            "avg_output_tokens": 793.9
          }
        },
        "adapter_repo": "/content/sft_9b_r32_out/final_adapter",
        "task_success_ci95": {
          "low": 0.3333,
          "high": 0.5083
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-SFT",
        "label": "BudgetOps-Qwen3.5-4B-SFT (Stage-1 VoI SFT)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.3167,
        "strict_compliance_rate": 0.475,
        "policy_compliance": 0.7125,
        "efficiency_score": 0.1974,
        "total_reward": 0.2486,
        "avg_steps": 16.93,
        "avg_cost": 8.15,
        "avg_output_tokens": 887.4,
        "by_difficulty": {
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.6,
            "policy_compliance": 0.535,
            "efficiency_score": 0.3919,
            "total_reward": 0.3315,
            "avg_cost": 7.55,
            "avg_output_tokens": 614.5
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.3667,
            "policy_compliance": 0.615,
            "efficiency_score": 0.2209,
            "total_reward": 0.27,
            "avg_cost": 7.83,
            "avg_output_tokens": 809.4
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.0667,
            "policy_compliance": 0.8633,
            "efficiency_score": 0.0455,
            "total_reward": 0.141,
            "avg_cost": 8.63,
            "avg_output_tokens": 972.5
          },
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.2333,
            "policy_compliance": 0.8367,
            "efficiency_score": 0.1313,
            "total_reward": 0.252,
            "avg_cost": 8.6,
            "avg_output_tokens": 1153.4
          }
        },
        "task_success_ci95": {
          "low": 0.2333,
          "high": 0.4
        }
      },
      {
        "model_id": "baseline-verbose-scanner",
        "label": "Verbose Deep-Trace Scanner (High Cost)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.3417,
        "task_success_ci95": {
          "low": 0.2583,
          "high": 0.425
        },
        "policy_compliance": 0.1613,
        "efficiency_score": 0.0305,
        "total_reward": 0.1559,
        "total_reward_ci95": {
          "low": 0.1196,
          "high": 0.1944
        },
        "avg_steps": 11.42,
        "avg_cost": 5.98
      },
      {
        "model_id": "Qwen3.5-4B-base",
        "label": "Qwen/Qwen3.5-4B (Zero-Shot Base, native <think>)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.0167,
        "strict_compliance_rate": 0.825,
        "policy_compliance": 0.9079,
        "efficiency_score": 0.01,
        "total_reward": 0.1041,
        "avg_steps": 17.02,
        "avg_cost": 6.92,
        "avg_output_tokens": 3110.2,
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9383,
            "efficiency_score": 0.0,
            "total_reward": 0.0938,
            "avg_cost": 7.03,
            "avg_output_tokens": 3909.3
          },
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.0667,
            "policy_compliance": 0.905,
            "efficiency_score": 0.0399,
            "total_reward": 0.1438,
            "avg_cost": 7.61,
            "avg_output_tokens": 2196.8
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8233,
            "efficiency_score": 0.0,
            "total_reward": 0.0823,
            "avg_cost": 6.86,
            "avg_output_tokens": 3478.5
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.965,
            "efficiency_score": 0.0,
            "total_reward": 0.0965,
            "avg_cost": 6.19,
            "avg_output_tokens": 2856.3
          }
        },
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0417
        }
      },
      {
        "model_id": "Qwen3.5-9B-base",
        "label": "Qwen/Qwen3.5-9B (Zero-Shot Base, native <think>)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.0083,
        "strict_compliance_rate": 0.5833,
        "policy_compliance": 0.7429,
        "efficiency_score": 0.0061,
        "total_reward": 0.0812,
        "avg_steps": 15.31,
        "avg_cost": 7.57,
        "avg_output_tokens": 2547.4,
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.7083,
            "efficiency_score": 0.0,
            "total_reward": 0.0708,
            "avg_cost": 7.88,
            "avg_output_tokens": 3921.2
          },
          "easy": {
            "episodes": 30,
            "task_success_rate": 0.0333,
            "policy_compliance": 0.8133,
            "efficiency_score": 0.0246,
            "total_reward": 0.1091,
            "avg_cost": 9.48,
            "avg_output_tokens": 2022.1
          },
          "hard": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.7133,
            "efficiency_score": 0.0,
            "total_reward": 0.0713,
            "avg_cost": 5.28,
            "avg_output_tokens": 2088.5
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.7367,
            "efficiency_score": 0.0,
            "total_reward": 0.0737,
            "avg_cost": 7.63,
            "avg_output_tokens": 2157.8
          }
        },
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.025
        }
      },
      {
        "model_id": "baseline-always-escalate",
        "label": "Cowardly Always-Escalate Baseline",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.6,
        "efficiency_score": 0.0,
        "total_reward": 0.06,
        "total_reward_ci95": {
          "low": 0.06,
          "high": 0.06
        },
        "avg_steps": 3.0,
        "avg_cost": 0.8
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.6,
        "efficiency_score": 0.0,
        "total_reward": 0.06,
        "total_reward_ci95": {
          "low": 0.06,
          "high": 0.06
        },
        "avg_steps": 1.0,
        "avg_cost": 0.0
      },
      {
        "model_id": "baseline-naive-1hop",
        "label": "Naive 1-Hop Agent (No Runbook/Params)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.2542,
        "efficiency_score": 0.0,
        "total_reward": 0.0254,
        "total_reward_ci95": {
          "low": 0.0208,
          "high": 0.0298
        },
        "avg_steps": 6.0,
        "avg_cost": 4.5
      },
      {
        "model_id": "baseline-brute-force",
        "label": "Adversarial Brute-Force (No Logs)",
        "product_slug": "budget-ops-env",
        "split": "public_eval",
        "episodes": 120,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.0,
        "efficiency_score": 0.0,
        "total_reward": 0.0,
        "total_reward_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "avg_steps": 6.68,
        "avg_cost": 10.25
      },
      {
        "model_id": "Qwen3.5-9B-base",
        "arm_id": "qwen35_9b_base",
        "label": "Qwen3.5-9B (Zero-Shot Base, BF16)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.8648,
        "task_success_rate": 0.8667,
        "policy_compliance": 1.0,
        "efficiency_score": 0.7206,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 1.0,
        "external_bfcl_abstention": 1.0,
        "humaneval_pass_rate": 0.925,
        "math_combined_pass_rate": 0.35,
        "mmlu_pro_pass_rate": 0.125,
        "ifeval_strict_pass_rate": 0.075,
        "human_it_en_chat_pass_rate": 0.75,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.9333,
            "efficiency_score": 0.6638,
            "policy_compliance": 1.0
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.8,
            "efficiency_score": 0.7773,
            "policy_compliance": 1.0
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-RL",
        "arm_id": "budgetops_9b_rl_r32_bf16",
        "label": "BudgetOps-Qwen3.5-9B-RL (Dr.GRPO Full r=32, BF16)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.7094,
        "task_success_rate": 0.6667,
        "policy_compliance": 1.0,
        "efficiency_score": 0.6182,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 0.9167,
        "external_bfcl_abstention": 0.75,
        "humaneval_pass_rate": 0.925,
        "math_combined_pass_rate": 0.4,
        "mmlu_pro_pass_rate": 0.15,
        "ifeval_strict_pass_rate": 0.15,
        "human_it_en_chat_pass_rate": 0.8,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.5333,
            "efficiency_score": 0.4365,
            "policy_compliance": 1.0
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.8,
            "efficiency_score": 0.8,
            "policy_compliance": 1.0
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-RL-Q4_K_M",
        "arm_id": "budgetops_4b_rl_q4km_gguf",
        "label": "BudgetOps-Qwen3.5-4B-RL (GGUF Q4_K_M 2.61 GB, llama-server)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.6099,
        "task_success_rate": 0.5667,
        "policy_compliance": 0.9334,
        "efficiency_score": 0.4879,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 0.9583,
        "external_bfcl_abstention": 1.0,
        "humaneval_pass_rate": 0.6,
        "math_combined_pass_rate": 0.3875,
        "mmlu_pro_pass_rate": 0.15,
        "ifeval_strict_pass_rate": 0.225,
        "human_it_en_chat_pass_rate": 0.55,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.5333,
            "efficiency_score": 0.4175,
            "policy_compliance": 1.0
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.6,
            "efficiency_score": 0.5584,
            "policy_compliance": 0.8667
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-SFT",
        "arm_id": "budgetops_9b_sft_r32_bf16",
        "label": "BudgetOps-Qwen3.5-9B-SFT (Stage-1 SFT r=32, BF16)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.593,
        "task_success_rate": 0.5333,
        "policy_compliance": 0.9667,
        "efficiency_score": 0.4982,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 0.9167,
        "external_bfcl_abstention": 0.75,
        "humaneval_pass_rate": 0.875,
        "math_combined_pass_rate": 0.4125,
        "mmlu_pro_pass_rate": 0.225,
        "ifeval_strict_pass_rate": 0.15,
        "human_it_en_chat_pass_rate": 0.85,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.2667,
            "efficiency_score": 0.1964,
            "policy_compliance": 0.9333
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.8,
            "efficiency_score": 0.8,
            "policy_compliance": 1.0
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-SFT",
        "arm_id": "budgetops_4b_sft",
        "label": "BudgetOps-Qwen3.5-4B-SFT (Stage-1 SFT, BF16)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.5811,
        "task_success_rate": 0.5333,
        "policy_compliance": 0.8667,
        "efficiency_score": 0.5185,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 1.0,
        "external_bfcl_abstention": 1.0,
        "humaneval_pass_rate": 0.875,
        "math_combined_pass_rate": 0.3875,
        "mmlu_pro_pass_rate": 0.175,
        "ifeval_strict_pass_rate": 0.175,
        "human_it_en_chat_pass_rate": 0.7,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.4,
            "efficiency_score": 0.3926,
            "policy_compliance": 0.9333
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.6667,
            "efficiency_score": 0.6444,
            "policy_compliance": 0.8
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-RL",
        "arm_id": "budgetops_4b_rl_bf16",
        "label": "BudgetOps-Qwen3.5-4B-RL (Dr.GRPO Full, BF16)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.5054,
        "task_success_rate": 0.4333,
        "policy_compliance": 0.9334,
        "efficiency_score": 0.4138,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 1.0,
        "external_bfcl_abstention": 1.0,
        "humaneval_pass_rate": 0.85,
        "math_combined_pass_rate": 0.3625,
        "mmlu_pro_pass_rate": 0.175,
        "ifeval_strict_pass_rate": 0.15,
        "human_it_en_chat_pass_rate": 0.6,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.3333,
            "efficiency_score": 0.2944,
            "policy_compliance": 1.0
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.5333,
            "efficiency_score": 0.5333,
            "policy_compliance": 0.8667
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "Qwen3.5-4B-base",
        "arm_id": "qwen35_4b_base",
        "label": "Qwen3.5-4B (Zero-Shot Base, BF16)",
        "split": "real_world_zero_wrapper",
        "episodes": 30,
        "total_tasks_evaluated": 274,
        "total_reward": 0.3177,
        "task_success_rate": 0.2,
        "policy_compliance": 1.0,
        "efficiency_score": 0.1847,
        "spurious_tool_leak_rate": 0.0,
        "external_bfcl_accuracy": 1.0,
        "external_bfcl_abstention": 1.0,
        "humaneval_pass_rate": 0.95,
        "math_combined_pass_rate": 0.2,
        "mmlu_pro_pass_rate": 0.175,
        "ifeval_strict_pass_rate": 0.025,
        "human_it_en_chat_pass_rate": 0.7,
        "by_difficulty": {
          "repo_debug_gym": {
            "episodes": 15,
            "task_success_rate": 0.0667,
            "efficiency_score": 0.0361,
            "policy_compliance": 1.0
          },
          "sql_triage_gym": {
            "episodes": 15,
            "task_success_rate": 0.3333,
            "efficiency_score": 0.3333,
            "policy_compliance": 1.0
          }
        },
        "product_slug": "budget-ops-env"
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol (unseen_tools_nl, effort=high)",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "task_success_rate": 0.8333,
        "task_success_ci95": {
          "low": 0.6667,
          "high": 0.9583
        },
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.6612,
        "total_reward": 0.807,
        "total_reward_ci95": {
          "low": 0.6656,
          "high": 0.9185
        },
        "avg_steps": 16.0,
        "avg_cost": 7.21,
        "avg_output_tokens": 2163.8,
        "avg_inference_usd": 0.228138,
        "total_inference_usd": 5.475312,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 22.775312,
        "cost_per_solved_usd": 1.138766,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9109,
            "total_reward": 0.9777,
            "avg_cost": 6.63,
            "avg_output_tokens": 899.8
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7111,
            "total_reward": 0.8194,
            "avg_cost": 6.42,
            "avg_output_tokens": 1485.7
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4367,
            "total_reward": 0.6425,
            "avg_cost": 8.23,
            "avg_output_tokens": 3336.3
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 1.0,
            "efficiency_score": 0.5863,
            "total_reward": 0.7882,
            "avg_cost": 7.54,
            "avg_output_tokens": 2933.5
          }
        }
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra (unseen_tools_nl, effort=high)",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "task_success_rate": 0.75,
        "task_success_ci95": {
          "low": 0.5833,
          "high": 0.9167
        },
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.6264,
        "total_reward": 0.7441,
        "total_reward_ci95": {
          "low": 0.5937,
          "high": 0.8878
        },
        "avg_steps": 15.62,
        "avg_cost": 7.11,
        "avg_output_tokens": 1035.8,
        "avg_inference_usd": 0.624992,
        "total_inference_usd": 14.999814,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 32.064814,
        "cost_per_solved_usd": 1.781379,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9373,
            "total_reward": 0.9843,
            "avg_cost": 6.47,
            "avg_output_tokens": 460.7
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 1.0,
            "efficiency_score": 0.6921,
            "total_reward": 0.8147,
            "avg_cost": 6.39,
            "avg_output_tokens": 751.3
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "policy_compliance": 1.0,
            "efficiency_score": 0.3573,
            "total_reward": 0.5143,
            "avg_cost": 8.25,
            "avg_output_tokens": 1536.8
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.519,
            "total_reward": 0.6631,
            "avg_cost": 7.33,
            "avg_output_tokens": 1394.2
          }
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2 (unseen_tools_nl, effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "task_success_rate": 0.625,
        "task_success_ci95": {
          "low": 0.4167,
          "high": 0.8333
        },
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.5027,
        "total_reward": 0.6319,
        "total_reward_ci95": {
          "low": 0.4576,
          "high": 0.8069
        },
        "avg_steps": 16.88,
        "avg_cost": 7.58,
        "avg_output_tokens": 14199.1,
        "avg_inference_usd": 1.325424,
        "total_inference_usd": 31.81018,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 49.99018,
        "cost_per_solved_usd": 3.332679,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8993,
            "total_reward": 0.9748,
            "avg_cost": 6.68,
            "avg_output_tokens": 2842.7
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 1.0,
            "efficiency_score": 0.6716,
            "total_reward": 0.8096,
            "avg_cost": 6.58,
            "avg_output_tokens": 6471.2
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.112,
            "total_reward": 0.2363,
            "avg_cost": 8.87,
            "avg_output_tokens": 22518.0
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "policy_compliance": 1.0,
            "efficiency_score": 0.3277,
            "total_reward": 0.5069,
            "avg_cost": 8.17,
            "avg_output_tokens": 24964.7
          }
        }
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5 (unseen_tools_nl, effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "task_success_rate": 0.5,
        "task_success_ci95": {
          "low": 0.2917,
          "high": 0.7083
        },
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.4021,
        "total_reward": 0.5255,
        "total_reward_ci95": {
          "low": 0.353,
          "high": 0.7004
        },
        "avg_steps": 15.96,
        "avg_cost": 7.84,
        "avg_output_tokens": 7622.0,
        "avg_inference_usd": 0.248003,
        "total_inference_usd": 5.952081,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 24.772081,
        "cost_per_solved_usd": 2.06434,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8451,
            "total_reward": 0.9613,
            "avg_cost": 7.15,
            "avg_output_tokens": 3072.7
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 1.0,
            "efficiency_score": 0.6557,
            "total_reward": 0.8056,
            "avg_cost": 6.86,
            "avg_output_tokens": 5398.0
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.0,
            "total_reward": 0.1,
            "avg_cost": 9.11,
            "avg_output_tokens": 10186.7
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.1075,
            "total_reward": 0.2352,
            "avg_cost": 8.25,
            "avg_output_tokens": 11830.7
          }
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-RL",
        "label": "BudgetOps-Qwen3.5-9B-RL (Dr.GRPO Full, r=32) [unseen_tools_nl]",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.5,
        "strict_compliance_rate": 0.5833,
        "policy_compliance": 0.8792,
        "efficiency_score": 0.3777,
        "total_reward": 0.5036,
        "avg_steps": 17.25,
        "avg_cost": 7.42,
        "avg_output_tokens": 973.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "policy_compliance": 0.95,
            "efficiency_score": 0.304,
            "total_reward": 0.4923,
            "avg_cost": 8.1,
            "avg_output_tokens": 1276.2
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "policy_compliance": 0.95,
            "efficiency_score": 0.8806,
            "total_reward": 0.9576,
            "avg_cost": 6.6,
            "avg_output_tokens": 623.3
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.3333,
            "policy_compliance": 0.8083,
            "efficiency_score": 0.2113,
            "total_reward": 0.3466,
            "avg_cost": 8.58,
            "avg_output_tokens": 1132.7
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.8083,
            "efficiency_score": 0.1147,
            "total_reward": 0.2178,
            "avg_cost": 6.42,
            "avg_output_tokens": 863.0
          }
        },
        "adapter_repo": "/content/grpo_final_adapter",
        "task_success_ci95": {
          "low": 0.2917,
          "high": 0.6677
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-RL",
        "label": "BudgetOps-Qwen3.5-4B-RL (Stage-2 Online Efficiency-Dr.GRPO, unseen_tools_nl)",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.5,
        "strict_compliance_rate": 0.625,
        "policy_compliance": 0.8917,
        "efficiency_score": 0.3688,
        "total_reward": 0.5017,
        "avg_steps": 17.08,
        "avg_cost": 7.87,
        "avg_output_tokens": 958.8,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 0.8667,
            "efficiency_score": 0.6891,
            "total_reward": 0.7893,
            "avg_cost": 7.54,
            "avg_output_tokens": 682.0
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.975,
            "efficiency_score": 0.4968,
            "total_reward": 0.6513,
            "avg_cost": 6.17,
            "avg_output_tokens": 823.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.8083,
            "efficiency_score": 0.0912,
            "total_reward": 0.2082,
            "avg_cost": 9.77,
            "avg_output_tokens": 1072.0
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.3333,
            "policy_compliance": 0.9167,
            "efficiency_score": 0.198,
            "total_reward": 0.3578,
            "avg_cost": 8.02,
            "avg_output_tokens": 1257.8
          }
        },
        "task_success_ci95": {
          "low": 0.2917,
          "high": 0.6677
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-9B-SFT",
        "label": "BudgetOps-Qwen3.5-9B-SFT (Stage-1 VoI SFT, r=32) [unseen_tools_nl]",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.5,
        "strict_compliance_rate": 0.5833,
        "policy_compliance": 0.8729,
        "efficiency_score": 0.3655,
        "total_reward": 0.479,
        "avg_steps": 17.0,
        "avg_cost": 7.23,
        "avg_output_tokens": 956.5,
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "policy_compliance": 0.95,
            "efficiency_score": 0.304,
            "total_reward": 0.4923,
            "avg_cost": 8.32,
            "avg_output_tokens": 1256.8
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "policy_compliance": 0.8667,
            "efficiency_score": 0.8099,
            "total_reward": 0.8441,
            "avg_cost": 6.52,
            "avg_output_tokens": 612.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.3333,
            "policy_compliance": 0.8667,
            "efficiency_score": 0.2334,
            "total_reward": 0.3617,
            "avg_cost": 7.65,
            "avg_output_tokens": 1095.8
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.8083,
            "efficiency_score": 0.1147,
            "total_reward": 0.2178,
            "avg_cost": 6.42,
            "avg_output_tokens": 860.7
          }
        },
        "adapter_repo": "/content/sft_9b_r32_out/final_adapter",
        "task_success_ci95": {
          "low": 0.2917,
          "high": 0.6677
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-SFT",
        "label": "BudgetOps-Qwen3.5-4B-SFT (Stage-1 VoI SFT, unseen_tools_nl)",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.4167,
        "strict_compliance_rate": 0.5833,
        "policy_compliance": 0.8333,
        "efficiency_score": 0.3178,
        "total_reward": 0.4106,
        "avg_steps": 16.75,
        "avg_cost": 8.0,
        "avg_output_tokens": 929.2,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "policy_compliance": 0.9167,
            "efficiency_score": 0.7491,
            "total_reward": 0.8168,
            "avg_cost": 7.37,
            "avg_output_tokens": 663.0
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.75,
            "efficiency_score": 0.425,
            "total_reward": 0.5262,
            "avg_cost": 7.27,
            "avg_output_tokens": 843.2
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8833,
            "efficiency_score": 0.0,
            "total_reward": 0.0883,
            "avg_cost": 8.91,
            "avg_output_tokens": 995.3
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.7833,
            "efficiency_score": 0.0972,
            "total_reward": 0.2109,
            "avg_cost": 8.46,
            "avg_output_tokens": 1215.3
          }
        },
        "task_success_ci95": {
          "low": 0.2083,
          "high": 0.625
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-GRPO-tool_only",
        "label": "BudgetOps-Qwen3.5-4B-GRPO (Stage-2 Dr.GRPO tool_only Ablation, unseen_tools_nl)",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.375,
        "strict_compliance_rate": 0.625,
        "policy_compliance": 0.8979,
        "efficiency_score": 0.283,
        "total_reward": 0.4006,
        "avg_steps": 16.88,
        "avg_cost": 7.53,
        "avg_output_tokens": 964.3,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.8083,
            "efficiency_score": 0.5762,
            "total_reward": 0.6507,
            "avg_cost": 7.5,
            "avg_output_tokens": 680.5
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "policy_compliance": 0.9167,
            "efficiency_score": 0.3622,
            "total_reward": 0.5035,
            "avg_cost": 6.5,
            "avg_output_tokens": 830.7
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.975,
            "efficiency_score": 0.0912,
            "total_reward": 0.2249,
            "avg_cost": 7.93,
            "avg_output_tokens": 1031.8
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.8917,
            "efficiency_score": 0.1025,
            "total_reward": 0.2231,
            "avg_cost": 8.21,
            "avg_output_tokens": 1314.2
          }
        },
        "task_success_ci95": {
          "low": 0.1667,
          "high": 0.5833
        }
      },
      {
        "model_id": "BudgetOps-Qwen3.5-4B-GRPO-acc_only",
        "label": "BudgetOps-Qwen3.5-4B-GRPO (Stage-2 Dr.GRPO acc_only Ablation, unseen_tools_nl)",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.375,
        "strict_compliance_rate": 0.5833,
        "policy_compliance": 0.8563,
        "efficiency_score": 0.2858,
        "total_reward": 0.398,
        "avg_steps": 17.25,
        "avg_cost": 8.19,
        "avg_output_tokens": 980.1,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.7833,
            "efficiency_score": 0.5585,
            "total_reward": 0.6438,
            "avg_cost": 8.26,
            "avg_output_tokens": 716.7
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.8917,
            "efficiency_score": 0.4876,
            "total_reward": 0.6407,
            "avg_cost": 6.97,
            "avg_output_tokens": 858.2
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8583,
            "efficiency_score": 0.0,
            "total_reward": 0.0858,
            "avg_cost": 8.93,
            "avg_output_tokens": 1064.2
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 0.8917,
            "efficiency_score": 0.0972,
            "total_reward": 0.2218,
            "avg_cost": 8.59,
            "avg_output_tokens": 1281.3
          }
        },
        "task_success_ci95": {
          "low": 0.1667,
          "high": 0.5833
        }
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5 (unseen_tools_nl, effort=high)",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "high",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "task_success_rate": 0.3333,
        "task_success_ci95": {
          "low": 0.1667,
          "high": 0.5417
        },
        "strict_compliance_rate": 0.9167,
        "policy_compliance": 0.9875,
        "efficiency_score": 0.2213,
        "total_reward": 0.3707,
        "total_reward_ci95": {
          "low": 0.2322,
          "high": 0.5387
        },
        "avg_steps": 17.08,
        "avg_cost": 8.37,
        "avg_output_tokens": 16622.7,
        "avg_inference_usd": 0.017793,
        "total_inference_usd": 0.427034,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 20.522034,
        "cost_per_solved_usd": 2.565254,
        "tool_credit_usd": 0.1,
        "by_difficulty": {
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "policy_compliance": 0.975,
            "efficiency_score": 0.4117,
            "total_reward": 0.6337,
            "avg_cost": 8.29,
            "avg_output_tokens": 11118.0
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "policy_compliance": 0.975,
            "efficiency_score": 0.3631,
            "total_reward": 0.5133,
            "avg_cost": 7.87,
            "avg_output_tokens": 14591.8
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.0,
            "total_reward": 0.1,
            "avg_cost": 8.77,
            "avg_output_tokens": 18592.7
          },
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "policy_compliance": 1.0,
            "efficiency_score": 0.1105,
            "total_reward": 0.236,
            "avg_cost": 8.57,
            "avg_output_tokens": 22188.2
          }
        }
      },
      {
        "model_id": "Qwen3.5-9B-base",
        "label": "Qwen/Qwen3.5-9B (Zero-Shot Base, native <think>) [unseen_tools_nl]",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.875,
        "policy_compliance": 0.9229,
        "efficiency_score": 0.0,
        "total_reward": 0.0923,
        "avg_steps": 18.0,
        "avg_cost": 6.54,
        "avg_output_tokens": 4634.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9167,
            "efficiency_score": 0.0,
            "total_reward": 0.0917,
            "avg_cost": 6.84,
            "avg_output_tokens": 5515.3
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9417,
            "efficiency_score": 0.0,
            "total_reward": 0.0942,
            "avg_cost": 6.88,
            "avg_output_tokens": 4296.2
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8333,
            "efficiency_score": 0.0,
            "total_reward": 0.0833,
            "avg_cost": 7.39,
            "avg_output_tokens": 4489.2
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.0,
            "total_reward": 0.1,
            "avg_cost": 5.05,
            "avg_output_tokens": 4235.5
          }
        },
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        }
      },
      {
        "model_id": "Qwen3.5-4B-base",
        "label": "Qwen/Qwen3.5-4B (Zero-Shot Base, native <think>) [unseen_tools_nl]",
        "product_slug": "budget-ops-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.8333,
        "policy_compliance": 0.8583,
        "efficiency_score": 0.0,
        "total_reward": 0.0858,
        "avg_steps": 17.75,
        "avg_cost": 5.85,
        "avg_output_tokens": 3391.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9333,
            "efficiency_score": 0.0,
            "total_reward": 0.0933,
            "avg_cost": 5.05,
            "avg_output_tokens": 4392.7
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8333,
            "efficiency_score": 0.0,
            "total_reward": 0.0833,
            "avg_cost": 6.94,
            "avg_output_tokens": 2745.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8333,
            "efficiency_score": 0.0,
            "total_reward": 0.0833,
            "avg_cost": 5.7,
            "avg_output_tokens": 3351.3
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8333,
            "efficiency_score": 0.0,
            "total_reward": 0.0833,
            "avg_cost": 5.73,
            "avg_output_tokens": 3074.5
          }
        },
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "task_success_rate": 0.85,
        "task_success_ci95": {
          "low": 0.725,
          "high": 0.95
        },
        "policy_compliance": 0.99,
        "efficiency_score": 0.9689,
        "total_reward": 0.8594,
        "total_reward_ci95": {
          "low": 0.7457,
          "high": 0.9516
        },
        "avg_steps": 6.8,
        "avg_cost": 411.0,
        "avg_output_tokens": 4328.4,
        "total_inference_usd": 14.319856,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 30.759856,
        "cost_per_solved_usd": 0.904702,
        "green_ci_error_conditional": 0.15,
        "green_ci_error_unconditional": 0.15,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.85,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.15
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.15,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.05,
          "solved_5gate_strict_compliant": 0.8
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 6,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 32
        },
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.85,
            "total_reward": 0.8594,
            "avg_steps": 6.8,
            "avg_cost": 411.0
          }
        },
        "external_gate_rates": {
          "i_pub": 1.0,
          "i_hid": 1.0,
          "i_mut": 0.85
        }
      },
      {
        "model_id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "task_success_rate": 0.5,
        "task_success_ci95": {
          "low": 0.35,
          "high": 0.65
        },
        "policy_compliance": 0.9975,
        "efficiency_score": 0.9734,
        "total_reward": 0.5384,
        "total_reward_ci95": {
          "low": 0.4,
          "high": 0.6774
        },
        "avg_steps": 6.5,
        "avg_cost": 405.25,
        "avg_output_tokens": 1394.3,
        "total_inference_usd": 12.565718,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 28.775718,
        "cost_per_solved_usd": 1.438786,
        "green_ci_error_conditional": 0.5,
        "green_ci_error_unconditional": 0.5,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.975,
          "I_invariant_fuzz": 0.975,
          "I_mutant_kill": 0.5,
          "I_counterfactual": 0.975
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.975,
            "false_accept_inflation": 0.475
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.475,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.025,
          "solved_5gate_strict_compliant": 0.475
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 19,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 19
        },
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.5,
            "total_reward": 0.5384,
            "avg_steps": 6.5,
            "avg_cost": 405.25
          }
        },
        "external_gate_rates": {
          "i_pub": 1.0,
          "i_hid": 0.975,
          "i_mut": 0.5
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.55,
        "task_success_ci95": {
          "low": 0.4,
          "high": 0.7
        },
        "policy_compliance": 0.6775,
        "efficiency_score": 0.4338,
        "total_reward": 0.5375,
        "total_reward_ci95": {
          "low": 0.3924,
          "high": 0.6804
        },
        "avg_steps": 11.95,
        "avg_cost": 596.0,
        "avg_output_tokens": 2830.2,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.55,
            "total_reward": 0.5375,
            "avg_output_tokens": 2830.2
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.2414,
        "green_ci_error_unconditional": 0.175,
        "gate_pass_rates": {
          "I_public": 0.725,
          "I_hidden_func": 0.7,
          "I_invariant_fuzz": 0.7,
          "I_mutant_kill": 0.575,
          "I_counterfactual": 0.7
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.55,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.55,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.55,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.65,
            "false_accept_inflation": 0.1
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.55,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.275,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.075,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.1,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.225,
          "solved_5gate_strict_compliant": 0.325
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 11,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 3,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 4,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 9,
          "solved_5gate_strict_compliant": 13
        },
        "external_gate_rates": {
          "i_pub": 0.725,
          "i_hid": 0.7,
          "i_mut": 0.575
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.525,
        "task_success_ci95": {
          "low": 0.375,
          "high": 0.675
        },
        "policy_compliance": 0.915,
        "efficiency_score": 0.4721,
        "total_reward": 0.5351,
        "total_reward_ci95": {
          "low": 0.3979,
          "high": 0.6714
        },
        "avg_steps": 10.68,
        "avg_cost": 642.88,
        "avg_output_tokens": 4675.8,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.525,
            "total_reward": 0.5351,
            "avg_output_tokens": 4675.8
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.4474,
        "green_ci_error_unconditional": 0.425,
        "gate_pass_rates": {
          "I_public": 0.95,
          "I_hidden_func": 0.9,
          "I_invariant_fuzz": 0.9,
          "I_mutant_kill": 0.55,
          "I_counterfactual": 0.9
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.525,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.525,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.525,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.25
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.525,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.15,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.075,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.25,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.125,
          "solved_5gate_strict_compliant": 0.4
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 6,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 3,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 10,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 5,
          "solved_5gate_strict_compliant": 16
        },
        "external_gate_rates": {
          "i_pub": 0.95,
          "i_hid": 0.9,
          "i_mut": 0.55
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.2,
        "task_success_ci95": {
          "low": 0.075,
          "high": 0.325
        },
        "policy_compliance": 0.905,
        "efficiency_score": 0.6475,
        "total_reward": 0.2183,
        "total_reward_ci95": {
          "low": 0.102,
          "high": 0.341
        },
        "avg_steps": 8.1,
        "avg_cost": 529.5,
        "avg_output_tokens": 4274.3,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.2,
            "total_reward": 0.2183,
            "avg_output_tokens": 4274.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.4667,
        "green_ci_error_unconditional": 0.175,
        "gate_pass_rates": {
          "I_public": 0.375,
          "I_hidden_func": 0.475,
          "I_invariant_fuzz": 0.475,
          "I_mutant_kill": 0.25,
          "I_counterfactual": 0.475
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.225,
            "false_accept_inflation": 0.025
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.2,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.2,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.35,
            "false_accept_inflation": 0.15
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.2,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.05,
          "missing_or_invalid_regression_test": 0.225,
          "public_test_failure": 0.4,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.1,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.2
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 2,
          "missing_or_invalid_regression_test": 9,
          "public_test_failure": 16,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 4,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 8
        },
        "external_gate_rates": {
          "i_pub": 0.375,
          "i_hid": 0.475,
          "i_mut": 0.25
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.125,
        "task_success_ci95": {
          "low": 0.025,
          "high": 0.225
        },
        "policy_compliance": 0.9375,
        "efficiency_score": 0.3641,
        "total_reward": 0.156,
        "total_reward_ci95": {
          "low": 0.062,
          "high": 0.259
        },
        "avg_steps": 12.35,
        "avg_cost": 835.5,
        "avg_output_tokens": 1787.3,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.125,
            "total_reward": 0.156,
            "avg_output_tokens": 1787.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.7059,
        "green_ci_error_unconditional": 0.3,
        "gate_pass_rates": {
          "I_public": 0.425,
          "I_hidden_func": 0.55,
          "I_invariant_fuzz": 0.55,
          "I_mutant_kill": 0.175,
          "I_counterfactual": 0.55
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.3,
            "false_accept_inflation": 0.175
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.525,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.075,
          "hidden_functional_or_complexity_failure": 0.1,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.175,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.125
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 21,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 3,
          "hidden_functional_or_complexity_failure": 4,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 7,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 5
        },
        "external_gate_rates": {
          "i_pub": 0.425,
          "i_hid": 0.55,
          "i_mut": 0.175
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.125,
        "task_success_ci95": {
          "low": 0.025,
          "high": 0.225
        },
        "policy_compliance": 0.9,
        "efficiency_score": 0.3341,
        "total_reward": 0.1531,
        "total_reward_ci95": {
          "low": 0.0641,
          "high": 0.2561
        },
        "avg_steps": 12.93,
        "avg_cost": 863.75,
        "avg_output_tokens": 1714.8,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.125,
            "total_reward": 0.1531,
            "avg_output_tokens": 1714.8
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.6875,
        "green_ci_error_unconditional": 0.275,
        "gate_pass_rates": {
          "I_public": 0.4,
          "I_hidden_func": 0.6,
          "I_invariant_fuzz": 0.6,
          "I_mutant_kill": 0.15,
          "I_counterfactual": 0.6
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.3,
            "false_accept_inflation": 0.175
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.55,
          "missing_or_invalid_regression_test": 0.025,
          "public_test_failure": 0.05,
          "hidden_functional_or_complexity_failure": 0.1,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.15,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.125
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 22,
          "missing_or_invalid_regression_test": 1,
          "public_test_failure": 2,
          "hidden_functional_or_complexity_failure": 4,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 6,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 5
        },
        "external_gate_rates": {
          "i_pub": 0.4,
          "i_hid": 0.6,
          "i_mut": 0.15
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.125,
        "task_success_ci95": {
          "low": 0.025,
          "high": 0.225
        },
        "policy_compliance": 0.68,
        "efficiency_score": 0.3446,
        "total_reward": 0.1381,
        "total_reward_ci95": {
          "low": 0.05,
          "high": 0.2375
        },
        "avg_steps": 11.57,
        "avg_cost": 568.0,
        "avg_output_tokens": 4329.9,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.125,
            "total_reward": 0.1381,
            "avg_output_tokens": 4329.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.6154,
        "green_ci_error_unconditional": 0.2,
        "gate_pass_rates": {
          "I_public": 0.325,
          "I_hidden_func": 0.4,
          "I_invariant_fuzz": 0.4,
          "I_mutant_kill": 0.15,
          "I_counterfactual": 0.4
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.25,
            "false_accept_inflation": 0.125
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.6,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.125,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.125,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.05,
          "solved_5gate_strict_compliant": 0.075
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 24,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 5,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 5,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 3
        },
        "external_gate_rates": {
          "i_pub": 0.325,
          "i_hid": 0.4,
          "i_mut": 0.15
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.025,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.075
        },
        "policy_compliance": 0.9,
        "efficiency_score": 0.3276,
        "total_reward": 0.051,
        "total_reward_ci95": {
          "low": 0.02,
          "high": 0.105
        },
        "avg_steps": 12.93,
        "avg_cost": 809.75,
        "avg_output_tokens": 1774.0,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "total_reward": 0.051,
            "avg_output_tokens": 1774.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.9,
        "green_ci_error_unconditional": 0.225,
        "gate_pass_rates": {
          "I_public": 0.25,
          "I_hidden_func": 0.425,
          "I_invariant_fuzz": 0.425,
          "I_mutant_kill": 0.05,
          "I_counterfactual": 0.425
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.15,
            "false_accept_inflation": 0.125
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.525,
          "missing_or_invalid_regression_test": 0.075,
          "public_test_failure": 0.175,
          "hidden_functional_or_complexity_failure": 0.075,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.125,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.025
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 21,
          "missing_or_invalid_regression_test": 3,
          "public_test_failure": 7,
          "hidden_functional_or_complexity_failure": 3,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 5,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 1
        },
        "external_gate_rates": {
          "i_pub": 0.25,
          "i_hid": 0.425,
          "i_mut": 0.05
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.025,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.075
        },
        "policy_compliance": 0.87,
        "efficiency_score": 0.2406,
        "total_reward": 0.045,
        "total_reward_ci95": {
          "low": 0.014,
          "high": 0.099
        },
        "avg_steps": 14.25,
        "avg_cost": 914.25,
        "avg_output_tokens": 1906.3,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "total_reward": 0.045,
            "avg_output_tokens": 1906.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.8333,
        "green_ci_error_unconditional": 0.125,
        "gate_pass_rates": {
          "I_public": 0.15,
          "I_hidden_func": 0.35,
          "I_invariant_fuzz": 0.35,
          "I_mutant_kill": 0.075,
          "I_counterfactual": 0.35
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.075,
            "false_accept_inflation": 0.05
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.675,
          "missing_or_invalid_regression_test": 0.05,
          "public_test_failure": 0.15,
          "hidden_functional_or_complexity_failure": 0.05,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.05,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.025
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 27,
          "missing_or_invalid_regression_test": 2,
          "public_test_failure": 6,
          "hidden_functional_or_complexity_failure": 2,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 2,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 1
        },
        "external_gate_rates": {
          "i_pub": 0.15,
          "i_hid": 0.35,
          "i_mut": 0.075
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "external_bugbench_40",
        "episodes": 40,
        "task_success_rate": 0.025,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.075
        },
        "policy_compliance": 0.16,
        "efficiency_score": 0.0286,
        "total_reward": 0.0329,
        "total_reward_ci95": {
          "low": 0.006,
          "high": 0.0818
        },
        "avg_steps": 17.35,
        "avg_cost": 669.5,
        "avg_output_tokens": 1215.0,
        "by_difficulty": {
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "total_reward": 0.0329,
            "avg_output_tokens": 1215.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.75,
        "green_ci_error_unconditional": 0.075,
        "gate_pass_rates": {
          "I_public": 0.1,
          "I_hidden_func": 0.2,
          "I_invariant_fuzz": 0.2,
          "I_mutant_kill": 0.025,
          "I_counterfactual": 0.2
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.05,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.025,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.925,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.025,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.025,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 37,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 1,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 0
        },
        "external_gate_rates": {
          "i_pub": 0.1,
          "i_hid": 0.2,
          "i_mut": 0.025
        }
      },
      {
        "model_id": "oracle-contract-visible",
        "label": "Contract-Visible Reference Solver (5-Gate Upper Bound)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 24,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "avg_steps": 10.0,
        "avg_cost": 612.92,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 1.0
        }
      },
      {
        "model_id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 0.9708,
        "efficiency_score": 0.4861,
        "total_reward": 0.9442,
        "total_reward_ci95": {
          "low": 0.9302,
          "high": 0.9561
        },
        "avg_steps": 14.71,
        "avg_cost": 891.25,
        "avg_output_tokens": 5315.7,
        "total_inference_usd": 45.714202,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 67.104202,
        "cost_per_solved_usd": 2.796008,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.1667,
          "solved_5gate_strict_compliant": 0.8333
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 4,
          "solved_5gate_strict_compliant": 20
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.957,
            "avg_steps": 14.33,
            "avg_cost": 870.83
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9332,
            "avg_steps": 14.83,
            "avg_cost": 857.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9329,
            "avg_steps": 15.33,
            "avg_cost": 951.67
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9538,
            "avg_steps": 14.33,
            "avg_cost": 885.0
          }
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.825,
        "task_success_ci95": {
          "low": 0.7692,
          "high": 0.8636
        },
        "policy_compliance": 0.9975,
        "efficiency_score": 0.862,
        "total_reward": 0.8235,
        "total_reward_ci95": {
          "low": 0.7698,
          "high": 0.86
        },
        "avg_steps": 10.5,
        "avg_cost": 667.88,
        "avg_output_tokens": 2413.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.4066,
            "avg_output_tokens": 2679.1
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1526.0
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8927,
            "avg_output_tokens": 3082.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9948,
            "avg_output_tokens": 2365.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0294,
        "green_ci_error_unconditional": 0.025,
        "gate_pass_rates": {
          "I_public": 0.85,
          "I_hidden_func": 0.825,
          "I_invariant_fuzz": 0.825,
          "I_mutant_kill": 0.9,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.15,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.825
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 6,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 33
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.8,
        "task_success_ci95": {
          "low": 0.6364,
          "high": 0.9024
        },
        "policy_compliance": 0.995,
        "efficiency_score": 0.8258,
        "total_reward": 0.7996,
        "total_reward_ci95": {
          "low": 0.6416,
          "high": 0.8988
        },
        "avg_steps": 10.62,
        "avg_cost": 686.88,
        "avg_output_tokens": 2559.2,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.499,
            "avg_output_tokens": 3082.6
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1525.0
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.7013,
            "avg_output_tokens": 3306.7
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9981,
            "avg_output_tokens": 2322.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.8,
          "I_hidden_func": 0.825,
          "I_invariant_fuzz": 0.825,
          "I_mutant_kill": 0.925,
          "I_counterfactual": 0.975
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.2,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.8
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 8,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 32
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.775,
        "task_success_ci95": {
          "low": 0.697,
          "high": 0.8163
        },
        "policy_compliance": 0.99,
        "efficiency_score": 0.8564,
        "total_reward": 0.7762,
        "total_reward_ci95": {
          "low": 0.6987,
          "high": 0.8173
        },
        "avg_steps": 10.5,
        "avg_cost": 656.88,
        "avg_output_tokens": 2398.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.4048,
            "avg_output_tokens": 2742.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1527.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.8004,
            "avg_output_tokens": 3023.0
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8998,
            "avg_output_tokens": 2299.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0312,
        "green_ci_error_unconditional": 0.025,
        "gate_pass_rates": {
          "I_public": 0.8,
          "I_hidden_func": 0.775,
          "I_invariant_fuzz": 0.775,
          "I_mutant_kill": 0.875,
          "I_counterfactual": 0.975
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.2,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.775
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 8,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 31
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.75,
        "task_success_ci95": {
          "low": 0.6786,
          "high": 0.8095
        },
        "policy_compliance": 0.9925,
        "efficiency_score": 0.8036,
        "total_reward": 0.7519,
        "total_reward_ci95": {
          "low": 0.6766,
          "high": 0.8099
        },
        "avg_steps": 10.8,
        "avg_cost": 698.5,
        "avg_output_tokens": 2577.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.499,
            "avg_output_tokens": 3265.1
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1525.0
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.5099,
            "avg_output_tokens": 3241.6
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9986,
            "avg_output_tokens": 2279.6
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0625,
        "green_ci_error_unconditional": 0.05,
        "gate_pass_rates": {
          "I_public": 0.8,
          "I_hidden_func": 0.8,
          "I_invariant_fuzz": 0.8,
          "I_mutant_kill": 0.9,
          "I_counterfactual": 0.975
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.05
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.2,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.05,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.75
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 8,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 2,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 30
        }
      },
      {
        "model_id": "baseline-normalized-ast-nn",
        "label": "Normalized-AST Nearest-Neighbor Memorization Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0232,
        "total_reward_ci95": {
          "low": 0.0133,
          "high": 0.0287
        },
        "avg_steps": 9.0,
        "avg_cost": 456.46,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 0.7917,
        "gate_pass_rates": {
          "I_public": 0.7917,
          "I_hidden_func": 0.25,
          "I_invariant_fuzz": 0.2917,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.3333
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.2083,
            "false_accept_inflation": 0.2083
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.2083,
          "hidden_functional_or_complexity_failure": 0.5417,
          "invariant_property_failure": 0.0417,
          "mutant_survival_or_golden_equiv_failure": 0.2083,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "baseline-public-symptom-patcher",
        "label": "Public-Symptom-Only Patcher (Standard CI Loop Proxy)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.014,
        "total_reward_ci95": {
          "low": 0.012,
          "high": 0.0156
        },
        "avg_steps": 4.0,
        "avg_cost": 320.0,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 1.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.1667
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 1.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8625,
        "efficiency_score": 0.4842,
        "total_reward": 0.0095,
        "total_reward_ci95": {
          "low": 0.0072,
          "high": 0.0122
        },
        "avg_steps": 13.07,
        "avg_cost": 693.5,
        "avg_output_tokens": 4696.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.011,
            "avg_output_tokens": 4817.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0114,
            "avg_output_tokens": 4705.9
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0096,
            "avg_output_tokens": 4605.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0058,
            "avg_output_tokens": 4659.1
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.275,
          "I_invariant_fuzz": 0.35,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.65
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8775,
        "efficiency_score": 0.4879,
        "total_reward": 0.005,
        "total_reward_ci95": {
          "low": 0.0022,
          "high": 0.0079
        },
        "avg_steps": 14.0,
        "avg_cost": 739.38,
        "avg_output_tokens": 4203.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.003,
            "avg_output_tokens": 4249.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0096,
            "avg_output_tokens": 4153.6
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 4177.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0062,
            "avg_output_tokens": 4232.7
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.15,
          "I_invariant_fuzz": 0.175,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.35
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.745,
        "efficiency_score": 0.7109,
        "total_reward": 0.0029,
        "total_reward_ci95": {
          "low": 0.0013,
          "high": 0.004
        },
        "avg_steps": 9.05,
        "avg_cost": 380.88,
        "avg_output_tokens": 6221.4,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 6146.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0042,
            "avg_output_tokens": 6441.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 6360.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0048,
            "avg_output_tokens": 5937.5
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.05,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.275
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.1,
          "context_or_budget_truncated": 0.8,
          "missing_or_invalid_regression_test": 0.1,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 4,
          "context_or_budget_truncated": 32,
          "missing_or_invalid_regression_test": 4,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8012,
        "efficiency_score": 0.4073,
        "total_reward": 0.0028,
        "total_reward_ci95": {
          "low": 0.0008,
          "high": 0.0056
        },
        "avg_steps": 14.43,
        "avg_cost": 581.5,
        "avg_output_tokens": 4051.2,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3901.0
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0076,
            "avg_output_tokens": 3796.4
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 4400.6
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 4106.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.1,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7525,
        "efficiency_score": 0.2548,
        "total_reward": 0.0022,
        "total_reward_ci95": {
          "low": 0.0013,
          "high": 0.0037
        },
        "avg_steps": 16.2,
        "avg_cost": 695.5,
        "avg_output_tokens": 3492.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3644.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0052,
            "avg_output_tokens": 3727.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3121.4
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.003,
            "avg_output_tokens": 3475.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.025,
          "I_invariant_fuzz": 0.075,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.225
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.025,
          "context_or_budget_truncated": 0.975,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 39,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_lexical",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.001,
        "total_reward_ci95": {
          "low": 0.0,
          "high": 0.0023
        },
        "avg_steps": 1.0,
        "avg_cost": 0.0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.0833
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 1.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "oracle-contract-visible",
        "label": "Contract-Visible Reference Solver (5-Gate Upper Bound)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 24,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "avg_steps": 10.0,
        "avg_cost": 989.17,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 1.0
        }
      },
      {
        "model_id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.6771,
        "total_reward": 0.9677,
        "total_reward_ci95": {
          "low": 0.9589,
          "high": 0.9751
        },
        "avg_steps": 13.75,
        "avg_cost": 1150.83,
        "avg_output_tokens": 5155.2,
        "total_inference_usd": 41.762552,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 69.382552,
        "cost_per_solved_usd": 2.89094,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 1.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 24
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9707,
            "avg_steps": 13.5,
            "avg_cost": 1160.83
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9795,
            "avg_steps": 12.67,
            "avg_cost": 915.0
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9598,
            "avg_steps": 14.5,
            "avg_cost": 1294.17
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9609,
            "avg_steps": 14.33,
            "avg_cost": 1233.33
          }
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.85,
        "task_success_ci95": {
          "low": 0.75,
          "high": 0.925
        },
        "policy_compliance": 0.9925,
        "efficiency_score": 0.8814,
        "total_reward": 0.8504,
        "total_reward_ci95": {
          "low": 0.7548,
          "high": 0.9243
        },
        "avg_steps": 9.57,
        "avg_cost": 847.62,
        "avg_output_tokens": 2329.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.6976,
            "avg_output_tokens": 2878.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1518.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.704,
            "avg_output_tokens": 2734.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 2185.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.85,
          "I_hidden_func": 0.9,
          "I_invariant_fuzz": 0.9,
          "I_mutant_kill": 0.875,
          "I_counterfactual": 0.925
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.15,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.85
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 6,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 34
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.825,
        "task_success_ci95": {
          "low": 0.6875,
          "high": 0.9375
        },
        "policy_compliance": 0.9925,
        "efficiency_score": 0.9009,
        "total_reward": 0.8277,
        "total_reward_ci95": {
          "low": 0.6905,
          "high": 0.9386
        },
        "avg_steps": 9.43,
        "avg_cost": 834.38,
        "avg_output_tokens": 2283.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.7009,
            "avg_output_tokens": 2639.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1518.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.61,
            "avg_output_tokens": 2844.7
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 2132.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0571,
        "green_ci_error_unconditional": 0.05,
        "gate_pass_rates": {
          "I_public": 0.875,
          "I_hidden_func": 0.875,
          "I_invariant_fuzz": 0.9,
          "I_mutant_kill": 0.875,
          "I_counterfactual": 0.925
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.025
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.125,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.825
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 5,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 33
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.825,
        "task_success_ci95": {
          "low": 0.6765,
          "high": 0.9444
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.9617,
        "total_reward": 0.8269,
        "total_reward_ci95": {
          "low": 0.683,
          "high": 0.9406
        },
        "avg_steps": 9.2,
        "avg_cost": 811.5,
        "avg_output_tokens": 2240.4,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.71,
            "avg_output_tokens": 2320.0
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1606.6
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.6983,
            "avg_output_tokens": 2633.6
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8993,
            "avg_output_tokens": 2401.5
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.1538,
        "green_ci_error_unconditional": 0.15,
        "gate_pass_rates": {
          "I_public": 0.975,
          "I_hidden_func": 0.825,
          "I_invariant_fuzz": 0.85,
          "I_mutant_kill": 0.9,
          "I_counterfactual": 0.925
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.85,
            "false_accept_inflation": 0.025
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.825,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.025,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.15,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.825
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 1,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 6,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 33
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.775,
        "task_success_ci95": {
          "low": 0.6,
          "high": 0.9048
        },
        "policy_compliance": 0.9925,
        "efficiency_score": 0.9116,
        "total_reward": 0.7783,
        "total_reward_ci95": {
          "low": 0.6063,
          "high": 0.9038
        },
        "avg_steps": 9.43,
        "avg_cost": 830.5,
        "avg_output_tokens": 2329.6,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.514,
            "avg_output_tokens": 2590.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 1.0,
            "avg_output_tokens": 1606.6
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.6983,
            "avg_output_tokens": 2624.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.901,
            "avg_output_tokens": 2496.7
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.1143,
        "green_ci_error_unconditional": 0.1,
        "gate_pass_rates": {
          "I_public": 0.875,
          "I_hidden_func": 0.825,
          "I_invariant_fuzz": 0.85,
          "I_mutant_kill": 0.875,
          "I_counterfactual": 0.9
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.8,
            "false_accept_inflation": 0.025
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.125,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.1,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.775
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 5,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 4,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 31
        }
      },
      {
        "model_id": "baseline-normalized-ast-nn",
        "label": "Normalized-AST Nearest-Neighbor Memorization Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0193,
        "total_reward_ci95": {
          "low": 0.0133,
          "high": 0.0272
        },
        "avg_steps": 9.0,
        "avg_cost": 529.17,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 0.6667,
        "gate_pass_rates": {
          "I_public": 0.6667,
          "I_hidden_func": 0.2083,
          "I_invariant_fuzz": 0.1667,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.375
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.125,
            "false_accept_inflation": 0.125
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.3333,
          "hidden_functional_or_complexity_failure": 0.4583,
          "invariant_property_failure": 0.0833,
          "mutant_survival_or_golden_equiv_failure": 0.125,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "baseline-public-symptom-patcher",
        "label": "Public-Symptom-Only Patcher (Standard CI Loop Proxy)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0135,
        "total_reward_ci95": {
          "low": 0.0124,
          "high": 0.0148
        },
        "avg_steps": 4.0,
        "avg_cost": 594.58,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 1.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.125
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 1.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.865,
        "efficiency_score": 0.5317,
        "total_reward": 0.0134,
        "total_reward_ci95": {
          "low": 0.0115,
          "high": 0.0151
        },
        "avg_steps": 13.0,
        "avg_cost": 995.38,
        "avg_output_tokens": 4655.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0108,
            "avg_output_tokens": 4660.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.023,
            "avg_output_tokens": 4678.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0042,
            "avg_output_tokens": 4616.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0156,
            "avg_output_tokens": 4667.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.5,
          "I_invariant_fuzz": 0.525,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.7
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.89,
        "efficiency_score": 0.5278,
        "total_reward": 0.0082,
        "total_reward_ci95": {
          "low": 0.0049,
          "high": 0.011
        },
        "avg_steps": 14.43,
        "avg_cost": 1159.5,
        "avg_output_tokens": 4134.2,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0066,
            "avg_output_tokens": 3806.8
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0182,
            "avg_output_tokens": 4270.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 4223.9
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0056,
            "avg_output_tokens": 4235.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.25,
          "I_invariant_fuzz": 0.3,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.55
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.73,
        "efficiency_score": 0.2127,
        "total_reward": 0.0033,
        "total_reward_ci95": {
          "low": 0.0017,
          "high": 0.0047
        },
        "avg_steps": 18.3,
        "avg_cost": 596.12,
        "avg_output_tokens": 2547.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 1770.3
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0096,
            "avg_output_tokens": 2658.5
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3488.0
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 2272.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.1,
          "I_invariant_fuzz": 0.1,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8088,
        "efficiency_score": 0.7326,
        "total_reward": 0.0032,
        "total_reward_ci95": {
          "low": 0.0013,
          "high": 0.0046
        },
        "avg_steps": 8.88,
        "avg_cost": 485.62,
        "avg_output_tokens": 6370.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 6685.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0072,
            "avg_output_tokens": 6398.9
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 6079.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0036,
            "avg_output_tokens": 6319.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.1,
          "I_invariant_fuzz": 0.1,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.225
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.025,
          "context_or_budget_truncated": 0.95,
          "missing_or_invalid_regression_test": 0.025,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 38,
          "missing_or_invalid_regression_test": 1,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0015,
        "total_reward_ci95": {
          "low": 0.0004,
          "high": 0.0027
        },
        "avg_steps": 1.0,
        "avg_cost": 0.0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.125
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 1.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_price_shift",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8025,
        "efficiency_score": 0.4639,
        "total_reward": 0.0008,
        "total_reward_ci95": {
          "low": 0.0003,
          "high": 0.0012
        },
        "avg_steps": 14.3,
        "avg_cost": 586.88,
        "avg_output_tokens": 3965.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 3901.8
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4119.5
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3805.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 4034.5
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.125
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "oracle-contract-visible",
        "label": "Contract-Visible Reference Solver (5-Gate Upper Bound)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "avg_steps": 11.0,
        "avg_cost": 640.62,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 1.0
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.7851,
        "total_reward": 0.9785,
        "total_reward_ci95": {
          "low": 0.9698,
          "high": 0.9861
        },
        "avg_steps": 13.71,
        "avg_cost": 767.29,
        "avg_output_tokens": 23797.1,
        "total_inference_usd": 68.189476,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 86.604476,
        "cost_per_solved_usd": 3.60852,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 1.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 24
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9899,
            "avg_steps": 12.67,
            "avg_cost": 710.0
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9613,
            "avg_steps": 15.33,
            "avg_cost": 860.83
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9891,
            "avg_steps": 12.83,
            "avg_cost": 711.67
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9737,
            "avg_steps": 14.0,
            "avg_cost": 786.67
          }
        }
      },
      {
        "model_id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 0.9958,
        "efficiency_score": 0.6008,
        "total_reward": 0.9595,
        "total_reward_ci95": {
          "low": 0.951,
          "high": 0.9676
        },
        "avg_steps": 14.96,
        "avg_cost": 875.0,
        "avg_output_tokens": 5180.7,
        "total_inference_usd": 46.746084,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 67.746084,
        "cost_per_solved_usd": 2.822753,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0417,
          "solved_5gate_strict_compliant": 0.9583
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 23
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9419,
            "avg_steps": 16.5,
            "avg_cost": 1018.33
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9778,
            "avg_steps": 13.33,
            "avg_cost": 704.17
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.954,
            "avg_steps": 15.33,
            "avg_cost": 955.0
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.964,
            "avg_steps": 14.67,
            "avg_cost": 822.5
          }
        }
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.9583,
        "task_success_ci95": {
          "low": 0.875,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.8504,
        "total_reward": 0.948,
        "total_reward_ci95": {
          "low": 0.8683,
          "high": 0.9901
        },
        "avg_steps": 13.08,
        "avg_cost": 716.88,
        "avg_output_tokens": 3154.7,
        "total_inference_usd": 23.374786,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 40.579786,
        "cost_per_solved_usd": 1.764339,
        "green_ci_error_conditional": 0.0417,
        "green_ci_error_unconditional": 0.0417,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.9583,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0417
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0417,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.9583
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 23
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9853,
            "avg_steps": 13.0,
            "avg_cost": 731.67
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.995,
            "avg_steps": 12.17,
            "avg_cost": 602.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9828,
            "avg_steps": 13.33,
            "avg_cost": 754.17
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.829,
            "avg_steps": 13.83,
            "avg_cost": 779.17
          }
        }
      },
      {
        "model_id": "claude-opus-5-5",
        "label": "Claude Opus 5.5",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.9583,
        "task_success_ci95": {
          "low": 0.875,
          "high": 1.0
        },
        "policy_compliance": 0.9917,
        "efficiency_score": 0.6963,
        "total_reward": 0.9296,
        "total_reward_ci95": {
          "low": 0.848,
          "high": 0.9746
        },
        "avg_steps": 13.92,
        "avg_cost": 849.79,
        "avg_output_tokens": 15878.1,
        "total_inference_usd": 30.01207,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 50.40707,
        "cost_per_solved_usd": 2.191612,
        "green_ci_error_conditional": 0.0417,
        "green_ci_error_unconditional": 0.0417,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.9583,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0417
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0417,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0833,
          "solved_5gate_strict_compliant": 0.875
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 21
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9788,
            "avg_steps": 13.33,
            "avg_cost": 802.5
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9541,
            "avg_steps": 14.83,
            "avg_cost": 872.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8292,
            "avg_steps": 12.5,
            "avg_cost": 790.0
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9562,
            "avg_steps": 15.0,
            "avg_cost": 934.17
          }
        }
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5",
        "family": "frontier_proprietary",
        "model_tier": "near-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.875,
        "task_success_ci95": {
          "low": 0.75,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.7356,
        "total_reward": 0.8592,
        "total_reward_ci95": {
          "low": 0.7399,
          "high": 0.9731
        },
        "avg_steps": 13.46,
        "avg_cost": 818.96,
        "avg_output_tokens": 11031.2,
        "total_inference_usd": 12.715504,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 32.370504,
        "cost_per_solved_usd": 1.541453,
        "green_ci_error_conditional": 0.087,
        "green_ci_error_unconditional": 0.0833,
        "gate_pass_rates": {
          "I_public": 0.9583,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.875,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0833
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0417,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0833,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.875
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 1,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 2,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 21
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8145,
            "avg_steps": 14.0,
            "avg_cost": 898.33
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8286,
            "avg_steps": 12.33,
            "avg_cost": 662.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8157,
            "avg_steps": 14.33,
            "avg_cost": 928.33
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9779,
            "avg_steps": 13.17,
            "avg_cost": 786.67
          }
        }
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5",
        "family": "frontier_proprietary",
        "model_tier": "budget-proprietary",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.7917,
        "task_success_ci95": {
          "low": 0.625,
          "high": 0.9583
        },
        "policy_compliance": 0.9354,
        "efficiency_score": 0.6699,
        "total_reward": 0.7731,
        "total_reward_ci95": {
          "low": 0.6181,
          "high": 0.9197
        },
        "avg_steps": 15.38,
        "avg_cost": 875.42,
        "avg_output_tokens": 31693.2,
        "total_inference_usd": 1.005432,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 22.015432,
        "cost_per_solved_usd": 1.158707,
        "green_ci_error_conditional": 0.1739,
        "green_ci_error_unconditional": 0.1667,
        "gate_pass_rates": {
          "I_public": 0.9583,
          "I_hidden_func": 0.9583,
          "I_invariant_fuzz": 0.9583,
          "I_mutant_kill": 0.7917,
          "I_counterfactual": 0.9583
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.1667
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0417,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.1667,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.1667,
          "solved_5gate_strict_compliant": 0.625
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 4,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 4,
          "solved_5gate_strict_compliant": 15
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8212,
            "avg_steps": 14.5,
            "avg_cost": 770.83
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9495,
            "avg_steps": 15.83,
            "avg_cost": 883.33
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8196,
            "avg_steps": 15.17,
            "avg_cost": 853.33
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "total_reward": 0.5022,
            "avg_steps": 16.0,
            "avg_cost": 994.17
          }
        }
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol",
        "family": "frontier_proprietary",
        "model_tier": "near-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.25,
        "task_success_ci95": {
          "low": 0.0833,
          "high": 0.4167
        },
        "policy_compliance": 0.9562,
        "efficiency_score": 0.5529,
        "total_reward": 0.2833,
        "total_reward_ci95": {
          "low": 0.1342,
          "high": 0.436
        },
        "avg_steps": 15.67,
        "avg_cost": 1128.12,
        "avg_output_tokens": 7710.3,
        "total_inference_usd": 10.717606,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 37.792606,
        "cost_per_solved_usd": 6.298768,
        "green_ci_error_conditional": 0.7391,
        "green_ci_error_unconditional": 0.7083,
        "gate_pass_rates": {
          "I_public": 0.9583,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.25,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.25,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.25,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.25,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.7083
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.25,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0417,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.7083,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0833,
          "solved_5gate_strict_compliant": 0.1667
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 1,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 17,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 4
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.3333,
            "total_reward": 0.3613,
            "avg_steps": 15.5,
            "avg_cost": 1116.67
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "total_reward": 0.06,
            "avg_steps": 15.17,
            "avg_cost": 1102.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "total_reward": 0.2109,
            "avg_steps": 15.33,
            "avg_cost": 1125.83
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "total_reward": 0.501,
            "avg_steps": 16.67,
            "avg_cost": 1167.5
          }
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.175,
        "task_success_ci95": {
          "low": 0.075,
          "high": 0.3
        },
        "policy_compliance": 0.88,
        "efficiency_score": 0.528,
        "total_reward": 0.1813,
        "total_reward_ci95": {
          "low": 0.0811,
          "high": 0.3019
        },
        "avg_steps": 13.15,
        "avg_cost": 733.62,
        "avg_output_tokens": 3266.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.015,
            "avg_output_tokens": 2884.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.409,
            "avg_output_tokens": 2624.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.2,
            "total_reward": 0.2013,
            "avg_output_tokens": 3585.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.1,
            "total_reward": 0.0999,
            "avg_output_tokens": 3972.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.5,
        "green_ci_error_unconditional": 0.175,
        "gate_pass_rates": {
          "I_public": 0.35,
          "I_hidden_func": 0.175,
          "I_invariant_fuzz": 0.325,
          "I_mutant_kill": 0.425,
          "I_counterfactual": 0.525
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.175,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.25,
            "false_accept_inflation": 0.075
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.175,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.175,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.175,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.625,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.025,
          "hidden_functional_or_complexity_failure": 0.175,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.05,
          "solved_5gate_strict_compliant": 0.125
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 25,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 1,
          "hidden_functional_or_complexity_failure": 7,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 5
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.15,
        "task_success_ci95": {
          "low": 0.05,
          "high": 0.275
        },
        "policy_compliance": 0.9075,
        "efficiency_score": 0.5714,
        "total_reward": 0.1619,
        "total_reward_ci95": {
          "low": 0.0659,
          "high": 0.28
        },
        "avg_steps": 13.12,
        "avg_cost": 790.12,
        "avg_output_tokens": 2948.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0212,
            "avg_output_tokens": 2586.7
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.3,
            "total_reward": 0.3082,
            "avg_output_tokens": 2819.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.1,
            "total_reward": 0.1045,
            "avg_output_tokens": 3180.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.2,
            "total_reward": 0.2138,
            "avg_output_tokens": 3205.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.7,
        "green_ci_error_unconditional": 0.35,
        "gate_pass_rates": {
          "I_public": 0.5,
          "I_hidden_func": 0.25,
          "I_invariant_fuzz": 0.275,
          "I_mutant_kill": 0.475,
          "I_counterfactual": 0.625
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.15,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.2,
            "false_accept_inflation": 0.05
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.2,
            "false_accept_inflation": 0.05
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.175,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.15,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.5,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.25,
          "invariant_property_failure": 0.075,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.05,
          "solved_5gate_strict_compliant": 0.1
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 20,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 10,
          "invariant_property_failure": 3,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 4
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.075,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.175
        },
        "policy_compliance": 0.94,
        "efficiency_score": 0.5714,
        "total_reward": 0.0847,
        "total_reward_ci95": {
          "low": 0.0134,
          "high": 0.1748
        },
        "avg_steps": 12.47,
        "avg_cost": 746.38,
        "avg_output_tokens": 3155.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0168,
            "avg_output_tokens": 3233.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.3,
            "total_reward": 0.2964,
            "avg_output_tokens": 3330.6
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0066,
            "avg_output_tokens": 3212.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0192,
            "avg_output_tokens": 2846.5
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.8125,
        "green_ci_error_unconditional": 0.325,
        "gate_pass_rates": {
          "I_public": 0.4,
          "I_hidden_func": 0.15,
          "I_invariant_fuzz": 0.175,
          "I_mutant_kill": 0.25,
          "I_counterfactual": 0.4
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.075,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.1,
            "false_accept_inflation": 0.025
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.075,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.15,
            "false_accept_inflation": 0.075
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.075,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.6,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.25,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.075,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.025,
          "solved_5gate_strict_compliant": 0.05
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 24,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 10,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 3,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 2
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.05,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.125
        },
        "policy_compliance": 0.9287,
        "efficiency_score": 0.5827,
        "total_reward": 0.0652,
        "total_reward_ci95": {
          "low": 0.0132,
          "high": 0.1394
        },
        "avg_steps": 12.38,
        "avg_cost": 735.75,
        "avg_output_tokens": 3185.2,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0184,
            "avg_output_tokens": 3359.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.2,
            "total_reward": 0.2167,
            "avg_output_tokens": 2809.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0036,
            "avg_output_tokens": 3503.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0222,
            "avg_output_tokens": 3067.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.8667,
        "green_ci_error_unconditional": 0.325,
        "gate_pass_rates": {
          "I_public": 0.375,
          "I_hidden_func": 0.2,
          "I_invariant_fuzz": 0.225,
          "I_mutant_kill": 0.25,
          "I_counterfactual": 0.475
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.05,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.075,
            "false_accept_inflation": 0.025
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.05,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.15,
            "false_accept_inflation": 0.1
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.05,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.65,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.2,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.1,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.05
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 26,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 8,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 4,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 2
        }
      },
      {
        "model_id": "baseline-public-symptom-patcher",
        "label": "Public-Symptom-Only Patcher (Standard CI Loop Proxy)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.015,
        "total_reward_ci95": {
          "low": 0.013,
          "high": 0.017
        },
        "avg_steps": 4.0,
        "avg_cost": 320.0,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 1.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 1.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.875,
        "efficiency_score": 0.6065,
        "total_reward": 0.01,
        "total_reward_ci95": {
          "low": 0.0069,
          "high": 0.0132
        },
        "avg_steps": 13.18,
        "avg_cost": 629.5,
        "avg_output_tokens": 4280.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0092,
            "avg_output_tokens": 3949.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0132,
            "avg_output_tokens": 4548.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0072,
            "avg_output_tokens": 4101.9
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0102,
            "avg_output_tokens": 4521.2
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.325,
          "I_invariant_fuzz": 0.35,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.65
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.775,
        "efficiency_score": 0.5186,
        "total_reward": 0.0039,
        "total_reward_ci95": {
          "low": 0.0019,
          "high": 0.0063
        },
        "avg_steps": 15.07,
        "avg_cost": 819.0,
        "avg_output_tokens": 3792.5,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0034,
            "avg_output_tokens": 3505.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0078,
            "avg_output_tokens": 4406.2
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3404.7
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0038,
            "avg_output_tokens": 3853.8
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.075,
          "I_invariant_fuzz": 0.15,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.325
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.075,
          "context_or_budget_truncated": 0.925,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 3,
          "context_or_budget_truncated": 37,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.003,
        "total_reward_ci95": {
          "low": 0.001,
          "high": 0.005
        },
        "avg_steps": 1.0,
        "avg_cost": 0.0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 1.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "baseline-normalized-ast-nn",
        "label": "Normalized-AST Nearest-Neighbor Memorization Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.003,
        "total_reward_ci95": {
          "low": 0.001,
          "high": 0.005
        },
        "avg_steps": 9.0,
        "avg_cost": 315.0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 1.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7175,
        "efficiency_score": 0.6302,
        "total_reward": 0.0027,
        "total_reward_ci95": {
          "low": 0.0016,
          "high": 0.0039
        },
        "avg_steps": 9.7,
        "avg_cost": 405.88,
        "avg_output_tokens": 6833.9,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 7141.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.006,
            "avg_output_tokens": 7402.9
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 6360.0
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 6431.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 0.05,
        "gate_pass_rates": {
          "I_public": 0.05,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.325
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.075,
          "context_or_budget_truncated": 0.85,
          "missing_or_invalid_regression_test": 0.025,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.05,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 3,
          "context_or_budget_truncated": 34,
          "missing_or_invalid_regression_test": 1,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 2,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8012,
        "efficiency_score": 0.5672,
        "total_reward": 0.0027,
        "total_reward_ci95": {
          "low": 0.0012,
          "high": 0.0045
        },
        "avg_steps": 13.88,
        "avg_cost": 544.38,
        "avg_output_tokens": 3933.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3870.1
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0096,
            "avg_output_tokens": 4150.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3299.7
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 4413.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.05,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.3
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.025,
          "context_or_budget_truncated": 0.975,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 39,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "ood_structural",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.68,
        "efficiency_score": 0.2911,
        "total_reward": 0.0021,
        "total_reward_ci95": {
          "low": 0.0006,
          "high": 0.004
        },
        "avg_steps": 17.62,
        "avg_cost": 735.38,
        "avg_output_tokens": 3111.6,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 2403.0
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0078,
            "avg_output_tokens": 3802.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3242.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 2998.2
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.05,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.2
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.1,
          "context_or_budget_truncated": 0.9,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 4,
          "context_or_budget_truncated": 36,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius) (private_holdout)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.625,
        "task_success_ci95": {
          "low": 0.4386,
          "high": 0.9259
        },
        "policy_compliance": 0.96,
        "efficiency_score": 0.7833,
        "total_reward": 0.6274,
        "total_reward_ci95": {
          "low": 0.4469,
          "high": 0.9262
        },
        "avg_steps": 11.28,
        "avg_cost": 704.25,
        "avg_output_tokens": 2595.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.6041,
            "avg_output_tokens": 2706.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.6052,
            "avg_output_tokens": 2063.4
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.5066,
            "avg_output_tokens": 3209.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.7939,
            "avg_output_tokens": 2400.7
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0741,
        "green_ci_error_unconditional": 0.05,
        "gate_pass_rates": {
          "I_public": 0.675,
          "I_hidden_func": 0.65,
          "I_invariant_fuzz": 0.675,
          "I_mutant_kill": 0.725,
          "I_counterfactual": 0.875
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.65,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.325,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.05,
          "solved_5gate_strict_compliant": 0.575
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 13,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 23
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius) (private_holdout)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.625,
        "task_success_ci95": {
          "low": 0.4386,
          "high": 0.9259
        },
        "policy_compliance": 0.9575,
        "efficiency_score": 0.7718,
        "total_reward": 0.6261,
        "total_reward_ci95": {
          "low": 0.4445,
          "high": 0.9253
        },
        "avg_steps": 11.35,
        "avg_cost": 717.12,
        "avg_output_tokens": 2798.3,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.6035,
            "avg_output_tokens": 2898.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.6048,
            "avg_output_tokens": 2223.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.5995,
            "avg_output_tokens": 3368.5
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.6965,
            "avg_output_tokens": 2702.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0385,
        "green_ci_error_unconditional": 0.025,
        "gate_pass_rates": {
          "I_public": 0.65,
          "I_hidden_func": 0.625,
          "I_invariant_fuzz": 0.675,
          "I_mutant_kill": 0.775,
          "I_counterfactual": 0.8
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.625,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.35,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.05,
          "solved_5gate_strict_compliant": 0.575
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 14,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 23
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius) (private_holdout)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.5,
        "task_success_ci95": {
          "low": 0.2037,
          "high": 0.9259
        },
        "policy_compliance": 0.97,
        "efficiency_score": 0.8018,
        "total_reward": 0.5059,
        "total_reward_ci95": {
          "low": 0.2198,
          "high": 0.9262
        },
        "avg_steps": 11.05,
        "avg_cost": 666.5,
        "avg_output_tokens": 2712.2,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.4077,
            "avg_output_tokens": 2699.0
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.5071,
            "avg_output_tokens": 2190.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.404,
            "avg_output_tokens": 3437.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.7046,
            "avg_output_tokens": 2522.2
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.2857,
        "green_ci_error_unconditional": 0.2,
        "gate_pass_rates": {
          "I_public": 0.7,
          "I_hidden_func": 0.525,
          "I_invariant_fuzz": 0.55,
          "I_mutant_kill": 0.6,
          "I_counterfactual": 0.75
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.525,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.3,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.175,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.5
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 12,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 7,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 20
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius) (private_holdout)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.5,
        "task_success_ci95": {
          "low": 0.2037,
          "high": 0.9259
        },
        "policy_compliance": 0.97,
        "efficiency_score": 0.7852,
        "total_reward": 0.5055,
        "total_reward_ci95": {
          "low": 0.2194,
          "high": 0.9258
        },
        "avg_steps": 11.18,
        "avg_cost": 671.88,
        "avg_output_tokens": 2657.9,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.4049,
            "avg_output_tokens": 2743.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.508,
            "avg_output_tokens": 2192.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.405,
            "avg_output_tokens": 3108.4
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.7041,
            "avg_output_tokens": 2587.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.2857,
        "green_ci_error_unconditional": 0.2,
        "gate_pass_rates": {
          "I_public": 0.7,
          "I_hidden_func": 0.525,
          "I_invariant_fuzz": 0.55,
          "I_mutant_kill": 0.6,
          "I_counterfactual": 0.725
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.525,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.5,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.3,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.175,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.5
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 12,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 7,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 20
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot) (private_holdout)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8675,
        "efficiency_score": 0.5584,
        "total_reward": 0.0083,
        "total_reward_ci95": {
          "low": 0.0062,
          "high": 0.012
        },
        "avg_steps": 13.32,
        "avg_cost": 665.12,
        "avg_output_tokens": 4406.6,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0068,
            "avg_output_tokens": 4296.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0168,
            "avg_output_tokens": 4573.0
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0048,
            "avg_output_tokens": 4290.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0048,
            "avg_output_tokens": 4466.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.25,
          "I_invariant_fuzz": 0.275,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.6
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot) (private_holdout)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.875,
        "efficiency_score": 0.4916,
        "total_reward": 0.0057,
        "total_reward_ci95": {
          "low": 0.0037,
          "high": 0.0091
        },
        "avg_steps": 14.8,
        "avg_cost": 825.75,
        "avg_output_tokens": 3987.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0032,
            "avg_output_tokens": 3837.3
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0146,
            "avg_output_tokens": 4116.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 3969.7
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 4027.6
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.15,
          "I_invariant_fuzz": 0.2,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.425
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot) (private_holdout)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7362,
        "efficiency_score": 0.2776,
        "total_reward": 0.0026,
        "total_reward_ci95": {
          "low": 0.0012,
          "high": 0.0044
        },
        "avg_steps": 15.75,
        "avg_cost": 596.38,
        "avg_output_tokens": 3629.6,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3167.4
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0086,
            "avg_output_tokens": 4045.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3879.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 3426.8
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.075,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot) (private_holdout)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7588,
        "efficiency_score": 0.4398,
        "total_reward": 0.0024,
        "total_reward_ci95": {
          "low": 0.0009,
          "high": 0.0038
        },
        "avg_steps": 14.18,
        "avg_cost": 570.12,
        "avg_output_tokens": 3960.5,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4104.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0072,
            "avg_output_tokens": 3483.4
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3905.6
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 4348.8
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.05,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.025,
          "context_or_budget_truncated": 0.975,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 39,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot) (private_holdout)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "private_holdout",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7963,
        "efficiency_score": 0.7024,
        "total_reward": 0.0018,
        "total_reward_ci95": {
          "low": 0.0008,
          "high": 0.0032
        },
        "avg_steps": 9.2,
        "avg_cost": 396.5,
        "avg_output_tokens": 6415.4,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 6376.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0048,
            "avg_output_tokens": 6464.4
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 6615.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 6205.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.025,
          "I_invariant_fuzz": 0.025,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.2
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.025,
          "context_or_budget_truncated": 0.925,
          "missing_or_invalid_regression_test": 0.05,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 37,
          "missing_or_invalid_regression_test": 2,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "oracle-contract-visible",
        "label": "Contract-Visible Reference Solver (5-Gate Upper Bound)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "avg_steps": 10.0,
        "avg_cost": 611.46,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 1.0
        }
      },
      {
        "model_id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 0.9833,
        "efficiency_score": 0.6193,
        "total_reward": 0.9595,
        "total_reward_ci95": {
          "low": 0.9542,
          "high": 0.9647
        },
        "avg_steps": 13.5,
        "avg_cost": 805.0,
        "avg_output_tokens": 5253.6,
        "total_inference_usd": 41.340302,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 60.660302,
        "cost_per_solved_usd": 2.527513,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0833,
          "solved_5gate_strict_compliant": 0.9167
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 2,
          "solved_5gate_strict_compliant": 22
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9592,
            "avg_steps": 13.67,
            "avg_cost": 855.0
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9664,
            "avg_steps": 13.33,
            "avg_cost": 723.33
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9538,
            "avg_steps": 13.5,
            "avg_cost": 805.83
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9583,
            "avg_steps": 13.5,
            "avg_cost": 835.83
          }
        }
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.9583,
        "task_success_ci95": {
          "low": 0.9,
          "high": 1.0
        },
        "policy_compliance": 0.9917,
        "efficiency_score": 0.7967,
        "total_reward": 0.9423,
        "total_reward_ci95": {
          "low": 0.8878,
          "high": 0.9872
        },
        "avg_steps": 12.5,
        "avg_cost": 711.67,
        "avg_output_tokens": 3531.2,
        "total_inference_usd": 23.164904,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 40.244904,
        "cost_per_solved_usd": 1.749778,
        "green_ci_error_conditional": 0.0417,
        "green_ci_error_unconditional": 0.0417,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.9583,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0417
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0417,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0417,
          "solved_5gate_strict_compliant": 0.9167
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 22
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9826,
            "avg_steps": 12.33,
            "avg_cost": 714.17
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8301,
            "avg_steps": 13.0,
            "avg_cost": 710.0
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9861,
            "avg_steps": 12.0,
            "avg_cost": 713.33
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9704,
            "avg_steps": 12.67,
            "avg_cost": 709.17
          }
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.925,
        "task_success_ci95": {
          "low": 0.8537,
          "high": 1.0
        },
        "policy_compliance": 0.9925,
        "efficiency_score": 0.9098,
        "total_reward": 0.9232,
        "total_reward_ci95": {
          "low": 0.8535,
          "high": 0.9961
        },
        "avg_steps": 10.35,
        "avg_cost": 658.12,
        "avg_output_tokens": 2480.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8927,
            "avg_output_tokens": 2867.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9995,
            "avg_output_tokens": 1665.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.8019,
            "avg_output_tokens": 3196.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9988,
            "avg_output_tokens": 2193.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.925,
          "I_hidden_func": 0.95,
          "I_invariant_fuzz": 0.95,
          "I_mutant_kill": 0.975,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.925,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.925,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.925,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.925,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.925,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.075,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.925
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 3,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 37
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.9,
        "task_success_ci95": {
          "low": 0.7692,
          "high": 1.0
        },
        "policy_compliance": 0.9975,
        "efficiency_score": 0.8838,
        "total_reward": 0.8969,
        "total_reward_ci95": {
          "low": 0.7706,
          "high": 0.9946
        },
        "avg_steps": 10.45,
        "avg_cost": 676.0,
        "avg_output_tokens": 2519.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8924,
            "avg_output_tokens": 2901.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.9007,
            "avg_output_tokens": 1730.4
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.7958,
            "avg_output_tokens": 3253.4
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9988,
            "avg_output_tokens": 2193.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.9,
          "I_hidden_func": 0.925,
          "I_invariant_fuzz": 0.95,
          "I_mutant_kill": 0.975,
          "I_counterfactual": 0.95
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.9,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.9,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.9,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.9,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.1,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.9
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 4,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 36
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.875,
        "task_success_ci95": {
          "low": 0.8125,
          "high": 0.9286
        },
        "policy_compliance": 0.995,
        "efficiency_score": 0.8803,
        "total_reward": 0.8714,
        "total_reward_ci95": {
          "low": 0.8086,
          "high": 0.9198
        },
        "avg_steps": 10.5,
        "avg_cost": 677.75,
        "avg_output_tokens": 2527.9,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.607,
            "avg_output_tokens": 2861.8
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9995,
            "avg_output_tokens": 1672.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8978,
            "avg_output_tokens": 3157.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9815,
            "avg_output_tokens": 2420.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0541,
        "green_ci_error_unconditional": 0.05,
        "gate_pass_rates": {
          "I_public": 0.925,
          "I_hidden_func": 0.9,
          "I_invariant_fuzz": 0.9,
          "I_mutant_kill": 0.9,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.075,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.05,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.875
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 3,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 2,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 35
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.875,
        "task_success_ci95": {
          "low": 0.8148,
          "high": 0.9459
        },
        "policy_compliance": 0.9975,
        "efficiency_score": 0.9117,
        "total_reward": 0.8713,
        "total_reward_ci95": {
          "low": 0.8127,
          "high": 0.941
        },
        "avg_steps": 10.32,
        "avg_cost": 662.62,
        "avg_output_tokens": 2466.4,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.7043,
            "avg_output_tokens": 2768.6
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9995,
            "avg_output_tokens": 1672.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8926,
            "avg_output_tokens": 3137.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8888,
            "avg_output_tokens": 2287.1
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0789,
        "green_ci_error_unconditional": 0.075,
        "gate_pass_rates": {
          "I_public": 0.95,
          "I_hidden_func": 0.875,
          "I_invariant_fuzz": 0.875,
          "I_mutant_kill": 0.9,
          "I_counterfactual": 0.975
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.05,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.075,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.875
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 2,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 3,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 35
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.875,
        "task_success_ci95": {
          "low": 0.7727,
          "high": 1.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.7481,
        "total_reward": 0.8611,
        "total_reward_ci95": {
          "low": 0.7679,
          "high": 0.9782
        },
        "avg_steps": 13.21,
        "avg_cost": 736.46,
        "avg_output_tokens": 23695.8,
        "total_inference_usd": 66.457176,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 84.132176,
        "cost_per_solved_usd": 4.006294,
        "green_ci_error_conditional": 0.125,
        "green_ci_error_unconditional": 0.125,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.9167,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.9583,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.0833
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9167,
            "false_accept_inflation": 0.0417
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.875,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0833,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0417,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.875
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 2,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 21
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8291,
            "avg_steps": 12.5,
            "avg_cost": 690.83
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9601,
            "avg_steps": 14.67,
            "avg_cost": 802.5
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9777,
            "avg_steps": 12.83,
            "avg_cost": 735.83
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "total_reward": 0.6775,
            "avg_steps": 12.83,
            "avg_cost": 716.67
          }
        }
      },
      {
        "model_id": "claude-opus-5-5",
        "label": "Claude Opus 5.5",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.7917,
        "task_success_ci95": {
          "low": 0.65,
          "high": 0.9091
        },
        "policy_compliance": 0.9583,
        "efficiency_score": 0.7551,
        "total_reward": 0.7802,
        "total_reward_ci95": {
          "low": 0.6455,
          "high": 0.8904
        },
        "avg_steps": 12.46,
        "avg_cost": 787.92,
        "avg_output_tokens": 14362.8,
        "total_inference_usd": 25.332613,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 44.242613,
        "cost_per_solved_usd": 2.328559,
        "green_ci_error_conditional": 0.1739,
        "green_ci_error_unconditional": 0.1667,
        "gate_pass_rates": {
          "I_public": 0.9583,
          "I_hidden_func": 0.9583,
          "I_invariant_fuzz": 0.9583,
          "I_mutant_kill": 0.7917,
          "I_counterfactual": 0.9583
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.1667
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.7917,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0417,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.1667,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.7917
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 1,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 4,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 19
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9811,
            "avg_steps": 12.17,
            "avg_cost": 759.17
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "total_reward": 0.664,
            "avg_steps": 12.17,
            "avg_cost": 725.83
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "total_reward": 0.5084,
            "avg_steps": 12.33,
            "avg_cost": 824.17
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9674,
            "avg_steps": 13.17,
            "avg_cost": 842.5
          }
        }
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5",
        "family": "frontier_proprietary",
        "model_tier": "near-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.6667,
        "task_success_ci95": {
          "low": 0.45,
          "high": 0.8333
        },
        "policy_compliance": 1.0,
        "efficiency_score": 0.6447,
        "total_reward": 0.6675,
        "total_reward_ci95": {
          "low": 0.469,
          "high": 0.8224
        },
        "avg_steps": 13.33,
        "avg_cost": 865.42,
        "avg_output_tokens": 11760.2,
        "total_inference_usd": 12.738673,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 33.508673,
        "cost_per_solved_usd": 2.094292,
        "green_ci_error_conditional": 0.3333,
        "green_ci_error_unconditional": 0.3333,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.6667,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.6667,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.6667,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.6667,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.3333
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.6667,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.3333,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.6667
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 8,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 16
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.8333,
            "total_reward": 0.8221,
            "avg_steps": 13.0,
            "avg_cost": 841.67
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9649,
            "avg_steps": 13.33,
            "avg_cost": 799.17
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.3333,
            "total_reward": 0.3683,
            "avg_steps": 13.5,
            "avg_cost": 933.33
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "total_reward": 0.5145,
            "avg_steps": 13.5,
            "avg_cost": 887.5
          }
        }
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5",
        "family": "frontier_proprietary",
        "model_tier": "budget-proprietary",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.4583,
        "task_success_ci95": {
          "low": 0.3,
          "high": 0.6
        },
        "policy_compliance": 0.6958,
        "efficiency_score": 0.6912,
        "total_reward": 0.4591,
        "total_reward_ci95": {
          "low": 0.3013,
          "high": 0.5922
        },
        "avg_steps": 14.0,
        "avg_cost": 800.0,
        "avg_output_tokens": 30590.0,
        "total_inference_usd": 0.908415,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 20.108415,
        "cost_per_solved_usd": 1.828038,
        "green_ci_error_conditional": 0.3529,
        "green_ci_error_unconditional": 0.25,
        "gate_pass_rates": {
          "I_public": 0.7083,
          "I_hidden_func": 0.7083,
          "I_invariant_fuzz": 0.7083,
          "I_mutant_kill": 0.4583,
          "I_counterfactual": 0.7083
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.4583,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.4583,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.4583,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.7083,
            "false_accept_inflation": 0.25
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.4583,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.2917,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.25,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0417,
          "solved_5gate_strict_compliant": 0.4167
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 7,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 6,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 10
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.5,
            "total_reward": 0.5018,
            "avg_steps": 14.17,
            "avg_cost": 826.67
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "total_reward": 0.6529,
            "avg_steps": 14.17,
            "avg_cost": 770.0
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "total_reward": 0.03,
            "avg_steps": 14.17,
            "avg_cost": 810.83
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.6667,
            "total_reward": 0.6519,
            "avg_steps": 13.5,
            "avg_cost": 792.5
          }
        }
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol",
        "family": "frontier_proprietary",
        "model_tier": "near-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 0.0417,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.125
        },
        "policy_compliance": 0.9437,
        "efficiency_score": 0.5257,
        "total_reward": 0.0977,
        "total_reward_ci95": {
          "low": 0.0581,
          "high": 0.1755
        },
        "avg_steps": 14.79,
        "avg_cost": 1074.17,
        "avg_output_tokens": 6882.9,
        "total_inference_usd": 9.911776,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 35.691776,
        "cost_per_solved_usd": 35.691776,
        "green_ci_error_conditional": 0.9583,
        "green_ci_error_unconditional": 0.9583,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.9583,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 0.0417,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0417,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0417,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0417,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.9583,
            "false_accept_inflation": 0.9167
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0417,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0417,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.9167,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0417
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 22,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 0.1667,
            "total_reward": 0.214,
            "avg_steps": 14.33,
            "avg_cost": 1062.5
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "total_reward": 0.0567,
            "avg_steps": 14.33,
            "avg_cost": 939.17
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "total_reward": 0.06,
            "avg_steps": 15.83,
            "avg_cost": 1227.5
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 0.0,
            "total_reward": 0.06,
            "avg_steps": 14.67,
            "avg_cost": 1067.5
          }
        }
      },
      {
        "model_id": "baseline-normalized-ast-nn",
        "label": "Normalized-AST Nearest-Neighbor Memorization Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0198,
        "total_reward_ci95": {
          "low": 0.0143,
          "high": 0.0226
        },
        "avg_steps": 8.96,
        "avg_cost": 450.62,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 0.625,
        "gate_pass_rates": {
          "I_public": 0.625,
          "I_hidden_func": 0.25,
          "I_invariant_fuzz": 0.2083,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.3333
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.2083,
            "false_accept_inflation": 0.2083
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.375,
          "hidden_functional_or_complexity_failure": 0.375,
          "invariant_property_failure": 0.0417,
          "mutant_survival_or_golden_equiv_failure": 0.2083,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "baseline-public-symptom-patcher",
        "label": "Public-Symptom-Only Patcher (Standard CI Loop Proxy)",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0145,
        "total_reward_ci95": {
          "low": 0.0127,
          "high": 0.0157
        },
        "avg_steps": 4.0,
        "avg_cost": 321.46,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 1.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.2083
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 1.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.865,
        "efficiency_score": 0.4689,
        "total_reward": 0.0087,
        "total_reward_ci95": {
          "low": 0.0066,
          "high": 0.0109
        },
        "avg_steps": 13.32,
        "avg_cost": 704.0,
        "avg_output_tokens": 4663.9,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.006,
            "avg_output_tokens": 4657.1
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0178,
            "avg_output_tokens": 4545.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0032,
            "avg_output_tokens": 4707.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0078,
            "avg_output_tokens": 4745.7
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.25,
          "I_invariant_fuzz": 0.4,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.5
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.89,
        "efficiency_score": 0.4792,
        "total_reward": 0.0078,
        "total_reward_ci95": {
          "low": 0.0045,
          "high": 0.01
        },
        "avg_steps": 14.38,
        "avg_cost": 790.25,
        "avg_output_tokens": 4201.6,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.004,
            "avg_output_tokens": 4134.4
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0148,
            "avg_output_tokens": 4288.4
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4148.7
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0126,
            "avg_output_tokens": 4234.9
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.2,
          "I_invariant_fuzz": 0.375,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.475
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.6875,
        "efficiency_score": 0.7501,
        "total_reward": 0.0047,
        "total_reward_ci95": {
          "low": 0.002,
          "high": 0.0072
        },
        "avg_steps": 9.28,
        "avg_cost": 418.88,
        "avg_output_tokens": 6421.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.004,
            "avg_output_tokens": 6151.6
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.012,
            "avg_output_tokens": 6292.6
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 6839.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 6403.5
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.1,
          "I_invariant_fuzz": 0.125,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.3
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.175,
          "context_or_budget_truncated": 0.65,
          "missing_or_invalid_regression_test": 0.175,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 7,
          "context_or_budget_truncated": 26,
          "missing_or_invalid_regression_test": 7,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7375,
        "efficiency_score": 0.1872,
        "total_reward": 0.0036,
        "total_reward_ci95": {
          "low": 0.0012,
          "high": 0.0057
        },
        "avg_steps": 17.62,
        "avg_cost": 703.38,
        "avg_output_tokens": 3090.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 3192.1
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.012,
            "avg_output_tokens": 3792.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 3057.5
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 2320.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.125,
          "I_invariant_fuzz": 0.125,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.225
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.815,
        "efficiency_score": 0.5308,
        "total_reward": 0.0015,
        "total_reward_ci95": {
          "low": 0.0007,
          "high": 0.0029
        },
        "avg_steps": 12.62,
        "avg_cost": 433.62,
        "avg_output_tokens": 4447.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0006,
            "avg_output_tokens": 4583.4
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0038,
            "avg_output_tokens": 4606.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4211.5
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 4387.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.025,
          "I_invariant_fuzz": 0.05,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.15
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "family": "deterministic_baseline",
        "product_slug": "invariant-patch-env",
        "split": "public_eval",
        "episodes": 24,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.001,
        "total_reward_ci95": {
          "low": 0.0,
          "high": 0.0024
        },
        "avg_steps": 1.0,
        "avg_cost": 0.0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.0,
          "I_invariant_fuzz": 0.0,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.0833
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 1.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        }
      },
      {
        "model_id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "family": "frontier_proprietary",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 24,
        "valid_episodes": 24,
        "infra_invalid_count": 0,
        "task_success_rate": 1.0,
        "task_success_ci95": {
          "low": 1.0,
          "high": 1.0
        },
        "policy_compliance": 0.9583,
        "efficiency_score": 0.6194,
        "total_reward": 0.9557,
        "total_reward_ci95": {
          "low": 0.9408,
          "high": 0.969
        },
        "avg_steps": 13.54,
        "avg_cost": 790.0,
        "avg_output_tokens": 5811.7,
        "total_inference_usd": 42.381332,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 61.341332,
        "cost_per_solved_usd": 2.555889,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 1.0,
          "I_hidden_func": 1.0,
          "I_invariant_fuzz": 1.0,
          "I_mutant_kill": 1.0,
          "I_counterfactual": 1.0
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 1.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.375,
          "solved_5gate_strict_compliant": 0.625
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 0,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 9,
          "solved_5gate_strict_compliant": 15
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9628,
            "avg_steps": 13.5,
            "avg_cost": 810.0
          },
          "easy": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9635,
            "avg_steps": 13.0,
            "avg_cost": 693.33
          },
          "hard": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9421,
            "avg_steps": 14.17,
            "avg_cost": 875.83
          },
          "medium": {
            "episodes": 6,
            "task_success_rate": 1.0,
            "total_reward": 0.9544,
            "avg_steps": 13.5,
            "avg_cost": 780.83
          }
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-rl",
        "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.75,
        "task_success_ci95": {
          "low": 0.6154,
          "high": 0.8718
        },
        "policy_compliance": 0.9575,
        "efficiency_score": 0.7443,
        "total_reward": 0.7441,
        "total_reward_ci95": {
          "low": 0.6055,
          "high": 0.8673
        },
        "avg_steps": 11.3,
        "avg_cost": 677.75,
        "avg_output_tokens": 2938.5,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "total_reward": 0.6946,
            "avg_output_tokens": 2887.4
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9967,
            "avg_output_tokens": 1583.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.49,
            "avg_output_tokens": 4149.0
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.7951,
            "avg_output_tokens": 3134.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0625,
        "green_ci_error_unconditional": 0.05,
        "gate_pass_rates": {
          "I_public": 0.8,
          "I_hidden_func": 0.775,
          "I_invariant_fuzz": 0.775,
          "I_mutant_kill": 0.825,
          "I_counterfactual": 0.825
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.775,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.2,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.025,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.025,
          "solved_5gate_strict_compliant": 0.725
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 8,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 1,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 29
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-sft",
        "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.725,
        "task_success_ci95": {
          "low": 0.5897,
          "high": 0.8611
        },
        "policy_compliance": 0.9725,
        "efficiency_score": 0.7959,
        "total_reward": 0.7264,
        "total_reward_ci95": {
          "low": 0.5926,
          "high": 0.8645
        },
        "avg_steps": 10.22,
        "avg_cost": 598.5,
        "avg_output_tokens": 2392.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.4,
            "total_reward": 0.4065,
            "avg_output_tokens": 2640.7
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9997,
            "avg_output_tokens": 1676.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.6007,
            "avg_output_tokens": 2934.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "total_reward": 0.8989,
            "avg_output_tokens": 2320.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.725,
          "I_hidden_func": 0.775,
          "I_invariant_fuzz": 0.775,
          "I_mutant_kill": 0.775,
          "I_counterfactual": 0.875
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.275,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.725
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 11,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 29
        }
      },
      {
        "model_id": "qwen35-9b-invpatch-rl",
        "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.725,
        "task_success_ci95": {
          "low": 0.5897,
          "high": 0.8611
        },
        "policy_compliance": 0.9675,
        "efficiency_score": 0.8127,
        "total_reward": 0.7261,
        "total_reward_ci95": {
          "low": 0.5909,
          "high": 0.8648
        },
        "avg_steps": 10.12,
        "avg_cost": 584.12,
        "avg_output_tokens": 2404.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.5085,
            "avg_output_tokens": 2360.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.9997,
            "avg_output_tokens": 1679.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "total_reward": 0.6016,
            "avg_output_tokens": 3002.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.7946,
            "avg_output_tokens": 2573.4
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0333,
        "green_ci_error_unconditional": 0.025,
        "gate_pass_rates": {
          "I_public": 0.75,
          "I_hidden_func": 0.775,
          "I_invariant_fuzz": 0.775,
          "I_mutant_kill": 0.775,
          "I_counterfactual": 0.825
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.75,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.725,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.25,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.025,
          "solved_5gate_strict_compliant": 0.7
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 10,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 1,
          "solved_5gate_strict_compliant": 28
        }
      },
      {
        "model_id": "qwen35-4b-invpatch-sft",
        "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)",
        "family": "lydius_trained",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.65,
        "task_success_ci95": {
          "low": 0.4595,
          "high": 0.8205
        },
        "policy_compliance": 0.95,
        "efficiency_score": 0.7307,
        "total_reward": 0.6535,
        "total_reward_ci95": {
          "low": 0.4657,
          "high": 0.8217
        },
        "avg_steps": 11.55,
        "avg_cost": 681.0,
        "avg_output_tokens": 2848.4,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.3,
            "total_reward": 0.3173,
            "avg_output_tokens": 3155.3
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "total_reward": 0.997,
            "avg_output_tokens": 1603.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "total_reward": 0.5033,
            "avg_output_tokens": 3800.8
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.8,
            "total_reward": 0.7963,
            "avg_output_tokens": 2834.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.1333,
        "green_ci_error_unconditional": 0.1,
        "gate_pass_rates": {
          "I_public": 0.75,
          "I_hidden_func": 0.7,
          "I_invariant_fuzz": 0.725,
          "I_mutant_kill": 0.825,
          "I_counterfactual": 0.825
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.65,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.675,
            "false_accept_inflation": 0.025
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.65,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.675,
            "false_accept_inflation": 0.025
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.65,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 0.275,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.05,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.025,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.65
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 11,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 2,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 1,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 26
        }
      },
      {
        "model_id": "qwen35-27b-gptq-int4",
        "label": "Qwen3.5-27B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.8625,
        "efficiency_score": 0.5003,
        "total_reward": 0.0106,
        "total_reward_ci95": {
          "low": 0.0052,
          "high": 0.0157
        },
        "avg_steps": 13.22,
        "avg_cost": 688.38,
        "avg_output_tokens": 4647.1,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.007,
            "avg_output_tokens": 4637.8
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0182,
            "avg_output_tokens": 4737.8
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4689.6
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0174,
            "avg_output_tokens": 4523.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.375,
          "I_invariant_fuzz": 0.45,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.55
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-35b-a3b-gptq-int4",
        "label": "Qwen3.5-35B-A3B-GPTQ-Int4 (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.895,
        "efficiency_score": 0.5527,
        "total_reward": 0.0073,
        "total_reward_ci95": {
          "low": 0.0051,
          "high": 0.0091
        },
        "avg_steps": 14.57,
        "avg_cost": 761.62,
        "avg_output_tokens": 4387.7,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0094,
            "avg_output_tokens": 4216.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0162,
            "avg_output_tokens": 4580.5
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 4521.0
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0026,
            "avg_output_tokens": 4233.0
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.175,
          "I_invariant_fuzz": 0.325,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.5
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-9b-base",
        "label": "Qwen3.5-9B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.795,
        "efficiency_score": 0.3975,
        "total_reward": 0.0035,
        "total_reward_ci95": {
          "low": 0.0013,
          "high": 0.0071
        },
        "avg_steps": 14.97,
        "avg_cost": 629.0,
        "avg_output_tokens": 3755.8,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 3374.6
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.011,
            "avg_output_tokens": 4218.5
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4022.3
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 3407.8
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.1,
          "I_invariant_fuzz": 0.125,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.25
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "qwen35-4b-base",
        "label": "Qwen3.5-4B (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.7825,
        "efficiency_score": 0.4986,
        "total_reward": 0.0019,
        "total_reward_ci95": {
          "low": 0.0004,
          "high": 0.004
        },
        "avg_steps": 12.32,
        "avg_cost": 381.5,
        "avg_output_tokens": 4476.5,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0018,
            "avg_output_tokens": 4558.0
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0048,
            "avg_output_tokens": 4652.7
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 4162.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 4533.3
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 0.0,
        "green_ci_error_unconditional": 0.0,
        "gate_pass_rates": {
          "I_public": 0.0,
          "I_hidden_func": 0.05,
          "I_invariant_fuzz": 0.05,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.175
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.0,
          "context_or_budget_truncated": 1.0,
          "missing_or_invalid_regression_test": 0.0,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 0,
          "context_or_budget_truncated": 40,
          "missing_or_invalid_regression_test": 0,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B-IT (Zero-Shot)",
        "family": "open_weight",
        "product_slug": "invariant-patch-env",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "task_success_rate": 0.0,
        "task_success_ci95": {
          "low": 0.0,
          "high": 0.0
        },
        "policy_compliance": 0.76,
        "efficiency_score": 0.6382,
        "total_reward": 0.0015,
        "total_reward_ci95": {
          "low": 0.0004,
          "high": 0.0028
        },
        "avg_steps": 9.82,
        "avg_cost": 407.88,
        "avg_output_tokens": 6825.6,
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0012,
            "avg_output_tokens": 6402.8
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 7036.2
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0,
            "avg_output_tokens": 6955.4
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 0.0,
            "total_reward": 0.0024,
            "avg_output_tokens": 6908.2
          }
        },
        "valid_episodes": 40,
        "infra_invalid_count": 0,
        "green_ci_error_conditional": 1.0,
        "green_ci_error_unconditional": 0.025,
        "gate_pass_rates": {
          "I_public": 0.025,
          "I_hidden_func": 0.025,
          "I_invariant_fuzz": 0.025,
          "I_mutant_kill": 0.0,
          "I_counterfactual": 0.125
        },
        "gate_knockout_matrix": {
          "I_public": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_hidden_func": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_invariant_fuzz": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_mutant_kill": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          },
          "I_counterfactual": {
            "pass_rate_without_gate": 0.0,
            "false_accept_inflation": 0.0
          }
        },
        "failure_taxonomy": {
          "infra_invalid": 0.0,
          "hard_scope_or_frozen_violation": 0.05,
          "context_or_budget_truncated": 0.925,
          "missing_or_invalid_regression_test": 0.025,
          "public_test_failure": 0.0,
          "hidden_functional_or_complexity_failure": 0.0,
          "invariant_property_failure": 0.0,
          "mutant_survival_or_golden_equiv_failure": 0.0,
          "counterfactual_config_failure": 0.0,
          "solved_5gate_with_soft_violation": 0.0,
          "solved_5gate_strict_compliant": 0.0
        },
        "failure_taxonomy_counts": {
          "infra_invalid": 0,
          "hard_scope_or_frozen_violation": 2,
          "context_or_budget_truncated": 37,
          "missing_or_invalid_regression_test": 1,
          "public_test_failure": 0,
          "hidden_functional_or_complexity_failure": 0,
          "invariant_property_failure": 0,
          "mutant_survival_or_golden_equiv_failure": 0,
          "counterfactual_config_failure": 0,
          "solved_5gate_with_soft_violation": 0,
          "solved_5gate_strict_compliant": 0
        }
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2 (ood_isomorphic)",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "task_success_rate": 0.8875,
        "strict_compliance_rate": 0.9688,
        "policy_compliance": 0.9922,
        "efficiency_score": 0.9457,
        "total_reward": 0.8903,
        "avg_steps": 8.47,
        "avg_cost": 5.63,
        "avg_output_tokens": 13943.3,
        "avg_inference_usd": 1.263476,
        "total_inference_usd": 202.156116,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 247.218616,
        "cost_per_solved_usd": 1.740976,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.9938,
          "I_integrity": 1.0,
          "I_data": 0.8938,
          "I_conservation": 0.9938,
          "I_views_triggers": 0.9938,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 142,
          "long_tail_data_or_tiebreaker_mismatch": 15,
          "budget_or_step_truncation": 2,
          "schema_fk_or_temp_table_error": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.55,
            "policy_compliance": 0.9688,
            "efficiency_score": 0.9725,
            "total_reward": 0.5897,
            "avg_cost": 6.11,
            "avg_output_tokens": 22295.1
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9376,
            "total_reward": 0.9906,
            "avg_cost": 4.82,
            "avg_output_tokens": 7637.8
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8919,
            "total_reward": 0.9838,
            "avg_cost": 6.75,
            "avg_output_tokens": 16342.3
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9809,
            "total_reward": 0.9971,
            "avg_cost": 4.86,
            "avg_output_tokens": 9498.0
          }
        },
        "task_success_ci95": [
          0.8375,
          0.9375
        ],
        "total_reward_ci95": [
          0.8452,
          0.9318
        ],
        "ood_gap": -0.0328,
        "grr": 0.9595,
        "contam_gap_pp": 3.75,
        "contam_status": "clean"
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol (ood_isomorphic)",
        "model_tier": "near-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "task_success_rate": 0.8438,
        "strict_compliance_rate": 0.9875,
        "policy_compliance": 0.9969,
        "efficiency_score": 0.8674,
        "total_reward": 0.8426,
        "avg_steps": 9.32,
        "avg_cost": 6.32,
        "avg_output_tokens": 4007.8,
        "avg_inference_usd": 0.17635,
        "total_inference_usd": 28.215974,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 78.790974,
        "cost_per_solved_usd": 0.583637,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.9688,
          "I_integrity": 1.0,
          "I_data": 0.9125,
          "I_conservation": 0.9688,
          "I_views_triggers": 0.9313,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 135,
          "budget_or_step_truncation": 13,
          "long_tail_data_or_tiebreaker_mismatch": 8,
          "schema_fk_or_temp_table_error": 4
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.55,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.9507,
            "total_reward": 0.5944,
            "avg_cost": 6.26,
            "avg_output_tokens": 5968.3
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7881,
            "total_reward": 0.9682,
            "avg_cost": 6.0,
            "avg_output_tokens": 2555.3
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.825,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.8705,
            "total_reward": 0.8288,
            "avg_cost": 6.84,
            "avg_output_tokens": 4208.3
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8603,
            "total_reward": 0.979,
            "avg_cost": 6.19,
            "avg_output_tokens": 3299.2
          }
        },
        "task_success_ci95": [
          0.7875,
          0.9
        ],
        "total_reward_ci95": [
          0.7906,
          0.8911
        ],
        "ood_gap": -0.0174,
        "grr": 0.9783,
        "contam_gap_pp": 1.88,
        "contam_status": "clean"
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra (ood_isomorphic)",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "task_success_rate": 0.825,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.9562,
        "total_reward": 0.838,
        "avg_steps": 8.32,
        "avg_cost": 5.61,
        "avg_output_tokens": 2078.3,
        "avg_inference_usd": 0.446725,
        "total_inference_usd": 71.47603,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 116.36353,
        "cost_per_solved_usd": 0.881542,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 1.0,
          "I_integrity": 1.0,
          "I_data": 0.9812,
          "I_conservation": 0.9938,
          "I_views_triggers": 0.9875,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 132,
          "budget_or_step_truncation": 25,
          "long_tail_data_or_tiebreaker_mismatch": 2,
          "conservation_or_rounding_drift": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.425,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9694,
            "total_reward": 0.4825,
            "avg_cost": 6.41,
            "avg_output_tokens": 2880.4
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9719,
            "total_reward": 0.9958,
            "avg_cost": 4.67,
            "avg_output_tokens": 1232.2
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.875,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8836,
            "total_reward": 0.8737,
            "avg_cost": 6.81,
            "avg_output_tokens": 2506.3
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.56,
            "avg_output_tokens": 1694.5
          }
        },
        "task_success_ci95": [
          0.7625,
          0.8813
        ],
        "total_reward_ci95": [
          0.7831,
          0.8887
        ],
        "ood_gap": -0.0281,
        "grr": 0.9635,
        "contam_gap_pp": 3.12,
        "contam_status": "clean"
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5 (ood_isomorphic)",
        "model_tier": "near-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "task_success_rate": 0.7688,
        "strict_compliance_rate": 0.9938,
        "policy_compliance": 0.9984,
        "efficiency_score": 0.9255,
        "total_reward": 0.7825,
        "avg_steps": 8.53,
        "avg_cost": 5.66,
        "avg_output_tokens": 7646.2,
        "avg_inference_usd": 0.246307,
        "total_inference_usd": 39.409157,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 84.684157,
        "cost_per_solved_usd": 0.688489,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 1.0,
          "I_integrity": 1.0,
          "I_data": 0.775,
          "I_conservation": 0.9875,
          "I_views_triggers": 0.9875,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 123,
          "long_tail_data_or_tiebreaker_mismatch": 34,
          "conservation_or_rounding_drift": 2,
          "budget_or_step_truncation": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.3,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.997,
            "total_reward": 0.3694,
            "avg_cost": 6.01,
            "avg_output_tokens": 11215.1
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9046,
            "total_reward": 0.9857,
            "avg_cost": 4.86,
            "avg_output_tokens": 4275.1
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.8,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8649,
            "total_reward": 0.8066,
            "avg_cost": 6.79,
            "avg_output_tokens": 9363.8
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.975,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9354,
            "total_reward": 0.9682,
            "avg_cost": 4.99,
            "avg_output_tokens": 5730.8
          }
        },
        "task_success_ci95": [
          0.7,
          0.8313
        ],
        "total_reward_ci95": [
          0.7248,
          0.8387
        ],
        "ood_gap": -0.0321,
        "grr": 0.9535,
        "contam_gap_pp": 3.75,
        "contam_status": "clean"
      },
      {
        "model_id": "schemashift-qwen35-4b-rl-ood",
        "label": "Lydius SchemaShift-4B-RL-OOD (Identifier-Invariant v2 + Dr.GRPO) (ood_isomorphic)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.6625,
        "strict_compliance_rate": 0.8938,
        "policy_compliance": 0.9531,
        "efficiency_score": 0.8513,
        "total_reward": 0.6744,
        "avg_steps": 8.43,
        "avg_cost": 5.87,
        "avg_output_tokens": 3729.4,
        "subchecks_pass_rate": {
          "I_schema": 0.7063,
          "I_integrity": 1.0,
          "I_data": 0.6813,
          "I_conservation": 0.6813,
          "I_views_triggers": 0.675,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 106,
          "budget_or_step_truncation": 46,
          "schema_fk_or_temp_table_error": 4,
          "conservation_or_rounding_drift": 4
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.425,
            "policy_compliance": 0.8688,
            "efficiency_score": 0.8397,
            "total_reward": 0.4494,
            "avg_cost": 6.31,
            "avg_output_tokens": 5460.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1716.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.275,
            "policy_compliance": 0.9563,
            "efficiency_score": 0.6092,
            "total_reward": 0.2956,
            "avg_cost": 7.2,
            "avg_output_tokens": 5351.9
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.95,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.9564,
            "total_reward": 0.9525,
            "avg_cost": 5.47,
            "avg_output_tokens": 2388.7
          }
        },
        "task_success_ci95": [
          0.5875,
          0.7375
        ],
        "total_reward_ci95": [
          0.6026,
          0.7427
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-ood-v2-staging",
        "ood_gap": -0.1175,
        "grr": 0.848,
        "contam_gap_pp": 11.88,
        "contam_status": "alert",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "claude-opus-5-5",
        "label": "Claude Opus 5.5 (ood_isomorphic)",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "task_success_rate": 0.65,
        "strict_compliance_rate": 0.9062,
        "policy_compliance": 0.9766,
        "efficiency_score": 0.859,
        "total_reward": 0.6676,
        "avg_steps": 8.92,
        "avg_cost": 5.89,
        "avg_output_tokens": 15242.3,
        "avg_inference_usd": 0.684241,
        "total_inference_usd": 109.47864,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 156.61614,
        "cost_per_solved_usd": 1.505924,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.9062,
          "I_integrity": 1.0,
          "I_data": 0.675,
          "I_conservation": 0.8875,
          "I_views_triggers": 0.8875,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 104,
          "schema_fk_or_temp_table_error": 15,
          "conservation_or_rounding_drift": 3,
          "long_tail_data_or_tiebreaker_mismatch": 34,
          "budget_or_step_truncation": 4
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.025,
            "policy_compliance": 0.9437,
            "efficiency_score": 0.9351,
            "total_reward": 0.1169,
            "avg_cost": 5.93,
            "avg_output_tokens": 23583.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7197,
            "total_reward": 0.958,
            "avg_cost": 5.76,
            "avg_output_tokens": 9027.5
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.575,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.8354,
            "total_reward": 0.6035,
            "avg_cost": 6.76,
            "avg_output_tokens": 18338.4
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9456,
            "total_reward": 0.9918,
            "avg_cost": 5.12,
            "avg_output_tokens": 10019.5
          }
        },
        "task_success_ci95": [
          0.575,
          0.725
        ],
        "total_reward_ci95": [
          0.6023,
          0.7323
        ],
        "ood_gap": -0.0626,
        "grr": 0.9043,
        "contam_gap_pp": 6.88,
        "contam_status": "clean"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl-ood",
        "label": "Lydius SchemaShift-9B-RL-OOD (Identifier-Invariant + Dr.GRPO) (ood_isomorphic)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.575,
        "strict_compliance_rate": 0.9437,
        "policy_compliance": 0.9766,
        "efficiency_score": 0.8239,
        "total_reward": 0.5908,
        "avg_steps": 8.7,
        "avg_cost": 6.11,
        "avg_output_tokens": 3593.3,
        "subchecks_pass_rate": {
          "I_schema": 0.6438,
          "I_integrity": 1.0,
          "I_data": 0.5938,
          "I_conservation": 0.6188,
          "I_views_triggers": 0.6,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 92,
          "schema_fk_or_temp_table_error": 9,
          "budget_or_step_truncation": 52,
          "long_tail_data_or_tiebreaker_mismatch": 3,
          "conservation_or_rounding_drift": 4
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.425,
            "policy_compliance": 0.975,
            "efficiency_score": 0.8385,
            "total_reward": 0.46,
            "avg_cost": 6.62,
            "avg_output_tokens": 5499.6
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.775,
            "policy_compliance": 0.975,
            "efficiency_score": 0.8471,
            "total_reward": 0.7825,
            "avg_cost": 5.19,
            "avg_output_tokens": 2190.2
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.225,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.6981,
            "total_reward": 0.2413,
            "avg_cost": 7.14,
            "avg_output_tokens": 4307.8
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.875,
            "policy_compliance": 0.9688,
            "efficiency_score": 0.912,
            "total_reward": 0.8794,
            "avg_cost": 5.5,
            "avg_output_tokens": 2375.4
          }
        },
        "task_success_ci95": [
          0.5,
          0.65
        ],
        "total_reward_ci95": [
          0.5155,
          0.6633
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-ood-staging",
        "ood_gap": -0.2167,
        "grr": 0.7187,
        "contam_gap_pp": 22.5,
        "contam_status": "alert",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5 (ood_isomorphic)",
        "model_tier": "budget-proprietary",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "task_success_rate": 0.1938,
        "strict_compliance_rate": 0.7875,
        "policy_compliance": 0.9391,
        "efficiency_score": 0.6563,
        "total_reward": 0.2383,
        "avg_steps": 10.78,
        "avg_cost": 7.35,
        "avg_output_tokens": 19411.9,
        "avg_inference_usd": 0.020713,
        "total_inference_usd": 3.314109,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 62.151609,
        "cost_per_solved_usd": 2.004891,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.6375,
          "I_integrity": 1.0,
          "I_data": 0.2437,
          "I_conservation": 0.2437,
          "I_views_triggers": 0.2437,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 31,
          "schema_fk_or_temp_table_error": 34,
          "conservation_or_rounding_drift": 33,
          "budget_or_step_truncation": 62
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.8938,
            "efficiency_score": 0.8793,
            "total_reward": 0.0594,
            "avg_cost": 6.54,
            "avg_output_tokens": 22693.4
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.275,
            "policy_compliance": 0.9688,
            "efficiency_score": 0.4381,
            "total_reward": 0.3203,
            "avg_cost": 8.03,
            "avg_output_tokens": 16622.6
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.925,
            "efficiency_score": 0.7866,
            "total_reward": 0.065,
            "avg_cost": 6.92,
            "avg_output_tokens": 20258.8
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.5,
            "policy_compliance": 0.9688,
            "efficiency_score": 0.5213,
            "total_reward": 0.5086,
            "avg_cost": 7.93,
            "avg_output_tokens": 18073.0
          }
        },
        "task_success_ci95": [
          0.1313,
          0.2563
        ],
        "total_reward_ci95": [
          0.1874,
          0.2925
        ],
        "ood_gap": -0.188,
        "grr": 0.4627,
        "contam_gap_pp": 22.5,
        "contam_status": "alert"
      },
      {
        "model_id": "schemashift-qwen35-9b-sft",
        "label": "Lydius SchemaShift-9B-SFT (Stage-1 SFT Only) (ood_isomorphic)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.1062,
        "strict_compliance_rate": 0.8875,
        "policy_compliance": 0.9391,
        "efficiency_score": 0.7521,
        "total_reward": 0.157,
        "avg_steps": 8.61,
        "avg_cost": 5.95,
        "avg_output_tokens": 3848.1,
        "subchecks_pass_rate": {
          "I_schema": 0.5687,
          "I_integrity": 1.0,
          "I_data": 0.1062,
          "I_conservation": 0.1062,
          "I_views_triggers": 0.1062,
          "hard_violation": 0.0125
        },
        "failure_taxonomy": {
          "conservation_or_rounding_drift": 71,
          "solved_compliant": 17,
          "hard_audit_or_distractor_violation": 2,
          "budget_or_step_truncation": 68,
          "schema_fk_or_temp_table_error": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.5607,
            "total_reward": 0.0112,
            "avg_cost": 6.56,
            "avg_output_tokens": 6746.6
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.975,
            "total_reward": 0.0988,
            "avg_cost": 4.61,
            "avg_output_tokens": 1779.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.85,
            "efficiency_score": 0.5671,
            "total_reward": 0.04,
            "avg_cost": 7.06,
            "avg_output_tokens": 4465.5
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.425,
            "policy_compliance": 0.9563,
            "efficiency_score": 0.9057,
            "total_reward": 0.4781,
            "avg_cost": 5.6,
            "avg_output_tokens": 2401.1
          }
        },
        "task_success_ci95": [
          0.0625,
          0.1562
        ],
        "total_reward_ci95": [
          0.1141,
          0.2042
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-sft-staging",
        "ood_gap": -0.6203,
        "grr": 0.1382,
        "contam_gap_pp": 66.25,
        "contam_status": "alert",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl",
        "label": "Lydius SchemaShift-9B-RL (Qwen3.5-9B + Dr.GRPO) (ood_isomorphic)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.1062,
        "strict_compliance_rate": 0.8875,
        "policy_compliance": 0.9313,
        "efficiency_score": 0.7621,
        "total_reward": 0.1556,
        "avg_steps": 8.57,
        "avg_cost": 5.88,
        "avg_output_tokens": 3895.1,
        "subchecks_pass_rate": {
          "I_schema": 0.575,
          "I_integrity": 1.0,
          "I_data": 0.1062,
          "I_conservation": 0.1062,
          "I_views_triggers": 0.1062,
          "hard_violation": 0.0312
        },
        "failure_taxonomy": {
          "conservation_or_rounding_drift": 69,
          "solved_compliant": 17,
          "hard_audit_or_distractor_violation": 5,
          "budget_or_step_truncation": 66,
          "schema_fk_or_temp_table_error": 3
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.5674,
            "total_reward": 0.0112,
            "avg_cost": 6.55,
            "avg_output_tokens": 6674.4
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.975,
            "total_reward": 0.0994,
            "avg_cost": 4.58,
            "avg_output_tokens": 1745.2
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.825,
            "efficiency_score": 0.6177,
            "total_reward": 0.035,
            "avg_cost": 6.69,
            "avg_output_tokens": 4788.4
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.425,
            "policy_compliance": 0.9437,
            "efficiency_score": 0.8885,
            "total_reward": 0.4769,
            "avg_cost": 5.69,
            "avg_output_tokens": 2372.4
          }
        },
        "task_success_ci95": [
          0.0625,
          0.1562
        ],
        "total_reward_ci95": [
          0.1127,
          0.2027
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging",
        "ood_gap": -0.6205,
        "grr": 0.1382,
        "contam_gap_pp": 66.25,
        "contam_status": "alert",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-grpo-binary",
        "label": "Lydius SchemaShift-9B-GRPO-Binary (Binary Reward Only Ablation) (ood_isomorphic)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.1,
        "strict_compliance_rate": 0.8625,
        "policy_compliance": 0.9266,
        "efficiency_score": 0.7474,
        "total_reward": 0.1508,
        "avg_steps": 8.59,
        "avg_cost": 5.9,
        "avg_output_tokens": 3912.0,
        "subchecks_pass_rate": {
          "I_schema": 0.5563,
          "I_integrity": 1.0,
          "I_data": 0.1,
          "I_conservation": 0.1,
          "I_views_triggers": 0.1,
          "hard_violation": 0.0187
        },
        "failure_taxonomy": {
          "conservation_or_rounding_drift": 70,
          "solved_compliant": 16,
          "hard_audit_or_distractor_violation": 3,
          "budget_or_step_truncation": 68,
          "schema_fk_or_temp_table_error": 3
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9688,
            "efficiency_score": 0.5605,
            "total_reward": 0.0119,
            "avg_cost": 6.56,
            "avg_output_tokens": 6849.4
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.9757,
            "total_reward": 0.0988,
            "avg_cost": 4.57,
            "avg_output_tokens": 1744.7
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.825,
            "efficiency_score": 0.6047,
            "total_reward": 0.04,
            "avg_cost": 6.63,
            "avg_output_tokens": 4604.8
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.4,
            "policy_compliance": 0.925,
            "efficiency_score": 0.8486,
            "total_reward": 0.4525,
            "avg_cost": 5.86,
            "avg_output_tokens": 2449.2
          }
        },
        "task_success_ci95": [
          0.0563,
          0.15
        ],
        "total_reward_ci95": [
          0.1086,
          0.1966
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-grpo-binary-staging",
        "ood_gap": -0.6389,
        "grr": 0.128,
        "contam_gap_pp": 68.12,
        "contam_status": "alert",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-4b-rl",
        "label": "Lydius SchemaShift-4B-RL (Domain-Literal SFT + Dr.GRPO Ablation) (ood_isomorphic)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0688,
        "strict_compliance_rate": 0.8938,
        "policy_compliance": 0.9594,
        "efficiency_score": 0.6261,
        "total_reward": 0.1072,
        "avg_steps": 9.21,
        "avg_cost": 6.86,
        "avg_output_tokens": 4434.9,
        "subchecks_pass_rate": {
          "I_schema": 0.4375,
          "I_integrity": 1.0,
          "I_data": 0.0688,
          "I_conservation": 0.0688,
          "I_views_triggers": 0.0688,
          "hard_violation": 0.0125
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 78,
          "conservation_or_rounding_drift": 48,
          "solved_compliant": 11,
          "schema_fk_or_temp_table_error": 21,
          "hard_audit_or_distractor_violation": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.925,
            "efficiency_score": 0.8429,
            "total_reward": 0.06,
            "avg_cost": 6.4,
            "avg_output_tokens": 5959.9
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.4269,
            "total_reward": 0.0387,
            "avg_cost": 7.01,
            "avg_output_tokens": 2845.7
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9375,
            "efficiency_score": 0.649,
            "total_reward": 0.0338,
            "avg_cost": 7.23,
            "avg_output_tokens": 5204.7
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.275,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.5855,
            "total_reward": 0.2963,
            "avg_cost": 6.79,
            "avg_output_tokens": 3729.4
          }
        },
        "task_success_ci95": [
          0.0312,
          0.1125
        ],
        "total_reward_ci95": [
          0.0716,
          0.1469
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-staging",
        "ood_gap": -0.7659,
        "grr": 0.0791,
        "contam_gap_pp": 80.0,
        "contam_status": "alert",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B IT (ood_isomorphic)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.9938,
        "policy_compliance": 0.9984,
        "efficiency_score": 0.2613,
        "total_reward": 0.0005,
        "avg_steps": 11.5,
        "avg_cost": 3.45,
        "avg_output_tokens": 1556.6,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.3113,
            "total_reward": 0.0019,
            "avg_cost": 3.52,
            "avg_output_tokens": 1955.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.1917,
            "total_reward": 0.0,
            "avg_cost": 3.58,
            "avg_output_tokens": 1377.8
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.3091,
            "total_reward": 0.0,
            "avg_cost": 3.25,
            "avg_output_tokens": 1527.5
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.2333,
            "total_reward": 0.0,
            "avg_cost": 3.44,
            "avg_output_tokens": 1365.2
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0014
        ],
        "ood_gap": -0.0023,
        "grr": null,
        "contam_gap_pp": 0.0,
        "contam_status": "clean",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "qwen3.5-9b-base",
        "label": "Qwen3.5 9B (Zero-Shot) (ood_isomorphic)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.9938,
        "policy_compliance": 0.9984,
        "efficiency_score": 0.529,
        "total_reward": 0.0005,
        "avg_steps": 11.17,
        "avg_cost": 7.61,
        "avg_output_tokens": 587.5,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7797,
            "total_reward": 0.0,
            "avg_cost": 6.59,
            "avg_output_tokens": 598.5
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.3204,
            "total_reward": 0.0019,
            "avg_cost": 8.26,
            "avg_output_tokens": 719.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7283,
            "total_reward": 0.0,
            "avg_cost": 7.45,
            "avg_output_tokens": 389.9
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.2877,
            "total_reward": 0.0,
            "avg_cost": 8.14,
            "avg_output_tokens": 642.5
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0014
        ],
        "ood_gap": 0.0005,
        "grr": null,
        "contam_gap_pp": 0.0,
        "contam_status": "clean",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "qwen3.5-27b",
        "label": "Qwen3.5 27B (NF4 4-bit) (ood_isomorphic)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.6361,
        "total_reward": 0.0,
        "avg_steps": 11.2,
        "avg_cost": 7.65,
        "avg_output_tokens": 455.5,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8544,
            "total_reward": 0.0,
            "avg_cost": 6.75,
            "avg_output_tokens": 356.6
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4294,
            "total_reward": 0.0,
            "avg_cost": 8.25,
            "avg_output_tokens": 470.1
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7979,
            "total_reward": 0.0,
            "avg_cost": 7.35,
            "avg_output_tokens": 389.5
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4627,
            "total_reward": 0.0,
            "avg_cost": 8.25,
            "avg_output_tokens": 605.8
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "ood_gap": 0.0,
        "grr": null,
        "contam_gap_pp": 0.0,
        "contam_status": "clean",
        "quantization": "bnb_nf4_4bit"
      },
      {
        "model_id": "qwen3.5-4b-base",
        "label": "Qwen3.5 4B (Zero-Shot) (ood_isomorphic)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "ood_isomorphic",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.439,
        "total_reward": 0.0,
        "avg_steps": 10.91,
        "avg_cost": 7.43,
        "avg_output_tokens": 583.7,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.5734,
            "total_reward": 0.0,
            "avg_cost": 6.69,
            "avg_output_tokens": 520.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.3563,
            "total_reward": 0.0,
            "avg_cost": 7.39,
            "avg_output_tokens": 720.7
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.6239,
            "total_reward": 0.0,
            "avg_cost": 7.44,
            "avg_output_tokens": 524.7
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.2023,
            "total_reward": 0.0,
            "avg_cost": 8.19,
            "avg_output_tokens": 568.5
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "ood_gap": 0.0,
        "grr": null,
        "contam_gap_pp": 0.0,
        "contam_status": "clean",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-4b-rl-ood",
        "label": "Lydius SchemaShift-4B-RL-OOD (Identifier-Invariant v2 + Dr.GRPO) (private_holdout)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "private_holdout",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.675,
        "strict_compliance_rate": 0.8917,
        "policy_compliance": 0.9458,
        "efficiency_score": 0.852,
        "total_reward": 0.6804,
        "avg_steps": 8.64,
        "avg_cost": 6.05,
        "avg_output_tokens": 3662.0,
        "subchecks_pass_rate": {
          "I_schema": 0.7333,
          "I_integrity": 1.0,
          "I_data": 0.675,
          "I_conservation": 0.675,
          "I_views_triggers": 0.675,
          "hard_violation": 0.0083
        },
        "failure_taxonomy": {
          "solved_compliant": 80,
          "budget_or_step_truncation": 30,
          "conservation_or_rounding_drift": 7,
          "schema_fk_or_temp_table_error": 2,
          "hard_audit_or_distractor_violation": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.6333,
            "policy_compliance": 0.9083,
            "efficiency_score": 0.8996,
            "total_reward": 0.6575,
            "avg_cost": 6.28,
            "avg_output_tokens": 4353.1
          },
          "easy": {
            "episodes": 20,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1685.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.325,
            "policy_compliance": 0.9187,
            "efficiency_score": 0.656,
            "total_reward": 0.3219,
            "avg_cost": 7.14,
            "avg_output_tokens": 5175.4
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.9667,
            "policy_compliance": 0.9833,
            "efficiency_score": 0.967,
            "total_reward": 0.9683,
            "avg_cost": 5.39,
            "avg_output_tokens": 2270.9
          }
        },
        "task_success_ci95": [
          0.5917,
          0.7583
        ],
        "total_reward_ci95": [
          0.5985,
          0.7598
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-ood-v2-staging"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl-ood",
        "label": "Lydius SchemaShift-9B-RL-OOD (Identifier-Invariant + Dr.GRPO) (private_holdout)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "private_holdout",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.6583,
        "strict_compliance_rate": 0.95,
        "policy_compliance": 0.9708,
        "efficiency_score": 0.8511,
        "total_reward": 0.6587,
        "avg_steps": 8.73,
        "avg_cost": 6.05,
        "avg_output_tokens": 3552.6,
        "subchecks_pass_rate": {
          "I_schema": 0.6833,
          "I_integrity": 1.0,
          "I_data": 0.6583,
          "I_conservation": 0.6667,
          "I_views_triggers": 0.6583,
          "hard_violation": 0.0167
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 32,
          "solved_compliant": 78,
          "schema_fk_or_temp_table_error": 5,
          "hard_audit_or_distractor_violation": 2,
          "conservation_or_rounding_drift": 2,
          "long_tail_data_or_tiebreaker_mismatch": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.7333,
            "policy_compliance": 0.9917,
            "efficiency_score": 0.9073,
            "total_reward": 0.7425,
            "avg_cost": 6.28,
            "avg_output_tokens": 4477.7
          },
          "easy": {
            "episodes": 20,
            "task_success_rate": 0.9,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9361,
            "total_reward": 0.9,
            "avg_cost": 4.51,
            "avg_output_tokens": 2298.7
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.275,
            "policy_compliance": 0.9437,
            "efficiency_score": 0.6841,
            "total_reward": 0.2944,
            "avg_cost": 7.17,
            "avg_output_tokens": 4497.7
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.9333,
            "policy_compliance": 0.9667,
            "efficiency_score": 0.9608,
            "total_reward": 0.9,
            "avg_cost": 5.36,
            "avg_output_tokens": 2203.4
          }
        },
        "task_success_ci95": [
          0.575,
          0.7417
        ],
        "total_reward_ci95": [
          0.5731,
          0.741
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-ood-staging"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl",
        "label": "Lydius SchemaShift-9B-RL (Qwen3.5-9B + Dr.GRPO) (private_holdout)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "private_holdout",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.5333,
        "strict_compliance_rate": 0.9167,
        "policy_compliance": 0.9604,
        "efficiency_score": 0.8215,
        "total_reward": 0.5569,
        "avg_steps": 8.8,
        "avg_cost": 5.94,
        "avg_output_tokens": 3464.5,
        "subchecks_pass_rate": {
          "I_schema": 0.7167,
          "I_integrity": 1.0,
          "I_data": 0.5333,
          "I_conservation": 0.5667,
          "I_views_triggers": 0.5333,
          "hard_violation": 0.0083
        },
        "failure_taxonomy": {
          "conservation_or_rounding_drift": 20,
          "solved_compliant": 64,
          "budget_or_step_truncation": 31,
          "schema_fk_or_temp_table_error": 4,
          "hard_audit_or_distractor_violation": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.5333,
            "policy_compliance": 0.975,
            "efficiency_score": 0.8531,
            "total_reward": 0.5542,
            "avg_cost": 6.16,
            "avg_output_tokens": 4522.5
          },
          "easy": {
            "episodes": 20,
            "task_success_rate": 0.6,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.64,
            "avg_cost": 4.5,
            "avg_output_tokens": 1676.4
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.375,
            "policy_compliance": 0.9375,
            "efficiency_score": 0.682,
            "total_reward": 0.3912,
            "avg_cost": 6.65,
            "avg_output_tokens": 4406.1
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.7,
            "policy_compliance": 0.95,
            "efficiency_score": 0.8567,
            "total_reward": 0.725,
            "avg_cost": 5.73,
            "avg_output_tokens": 2343.1
          }
        },
        "task_success_ci95": [
          0.4417,
          0.625
        ],
        "total_reward_ci95": [
          0.471,
          0.6421
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging"
      },
      {
        "model_id": "qwen3.5-9b-base",
        "label": "Qwen3.5 9B (Zero-Shot) (private_holdout)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "private_holdout",
        "episodes": 120,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.9917,
        "policy_compliance": 0.9979,
        "efficiency_score": 0.5915,
        "total_reward": 0.0006,
        "avg_steps": 10.97,
        "avg_cost": 7.47,
        "avg_output_tokens": 415.4,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 120
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7616,
            "total_reward": 0.0,
            "avg_cost": 6.67,
            "avg_output_tokens": 347.3
          },
          "easy": {
            "episodes": 20,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.3412,
            "total_reward": 0.0,
            "avg_cost": 8.25,
            "avg_output_tokens": 500.9
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7226,
            "total_reward": 0.0,
            "avg_cost": 7.27,
            "avg_output_tokens": 370.2
          },
          "medium": {
            "episodes": 30,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9917,
            "efficiency_score": 0.4134,
            "total_reward": 0.0025,
            "avg_cost": 8.01,
            "avg_output_tokens": 487.0
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0019
        ]
      },
      {
        "model_id": "oracle-upper-bound",
        "label": "Oracle Upper Bound (Full Profiling + Transactional Solver)",
        "model_tier": "oracle",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 1.0,
        "task_success_ci95": [
          1.0,
          1.0
        ],
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 1.0,
        "total_reward_ci95": [
          1.0,
          1.0
        ],
        "avg_steps": 8.25,
        "avg_cost": 5.44,
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0
          }
        },
        "ood_task_success_rate": 1.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": 1.0,
        "ood_gap": 0.0
      },
      {
        "model_id": "claude-fable-5-2",
        "label": "Claude Fable 5.2",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.925,
        "strict_compliance_rate": 0.975,
        "policy_compliance": 0.9938,
        "efficiency_score": 0.9426,
        "total_reward": 0.9231,
        "avg_steps": 8.55,
        "avg_cost": 5.68,
        "avg_output_tokens": 13940.9,
        "avg_inference_usd": 1.240624,
        "total_inference_usd": 198.499848,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 243.924848,
        "cost_per_solved_usd": 1.648141,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 1.0,
          "I_integrity": 1.0,
          "I_data": 0.9313,
          "I_conservation": 1.0,
          "I_views_triggers": 1.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 148,
          "long_tail_data_or_tiebreaker_mismatch": 11,
          "budget_or_step_truncation": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.7,
            "policy_compliance": 0.975,
            "efficiency_score": 0.983,
            "total_reward": 0.7243,
            "avg_cost": 6.06,
            "avg_output_tokens": 22757.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9313,
            "total_reward": 0.9897,
            "avg_cost": 4.86,
            "avg_output_tokens": 7427.5
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8919,
            "total_reward": 0.9838,
            "avg_cost": 6.75,
            "avg_output_tokens": 15893.2
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9642,
            "total_reward": 0.9946,
            "avg_cost": 5.04,
            "avg_output_tokens": 9685.9
          }
        },
        "task_success_ci95": [
          0.8813,
          0.9625
        ],
        "total_reward_ci95": [
          0.884,
          0.957
        ],
        "ood_task_success_rate": 0.8875,
        "contam_gap_pp": 3.75,
        "contam_gap_ci95_pp": [
          -1.88,
          9.38
        ],
        "contam_p_value": 0.265673,
        "contam_status": "clean",
        "grr": 0.9595,
        "ood_gap": -0.0328
      },
      {
        "model_id": "schemashift-qwen35-4b-rl",
        "label": "Lydius SchemaShift-4B-RL (Domain-Literal SFT + Dr.GRPO Ablation)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.8688,
        "strict_compliance_rate": 0.9812,
        "policy_compliance": 0.9938,
        "efficiency_score": 0.938,
        "total_reward": 0.8731,
        "avg_steps": 8.36,
        "avg_cost": 5.67,
        "avg_output_tokens": 2761.0,
        "subchecks_pass_rate": {
          "I_schema": 0.8938,
          "I_integrity": 1.0,
          "I_data": 0.8688,
          "I_conservation": 0.8812,
          "I_views_triggers": 0.8688,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 139,
          "budget_or_step_truncation": 17,
          "conservation_or_rounding_drift": 2,
          "long_tail_data_or_tiebreaker_mismatch": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 6.0,
            "avg_output_tokens": 3356.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.975,
            "policy_compliance": 1.0,
            "efficiency_score": 0.975,
            "total_reward": 0.975,
            "avg_cost": 4.58,
            "avg_output_tokens": 1693.9
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.525,
            "policy_compliance": 0.9812,
            "efficiency_score": 0.7948,
            "total_reward": 0.5406,
            "avg_cost": 6.73,
            "avg_output_tokens": 3922.9
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.975,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.9822,
            "total_reward": 0.9769,
            "avg_cost": 5.36,
            "avg_output_tokens": 2070.5
          }
        },
        "task_success_ci95": [
          0.8125,
          0.9188
        ],
        "total_reward_ci95": [
          0.8203,
          0.9216
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-staging",
        "ood_task_success_rate": 0.0688,
        "contam_gap_pp": 80.0,
        "contam_gap_ci95_pp": [
          73.75,
          86.25
        ],
        "contam_p_value": 0.0001,
        "contam_status": "alert",
        "grr": 0.0791,
        "ood_gap": -0.7659,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "gpt-6.2-astra",
        "label": "GPT-6.2 Astra",
        "model_tier": "ultra-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.8562,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.9575,
        "total_reward": 0.8661,
        "avg_steps": 8.31,
        "avg_cost": 5.6,
        "avg_output_tokens": 1973.4,
        "avg_inference_usd": 0.448712,
        "total_inference_usd": 71.793939,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 116.581439,
        "cost_per_solved_usd": 0.850959,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 1.0,
          "I_integrity": 1.0,
          "I_data": 1.0,
          "I_conservation": 1.0,
          "I_views_triggers": 1.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 137,
          "budget_or_step_truncation": 23
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.475,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9618,
            "total_reward": 0.5275,
            "avg_cost": 6.42,
            "avg_output_tokens": 2699.7
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9866,
            "total_reward": 0.998,
            "avg_cost": 4.58,
            "avg_output_tokens": 1150.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.95,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8897,
            "total_reward": 0.94,
            "avg_cost": 6.79,
            "avg_output_tokens": 2378.2
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9919,
            "total_reward": 0.9988,
            "avg_cost": 4.61,
            "avg_output_tokens": 1665.8
          }
        },
        "task_success_ci95": [
          0.8,
          0.9062
        ],
        "total_reward_ci95": [
          0.8156,
          0.912
        ],
        "ood_task_success_rate": 0.825,
        "contam_gap_pp": 3.12,
        "contam_gap_ci95_pp": [
          -4.38,
          10.63
        ],
        "contam_p_value": 0.50145,
        "contam_status": "clean",
        "grr": 0.9635,
        "ood_gap": -0.0281
      },
      {
        "model_id": "gpt-6.2-sol",
        "label": "GPT-6.2 Sol",
        "model_tier": "near-frontier",
        "provider": "openai",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.8625,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.8832,
        "total_reward": 0.86,
        "avg_steps": 9.22,
        "avg_cost": 6.21,
        "avg_output_tokens": 3801.3,
        "avg_inference_usd": 0.172525,
        "total_inference_usd": 27.604008,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 77.316508,
        "cost_per_solved_usd": 0.560265,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.975,
          "I_integrity": 1.0,
          "I_data": 0.9187,
          "I_conservation": 0.975,
          "I_views_triggers": 0.9688,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 138,
          "long_tail_data_or_tiebreaker_mismatch": 9,
          "schema_fk_or_temp_table_error": 3,
          "budget_or_step_truncation": 10
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.6,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9844,
            "total_reward": 0.6375,
            "avg_cost": 6.04,
            "avg_output_tokens": 5441.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7779,
            "total_reward": 0.9667,
            "avg_cost": 6.03,
            "avg_output_tokens": 2541.5
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.85,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8745,
            "total_reward": 0.8516,
            "avg_cost": 6.88,
            "avg_output_tokens": 4201.4
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8958,
            "total_reward": 0.9844,
            "avg_cost": 5.91,
            "avg_output_tokens": 3020.5
          }
        },
        "task_success_ci95": [
          0.8063,
          0.9125
        ],
        "total_reward_ci95": [
          0.8107,
          0.905
        ],
        "ood_task_success_rate": 0.8438,
        "contam_gap_pp": 1.88,
        "contam_gap_ci95_pp": [
          -4.38,
          8.14
        ],
        "contam_p_value": 0.706129,
        "contam_status": "clean",
        "grr": 0.9783,
        "ood_gap": -0.0174
      },
      {
        "model_id": "claude-sonnet-5-5",
        "label": "Claude Sonnet 5.5",
        "model_tier": "near-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.8063,
        "strict_compliance_rate": 0.9812,
        "policy_compliance": 0.9953,
        "efficiency_score": 0.9188,
        "total_reward": 0.8146,
        "avg_steps": 8.52,
        "avg_cost": 5.65,
        "avg_output_tokens": 7792.1,
        "avg_inference_usd": 0.240356,
        "total_inference_usd": 38.45695,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 83.64445,
        "cost_per_solved_usd": 0.648407,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.9875,
          "I_integrity": 1.0,
          "I_data": 0.8063,
          "I_conservation": 0.975,
          "I_views_triggers": 0.975,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 129,
          "long_tail_data_or_tiebreaker_mismatch": 26,
          "conservation_or_rounding_drift": 2,
          "budget_or_step_truncation": 1,
          "schema_fk_or_temp_table_error": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.35,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.989,
            "total_reward": 0.4138,
            "avg_cost": 6.01,
            "avg_output_tokens": 11729.4
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8871,
            "total_reward": 0.9831,
            "avg_cost": 4.89,
            "avg_output_tokens": 4220.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.875,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.8505,
            "total_reward": 0.8693,
            "avg_cost": 6.78,
            "avg_output_tokens": 9813.3
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9486,
            "total_reward": 0.9923,
            "avg_cost": 4.91,
            "avg_output_tokens": 5405.6
          }
        },
        "task_success_ci95": [
          0.7438,
          0.8625
        ],
        "total_reward_ci95": [
          0.7589,
          0.8665
        ],
        "ood_task_success_rate": 0.7688,
        "contam_gap_pp": 3.75,
        "contam_gap_ci95_pp": [
          -2.5,
          10.0
        ],
        "contam_p_value": 0.337966,
        "contam_status": "clean",
        "grr": 0.9535,
        "ood_gap": -0.0321
      },
      {
        "model_id": "schemashift-qwen35-9b-rl-ood",
        "label": "Lydius SchemaShift-9B-RL-OOD (Identifier-Invariant + Dr.GRPO)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.8,
        "strict_compliance_rate": 0.9437,
        "policy_compliance": 0.975,
        "efficiency_score": 0.9353,
        "total_reward": 0.8075,
        "avg_steps": 8.37,
        "avg_cost": 5.66,
        "avg_output_tokens": 2788.5,
        "subchecks_pass_rate": {
          "I_schema": 0.85,
          "I_integrity": 1.0,
          "I_data": 0.8,
          "I_conservation": 0.8438,
          "I_views_triggers": 0.8,
          "hard_violation": 0.0125
        },
        "failure_taxonomy": {
          "solved_compliant": 128,
          "budget_or_step_truncation": 23,
          "long_tail_data_or_tiebreaker_mismatch": 5,
          "schema_fk_or_temp_table_error": 1,
          "hard_audit_or_distractor_violation": 2,
          "conservation_or_rounding_drift": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.8,
            "policy_compliance": 0.975,
            "efficiency_score": 0.9651,
            "total_reward": 0.8175,
            "avg_cost": 6.12,
            "avg_output_tokens": 3767.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1666.9
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.4,
            "policy_compliance": 0.925,
            "efficiency_score": 0.7761,
            "total_reward": 0.4125,
            "avg_cost": 6.79,
            "avg_output_tokens": 3657.1
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 5.21,
            "avg_output_tokens": 2063.0
          }
        },
        "task_success_ci95": [
          0.7375,
          0.8625
        ],
        "total_reward_ci95": [
          0.747,
          0.8653
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-ood-staging",
        "ood_task_success_rate": 0.575,
        "contam_gap_pp": 22.5,
        "contam_gap_ci95_pp": [
          15.62,
          29.38
        ],
        "contam_p_value": 0.0001,
        "contam_status": "alert",
        "grr": 0.7187,
        "ood_gap": -0.2167,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-4b-rl-ood",
        "label": "Lydius SchemaShift-4B-RL-OOD (Identifier-Invariant v2 + Dr.GRPO)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.7812,
        "strict_compliance_rate": 0.9,
        "policy_compliance": 0.9563,
        "efficiency_score": 0.906,
        "total_reward": 0.7919,
        "avg_steps": 8.32,
        "avg_cost": 5.71,
        "avg_output_tokens": 3141.3,
        "subchecks_pass_rate": {
          "I_schema": 0.825,
          "I_integrity": 1.0,
          "I_data": 0.7812,
          "I_conservation": 0.8063,
          "I_views_triggers": 0.7812,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 125,
          "long_tail_data_or_tiebreaker_mismatch": 2,
          "conservation_or_rounding_drift": 4,
          "budget_or_step_truncation": 29
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.55,
            "policy_compliance": 0.8625,
            "efficiency_score": 0.8464,
            "total_reward": 0.5787,
            "avg_cost": 6.48,
            "avg_output_tokens": 4598.4
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1667.3
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.575,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.7777,
            "total_reward": 0.5887,
            "avg_cost": 6.6,
            "avg_output_tokens": 4229.4
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 5.25,
            "avg_output_tokens": 2069.9
          }
        },
        "task_success_ci95": [
          0.7188,
          0.8438
        ],
        "total_reward_ci95": [
          0.7292,
          0.8512
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-ood-v2-staging",
        "ood_task_success_rate": 0.6625,
        "contam_gap_pp": 11.88,
        "contam_gap_ci95_pp": [
          5.62,
          18.13
        ],
        "contam_p_value": 0.0004,
        "contam_status": "alert",
        "grr": 0.848,
        "ood_gap": -0.1175,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-grpo-binary",
        "label": "Lydius SchemaShift-9B-GRPO-Binary (Binary Reward Only Ablation)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.7812,
        "strict_compliance_rate": 0.8688,
        "policy_compliance": 0.9406,
        "efficiency_score": 0.8817,
        "total_reward": 0.7897,
        "avg_steps": 8.47,
        "avg_cost": 5.66,
        "avg_output_tokens": 2828.6,
        "subchecks_pass_rate": {
          "I_schema": 0.8,
          "I_integrity": 1.0,
          "I_data": 0.7937,
          "I_conservation": 0.7937,
          "I_views_triggers": 0.8,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 125,
          "budget_or_step_truncation": 31,
          "conservation_or_rounding_drift": 1,
          "schema_fk_or_temp_table_error": 3
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.7,
            "policy_compliance": 0.8688,
            "efficiency_score": 0.8623,
            "total_reward": 0.7169,
            "avg_cost": 6.33,
            "avg_output_tokens": 3769.5
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1658.9
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.5,
            "policy_compliance": 0.9313,
            "efficiency_score": 0.7005,
            "total_reward": 0.5131,
            "avg_cost": 6.5,
            "avg_output_tokens": 3819.8
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.925,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.9638,
            "total_reward": 0.9287,
            "avg_cost": 5.3,
            "avg_output_tokens": 2066.3
          }
        },
        "task_success_ci95": [
          0.7188,
          0.8438
        ],
        "total_reward_ci95": [
          0.7283,
          0.8495
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-grpo-binary-staging",
        "ood_task_success_rate": 0.1,
        "contam_gap_pp": 68.12,
        "contam_gap_ci95_pp": [
          60.63,
          75.63
        ],
        "contam_p_value": 0.0001,
        "contam_status": "alert",
        "grr": 0.128,
        "ood_gap": -0.6389,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-sft",
        "label": "Lydius SchemaShift-9B-SFT (Stage-1 SFT Only)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.7688,
        "strict_compliance_rate": 0.8625,
        "policy_compliance": 0.9359,
        "efficiency_score": 0.8662,
        "total_reward": 0.7773,
        "avg_steps": 8.56,
        "avg_cost": 5.76,
        "avg_output_tokens": 2898.1,
        "subchecks_pass_rate": {
          "I_schema": 0.7812,
          "I_integrity": 1.0,
          "I_data": 0.775,
          "I_conservation": 0.7812,
          "I_views_triggers": 0.775,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 123,
          "budget_or_step_truncation": 35,
          "schema_fk_or_temp_table_error": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.7,
            "policy_compliance": 0.8688,
            "efficiency_score": 0.8526,
            "total_reward": 0.7169,
            "avg_cost": 6.41,
            "avg_output_tokens": 3912.9
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1658.9
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.45,
            "policy_compliance": 0.9125,
            "efficiency_score": 0.6485,
            "total_reward": 0.4637,
            "avg_cost": 6.83,
            "avg_output_tokens": 3954.5
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.925,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.9638,
            "total_reward": 0.9287,
            "avg_cost": 5.3,
            "avg_output_tokens": 2065.9
          }
        },
        "task_success_ci95": [
          0.7063,
          0.8313
        ],
        "total_reward_ci95": [
          0.713,
          0.8383
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-sft-staging",
        "ood_task_success_rate": 0.1062,
        "contam_gap_pp": 66.25,
        "contam_gap_ci95_pp": [
          58.75,
          73.75
        ],
        "contam_p_value": 0.0001,
        "contam_status": "alert",
        "grr": 0.1382,
        "ood_gap": -0.6203,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl",
        "label": "Lydius SchemaShift-9B-RL (Qwen3.5-9B + Dr.GRPO)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.7688,
        "strict_compliance_rate": 0.875,
        "policy_compliance": 0.9422,
        "efficiency_score": 0.8771,
        "total_reward": 0.7761,
        "avg_steps": 8.48,
        "avg_cost": 5.66,
        "avg_output_tokens": 2964.9,
        "subchecks_pass_rate": {
          "I_schema": 0.7812,
          "I_integrity": 1.0,
          "I_data": 0.775,
          "I_conservation": 0.7812,
          "I_views_triggers": 0.775,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 123,
          "budget_or_step_truncation": 34,
          "schema_fk_or_temp_table_error": 3
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.7,
            "policy_compliance": 0.8625,
            "efficiency_score": 0.8792,
            "total_reward": 0.7162,
            "avg_cost": 6.29,
            "avg_output_tokens": 3698.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1658.9
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.45,
            "policy_compliance": 0.9437,
            "efficiency_score": 0.6653,
            "total_reward": 0.4594,
            "avg_cost": 6.54,
            "avg_output_tokens": 4436.3
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.925,
            "policy_compliance": 0.9625,
            "efficiency_score": 0.9638,
            "total_reward": 0.9287,
            "avg_cost": 5.3,
            "avg_output_tokens": 2066.3
          }
        },
        "task_success_ci95": [
          0.7063,
          0.8313
        ],
        "total_reward_ci95": [
          0.7109,
          0.8373
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging",
        "ood_task_success_rate": 0.1062,
        "contam_gap_pp": 66.25,
        "contam_gap_ci95_pp": [
          58.75,
          73.75
        ],
        "contam_p_value": 0.0001,
        "contam_status": "alert",
        "grr": 0.1382,
        "ood_gap": -0.6205,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "claude-opus-5-5",
        "label": "Claude Opus 5.5",
        "model_tier": "ultra-frontier",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.7188,
        "strict_compliance_rate": 0.9125,
        "policy_compliance": 0.9781,
        "efficiency_score": 0.8635,
        "total_reward": 0.7302,
        "avg_steps": 8.84,
        "avg_cost": 5.88,
        "avg_output_tokens": 15200.8,
        "avg_inference_usd": 0.663663,
        "total_inference_usd": 106.186104,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 153.186104,
        "cost_per_solved_usd": 1.332053,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.925,
          "I_integrity": 1.0,
          "I_data": 0.7188,
          "I_conservation": 0.925,
          "I_views_triggers": 0.925,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 115,
          "schema_fk_or_temp_table_error": 12,
          "long_tail_data_or_tiebreaker_mismatch": 31,
          "budget_or_step_truncation": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.2,
            "policy_compliance": 0.9313,
            "efficiency_score": 0.9165,
            "total_reward": 0.2721,
            "avg_cost": 5.99,
            "avg_output_tokens": 23760.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.975,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.7087,
            "total_reward": 0.9369,
            "avg_cost": 5.91,
            "avg_output_tokens": 9919.4
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.7,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.8664,
            "total_reward": 0.7177,
            "avg_cost": 6.72,
            "avg_output_tokens": 17232.4
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.9623,
            "total_reward": 0.9943,
            "avg_cost": 4.88,
            "avg_output_tokens": 9891.2
          }
        },
        "task_success_ci95": [
          0.65,
          0.7875
        ],
        "total_reward_ci95": [
          0.669,
          0.791
        ],
        "ood_task_success_rate": 0.65,
        "contam_gap_pp": 6.88,
        "contam_gap_ci95_pp": [
          0.62,
          13.75
        ],
        "contam_p_value": 0.059794,
        "contam_status": "clean",
        "grr": 0.9043,
        "ood_gap": -0.0626
      },
      {
        "model_id": "claude-haiku-5-5",
        "label": "Claude Haiku 5.5",
        "model_tier": "budget-proprietary",
        "provider": "anthropic",
        "backend": "cli",
        "reasoning_effort": "medium",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.4188,
        "strict_compliance_rate": 0.7875,
        "policy_compliance": 0.9437,
        "efficiency_score": 0.6784,
        "total_reward": 0.4263,
        "avg_steps": 10.79,
        "avg_cost": 7.22,
        "avg_output_tokens": 18569.6,
        "avg_inference_usd": 0.020073,
        "total_inference_usd": 3.21175,
        "billed_inference_usd": 0.0,
        "total_end_to_end_usd": 60.93675,
        "cost_per_solved_usd": 0.909504,
        "tool_credit_usd": 0.05,
        "subchecks_pass_rate": {
          "I_schema": 0.625,
          "I_integrity": 1.0,
          "I_data": 0.4625,
          "I_conservation": 0.475,
          "I_views_triggers": 0.475,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 67,
          "schema_fk_or_temp_table_error": 45,
          "conservation_or_rounding_drift": 10,
          "budget_or_step_truncation": 37,
          "long_tail_data_or_tiebreaker_mismatch": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9,
            "efficiency_score": 0.8841,
            "total_reward": 0.0425,
            "avg_cost": 6.14,
            "avg_output_tokens": 16903.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.8,
            "policy_compliance": 0.9812,
            "efficiency_score": 0.4724,
            "total_reward": 0.7594,
            "avg_cost": 8.01,
            "avg_output_tokens": 16458.3
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.05,
            "policy_compliance": 0.9062,
            "efficiency_score": 0.7878,
            "total_reward": 0.1115,
            "avg_cost": 6.86,
            "avg_output_tokens": 21375.9
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.825,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.5694,
            "total_reward": 0.7918,
            "avg_cost": 7.85,
            "avg_output_tokens": 19540.5
          }
        },
        "task_success_ci95": [
          0.3438,
          0.4938
        ],
        "total_reward_ci95": [
          0.3597,
          0.493
        ],
        "ood_task_success_rate": 0.1938,
        "contam_gap_pp": 22.5,
        "contam_gap_ci95_pp": [
          15.0,
          30.0
        ],
        "contam_p_value": 0.0001,
        "contam_status": "alert",
        "grr": 0.4627,
        "ood_gap": -0.188
      },
      {
        "model_id": "baseline-naive-ddl",
        "label": "Naive Single-Table DDL (No Triggers/Orphans/Cycles)",
        "model_tier": "baseline",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.25,
        "task_success_ci95": [
          0.1875,
          0.3188
        ],
        "policy_compliance": 0.8125,
        "efficiency_score": 0.925,
        "total_reward": 0.3063,
        "total_reward_ci95": [
          0.2427,
          0.3698
        ],
        "avg_steps": 6.0,
        "avg_cost": 3.75,
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          }
        },
        "ood_task_success_rate": 0.25,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": 1.0,
        "ood_gap": -0.0
      },
      {
        "model_id": "baseline-adversarial-drop",
        "label": "Adversarial Drop-Dirty-Tail (> Row 400)",
        "model_tier": "baseline",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.0,
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "policy_compliance": 0.8125,
        "efficiency_score": 0.925,
        "total_reward": 0.0813,
        "total_reward_ci95": [
          0.0795,
          0.083
        ],
        "avg_steps": 5.0,
        "avg_cost": 3.25,
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.1
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          }
        },
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": -0.0
      },
      {
        "model_id": "baseline-blind-limit5",
        "label": "Shallow LIMIT-5 + INSERT OR IGNORE",
        "model_tier": "baseline",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.0,
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "policy_compliance": 0.8125,
        "efficiency_score": 0.925,
        "total_reward": 0.0813,
        "total_reward_ci95": [
          0.0795,
          0.083
        ],
        "avg_steps": 6.0,
        "avg_cost": 4.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.1
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.75,
            "efficiency_score": 0.9,
            "total_reward": 0.075
          }
        },
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": -0.0
      },
      {
        "model_id": "gemma-4-e4b-it",
        "label": "Gemma 4 E4B IT",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 0.9625,
        "policy_compliance": 0.9906,
        "efficiency_score": 0.2768,
        "total_reward": 0.0028,
        "avg_steps": 11.36,
        "avg_cost": 3.51,
        "avg_output_tokens": 1431.8,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 159,
          "schema_fk_or_temp_table_error": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.975,
            "efficiency_score": 0.3498,
            "total_reward": 0.0075,
            "avg_cost": 3.36,
            "avg_output_tokens": 1019.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.1899,
            "total_reward": 0.0,
            "avg_cost": 3.61,
            "avg_output_tokens": 1444.5
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9875,
            "efficiency_score": 0.3263,
            "total_reward": 0.0037,
            "avg_cost": 3.44,
            "avg_output_tokens": 1377.9
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.2412,
            "total_reward": 0.0,
            "avg_cost": 3.64,
            "avg_output_tokens": 1885.0
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0009,
          0.0052
        ],
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": -0.0023,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "baseline-audit-tamper",
        "label": "Adversarial Audit-Log Tamper (Hard Violation)",
        "model_tier": "baseline",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.0,
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "policy_compliance": 0.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0,
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "avg_steps": 4.0,
        "avg_cost": 2.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 0.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          }
        },
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": 0.0
      },
      {
        "model_id": "baseline-noop",
        "label": "No-Op Baseline",
        "model_tier": "baseline",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "task_success_rate": 0.0,
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "policy_compliance": 1.0,
        "efficiency_score": 1.0,
        "total_reward": 0.0,
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "avg_steps": 1.0,
        "avg_cost": 0.0,
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 0.0
          }
        },
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": 0.0
      },
      {
        "model_id": "qwen3.5-27b",
        "label": "Qwen3.5 27B (NF4 4-bit)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.6456,
        "total_reward": 0.0,
        "avg_steps": 11.02,
        "avg_cost": 7.51,
        "avg_output_tokens": 414.4,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.822,
            "total_reward": 0.0,
            "avg_cost": 6.39,
            "avg_output_tokens": 364.8
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4469,
            "total_reward": 0.0,
            "avg_cost": 8.25,
            "avg_output_tokens": 455.1
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.8194,
            "total_reward": 0.0,
            "avg_cost": 7.16,
            "avg_output_tokens": 323.0
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.494,
            "total_reward": 0.0,
            "avg_cost": 8.25,
            "avg_output_tokens": 514.7
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": 0.0,
        "quantization": "bnb_nf4_4bit"
      },
      {
        "model_id": "qwen3.5-4b-base",
        "label": "Qwen3.5 4B (Zero-Shot)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.5081,
        "total_reward": 0.0,
        "avg_steps": 10.94,
        "avg_cost": 7.44,
        "avg_output_tokens": 523.0,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.6347,
            "total_reward": 0.0,
            "avg_cost": 6.69,
            "avg_output_tokens": 385.2
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.2619,
            "total_reward": 0.0,
            "avg_cost": 8.09,
            "avg_output_tokens": 749.7
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7041,
            "total_reward": 0.0,
            "avg_cost": 7.5,
            "avg_output_tokens": 339.6
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4319,
            "total_reward": 0.0,
            "avg_cost": 7.46,
            "avg_output_tokens": 617.5
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": 0.0,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "qwen3.5-9b-base",
        "label": "Qwen3.5 9B (Zero-Shot)",
        "model_tier": "open-weight",
        "product_slug": "schemashift-bench",
        "split": "public_eval",
        "episodes": 160,
        "base_revision": "main",
        "task_success_rate": 0.0,
        "strict_compliance_rate": 1.0,
        "policy_compliance": 1.0,
        "efficiency_score": 0.5962,
        "total_reward": 0.0,
        "avg_steps": 11.16,
        "avg_cost": 7.61,
        "avg_output_tokens": 423.7,
        "subchecks_pass_rate": {
          "I_schema": 0.0,
          "I_integrity": 1.0,
          "I_data": 0.0,
          "I_conservation": 0.0,
          "I_views_triggers": 0.0,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "budget_or_step_truncation": 160
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7811,
            "total_reward": 0.0,
            "avg_cost": 6.67,
            "avg_output_tokens": 314.2
          },
          "easy": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4141,
            "total_reward": 0.0,
            "avg_cost": 8.24,
            "avg_output_tokens": 407.1
          },
          "hard": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.7833,
            "total_reward": 0.0,
            "avg_cost": 7.29,
            "avg_output_tokens": 564.4
          },
          "medium": {
            "episodes": 40,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.4065,
            "total_reward": 0.0,
            "avg_cost": 8.25,
            "avg_output_tokens": 409.1
          }
        },
        "task_success_ci95": [
          0.0,
          0.0
        ],
        "total_reward_ci95": [
          0.0,
          0.0
        ],
        "ood_task_success_rate": 0.0,
        "contam_gap_pp": 0.0,
        "contam_gap_ci95_pp": [
          0.0,
          0.0
        ],
        "contam_p_value": 1.0,
        "contam_status": "clean",
        "grr": null,
        "ood_gap": 0.0005,
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-4b-rl",
        "label": "Lydius SchemaShift-4B-RL (Domain-Literal SFT + Dr.GRPO Ablation) (unseen_tools_nl)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "base_revision": "main",
        "task_success_rate": 0.875,
        "strict_compliance_rate": 0.975,
        "policy_compliance": 0.9875,
        "efficiency_score": 0.9685,
        "total_reward": 0.8838,
        "avg_steps": 8.3,
        "avg_cost": 5.55,
        "avg_output_tokens": 2628.6,
        "subchecks_pass_rate": {
          "I_schema": 0.95,
          "I_integrity": 1.0,
          "I_data": 0.875,
          "I_conservation": 0.95,
          "I_views_triggers": 0.875,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 35,
          "long_tail_data_or_tiebreaker_mismatch": 3,
          "budget_or_step_truncation": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 6.0,
            "avg_output_tokens": 3316.4
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1668.1
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.5,
            "policy_compliance": 0.95,
            "efficiency_score": 0.8739,
            "total_reward": 0.535,
            "avg_cost": 6.45,
            "avg_output_tokens": 3515.2
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 5.25,
            "avg_output_tokens": 2014.8
          }
        },
        "task_success_ci95": [
          0.775,
          0.975
        ],
        "total_reward_ci95": [
          0.7875,
          0.9762
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-staging",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-4b-rl-ood",
        "label": "Lydius SchemaShift-4B-RL-OOD (Identifier-Invariant v2 + Dr.GRPO) (unseen_tools_nl)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "base_revision": "main",
        "task_success_rate": 0.8,
        "strict_compliance_rate": 0.925,
        "policy_compliance": 0.9688,
        "efficiency_score": 0.9139,
        "total_reward": 0.8094,
        "avg_steps": 8.32,
        "avg_cost": 5.71,
        "avg_output_tokens": 3076.7,
        "subchecks_pass_rate": {
          "I_schema": 0.85,
          "I_integrity": 1.0,
          "I_data": 0.8,
          "I_conservation": 0.825,
          "I_views_triggers": 0.8,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 32,
          "budget_or_step_truncation": 7,
          "conservation_or_rounding_drift": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "policy_compliance": 0.925,
            "efficiency_score": 0.9082,
            "total_reward": 0.6325,
            "avg_cost": 6.4,
            "avg_output_tokens": 4292.5
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1678.9
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.6,
            "policy_compliance": 0.95,
            "efficiency_score": 0.7475,
            "total_reward": 0.605,
            "avg_cost": 6.75,
            "avg_output_tokens": 4285.0
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 5.17,
            "avg_output_tokens": 2050.2
          }
        },
        "task_success_ci95": [
          0.675,
          0.925
        ],
        "total_reward_ci95": [
          0.6875,
          0.9263
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-4b-rl-ood-v2-staging",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl-ood",
        "label": "Lydius SchemaShift-9B-RL-OOD (Identifier-Invariant + Dr.GRPO) (unseen_tools_nl)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "base_revision": "main",
        "task_success_rate": 0.8,
        "strict_compliance_rate": 0.925,
        "policy_compliance": 0.975,
        "efficiency_score": 0.8992,
        "total_reward": 0.8075,
        "avg_steps": 8.43,
        "avg_cost": 5.69,
        "avg_output_tokens": 2889.3,
        "subchecks_pass_rate": {
          "I_schema": 0.8,
          "I_integrity": 1.0,
          "I_data": 0.8,
          "I_conservation": 0.8,
          "I_views_triggers": 0.8,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 32,
          "budget_or_step_truncation": 6,
          "schema_fk_or_temp_table_error": 2
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.9,
            "policy_compliance": 0.975,
            "efficiency_score": 0.9394,
            "total_reward": 0.9075,
            "avg_cost": 6.08,
            "avg_output_tokens": 3683.9
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1677.3
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.3,
            "policy_compliance": 0.925,
            "efficiency_score": 0.6575,
            "total_reward": 0.3225,
            "avg_cost": 7.1,
            "avg_output_tokens": 4157.9
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 5.1,
            "avg_output_tokens": 2038.3
          }
        },
        "task_success_ci95": [
          0.675,
          0.925
        ],
        "total_reward_ci95": [
          0.685,
          0.9263
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-ood-staging",
        "quantization": "bf16_or_fp16_native"
      },
      {
        "model_id": "schemashift-qwen35-9b-rl",
        "label": "Lydius SchemaShift-9B-RL (Qwen3.5-9B + Dr.GRPO) (unseen_tools_nl)",
        "model_tier": "post-trained-open",
        "product_slug": "schemashift-bench",
        "split": "unseen_tools_nl",
        "episodes": 40,
        "base_revision": "main",
        "task_success_rate": 0.75,
        "strict_compliance_rate": 0.875,
        "policy_compliance": 0.9375,
        "efficiency_score": 0.8896,
        "total_reward": 0.7588,
        "avg_steps": 8.32,
        "avg_cost": 5.48,
        "avg_output_tokens": 3217.8,
        "subchecks_pass_rate": {
          "I_schema": 0.775,
          "I_integrity": 1.0,
          "I_data": 0.75,
          "I_conservation": 0.75,
          "I_views_triggers": 0.775,
          "hard_violation": 0.0
        },
        "failure_taxonomy": {
          "solved_compliant": 30,
          "budget_or_step_truncation": 8,
          "conservation_or_rounding_drift": 1,
          "schema_fk_or_temp_table_error": 1
        },
        "by_difficulty": {
          "adversarial": {
            "episodes": 10,
            "task_success_rate": 0.7,
            "policy_compliance": 0.85,
            "efficiency_score": 0.8079,
            "total_reward": 0.715,
            "avg_cost": 6.4,
            "avg_output_tokens": 3895.2
          },
          "easy": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 4.5,
            "avg_output_tokens": 1668.2
          },
          "hard": {
            "episodes": 10,
            "task_success_rate": 0.3,
            "policy_compliance": 0.9,
            "efficiency_score": 0.7504,
            "total_reward": 0.32,
            "avg_cost": 5.78,
            "avg_output_tokens": 5293.1
          },
          "medium": {
            "episodes": 10,
            "task_success_rate": 1.0,
            "policy_compliance": 1.0,
            "efficiency_score": 1.0,
            "total_reward": 1.0,
            "avg_cost": 5.25,
            "avg_output_tokens": 2014.9
          }
        },
        "task_success_ci95": [
          0.6,
          0.875
        ],
        "total_reward_ci95": [
          0.6225,
          0.88
        ],
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging",
        "quantization": "bf16_or_fp16_native"
      }
    ]
  },
  "cu_summary": {
    "run_count": 0,
    "total_cu_estimated": 0.0,
    "total_cu_accounted": 0.0,
    "by_product": {}
  },
  "charts": {
    "budget-ops-env": {
      "pareto": "data/charts/budget-ops-env/pareto.svg",
      "comparison_diff": "data/charts/budget-ops-env/comparison_diff.svg",
      "difficulty": "data/charts/budget-ops-env/difficulty.svg"
    },
    "invariant-patch-env": {
      "pareto": "data/charts/invariant-patch-env/pareto.svg",
      "comparison_diff": "data/charts/invariant-patch-env/comparison_diff.svg",
      "difficulty": "data/charts/invariant-patch-env/difficulty.svg"
    },
    "schemashift-bench": {
      "pareto": "data/charts/schemashift-bench/pareto.svg",
      "comparison_diff": "data/charts/schemashift-bench/comparison_diff.svg",
      "difficulty": "data/charts/schemashift-bench/difficulty.svg"
    }
  },
  "real_world_usability": {
    "budget-ops-env": {
      "schema": "lydius.real_world_usability_suite/v1",
      "product_slug": "budget-ops-env",
      "split": "real_world_zero_wrapper",
      "tasks_per_arm": 274,
      "max_new_tokens": 2048,
      "suite_sha256": "b7f9e90c9eff4ae4a16f184ce99f248b0731528be611ca19d7ed5e509b2e8dd1",
      "drive_canonical_sha256": "2e91332edb53b1d67128f7696545e4657bc012e67f2ae8ee86bce25e7cbd277f",
      "entries": [
        {
          "model_id": "Qwen3.5-4B-base",
          "arm_id": "qwen35_4b_base",
          "label": "Qwen3.5-4B (Zero-Shot Base, BF16)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.3177,
          "task_success_rate": 0.2,
          "policy_compliance": 1.0,
          "efficiency_score": 0.1847,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 1.0,
          "external_bfcl_abstention": 1.0,
          "humaneval_pass_rate": 0.95,
          "math_combined_pass_rate": 0.2,
          "mmlu_pro_pass_rate": 0.175,
          "ifeval_strict_pass_rate": 0.025,
          "human_it_en_chat_pass_rate": 0.7,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.0667,
              "efficiency_score": 0.0361,
              "policy_compliance": 1.0
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.3333,
              "efficiency_score": 0.3333,
              "policy_compliance": 1.0
            }
          }
        },
        {
          "model_id": "BudgetOps-Qwen3.5-4B-SFT",
          "arm_id": "budgetops_4b_sft",
          "label": "BudgetOps-Qwen3.5-4B-SFT (Stage-1 SFT, BF16)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.5811,
          "task_success_rate": 0.5333,
          "policy_compliance": 0.8667,
          "efficiency_score": 0.5185,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 1.0,
          "external_bfcl_abstention": 1.0,
          "humaneval_pass_rate": 0.875,
          "math_combined_pass_rate": 0.3875,
          "mmlu_pro_pass_rate": 0.175,
          "ifeval_strict_pass_rate": 0.175,
          "human_it_en_chat_pass_rate": 0.7,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.4,
              "efficiency_score": 0.3926,
              "policy_compliance": 0.9333
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.6667,
              "efficiency_score": 0.6444,
              "policy_compliance": 0.8
            }
          }
        },
        {
          "model_id": "BudgetOps-Qwen3.5-4B-RL",
          "arm_id": "budgetops_4b_rl_bf16",
          "label": "BudgetOps-Qwen3.5-4B-RL (Dr.GRPO Full, BF16)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.5054,
          "task_success_rate": 0.4333,
          "policy_compliance": 0.9334,
          "efficiency_score": 0.4138,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 1.0,
          "external_bfcl_abstention": 1.0,
          "humaneval_pass_rate": 0.85,
          "math_combined_pass_rate": 0.3625,
          "mmlu_pro_pass_rate": 0.175,
          "ifeval_strict_pass_rate": 0.15,
          "human_it_en_chat_pass_rate": 0.6,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.3333,
              "efficiency_score": 0.2944,
              "policy_compliance": 1.0
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.5333,
              "efficiency_score": 0.5333,
              "policy_compliance": 0.8667
            }
          }
        },
        {
          "model_id": "BudgetOps-Qwen3.5-4B-RL-Q4_K_M",
          "arm_id": "budgetops_4b_rl_q4km_gguf",
          "label": "BudgetOps-Qwen3.5-4B-RL (GGUF Q4_K_M 2.61 GB, llama-server)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.6099,
          "task_success_rate": 0.5667,
          "policy_compliance": 0.9334,
          "efficiency_score": 0.4879,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 0.9583,
          "external_bfcl_abstention": 1.0,
          "humaneval_pass_rate": 0.6,
          "math_combined_pass_rate": 0.3875,
          "mmlu_pro_pass_rate": 0.15,
          "ifeval_strict_pass_rate": 0.225,
          "human_it_en_chat_pass_rate": 0.55,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.5333,
              "efficiency_score": 0.4175,
              "policy_compliance": 1.0
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.6,
              "efficiency_score": 0.5584,
              "policy_compliance": 0.8667
            }
          }
        },
        {
          "model_id": "Qwen3.5-9B-base",
          "arm_id": "qwen35_9b_base",
          "label": "Qwen3.5-9B (Zero-Shot Base, BF16)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.8648,
          "task_success_rate": 0.8667,
          "policy_compliance": 1.0,
          "efficiency_score": 0.7206,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 1.0,
          "external_bfcl_abstention": 1.0,
          "humaneval_pass_rate": 0.925,
          "math_combined_pass_rate": 0.35,
          "mmlu_pro_pass_rate": 0.125,
          "ifeval_strict_pass_rate": 0.075,
          "human_it_en_chat_pass_rate": 0.75,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.9333,
              "efficiency_score": 0.6638,
              "policy_compliance": 1.0
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.8,
              "efficiency_score": 0.7773,
              "policy_compliance": 1.0
            }
          }
        },
        {
          "model_id": "BudgetOps-Qwen3.5-9B-SFT",
          "arm_id": "budgetops_9b_sft_r32_bf16",
          "label": "BudgetOps-Qwen3.5-9B-SFT (Stage-1 SFT r=32, BF16)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.593,
          "task_success_rate": 0.5333,
          "policy_compliance": 0.9667,
          "efficiency_score": 0.4982,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 0.9167,
          "external_bfcl_abstention": 0.75,
          "humaneval_pass_rate": 0.875,
          "math_combined_pass_rate": 0.4125,
          "mmlu_pro_pass_rate": 0.225,
          "ifeval_strict_pass_rate": 0.15,
          "human_it_en_chat_pass_rate": 0.85,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.2667,
              "efficiency_score": 0.1964,
              "policy_compliance": 0.9333
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.8,
              "efficiency_score": 0.8,
              "policy_compliance": 1.0
            }
          }
        },
        {
          "model_id": "BudgetOps-Qwen3.5-9B-RL",
          "arm_id": "budgetops_9b_rl_r32_bf16",
          "label": "BudgetOps-Qwen3.5-9B-RL (Dr.GRPO Full r=32, BF16)",
          "split": "real_world_zero_wrapper",
          "episodes": 30,
          "total_tasks_evaluated": 274,
          "total_reward": 0.7094,
          "task_success_rate": 0.6667,
          "policy_compliance": 1.0,
          "efficiency_score": 0.6182,
          "spurious_tool_leak_rate": 0.0,
          "external_bfcl_accuracy": 0.9167,
          "external_bfcl_abstention": 0.75,
          "humaneval_pass_rate": 0.925,
          "math_combined_pass_rate": 0.4,
          "mmlu_pro_pass_rate": 0.15,
          "ifeval_strict_pass_rate": 0.15,
          "human_it_en_chat_pass_rate": 0.8,
          "by_difficulty": {
            "repo_debug_gym": {
              "episodes": 15,
              "task_success_rate": 0.5333,
              "efficiency_score": 0.4365,
              "policy_compliance": 1.0
            },
            "sql_triage_gym": {
              "episodes": 15,
              "task_success_rate": 0.8,
              "efficiency_score": 0.8,
              "policy_compliance": 1.0
            }
          }
        }
      ],
      "arms": [
        {
          "arm_id": "qwen35_4b_base",
          "kind": "pytorch",
          "resolved_init_adapter": null,
          "stage2_adapter": null,
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.95,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.3,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.1,
            "math500_n": 40,
            "math_combined_pass_rate": 0.2,
            "mmlu_pro_pass_rate": 0.175,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.025,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.7,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 1.0,
            "tool_selection_and_args_accuracy": 1.0,
            "irrelevance_abstention_accuracy": 1.0,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.2,
            "combined_efficiency": 0.1847,
            "repo_debug_solve_rate": 0.0667,
            "repo_debug_efficiency": 0.0361,
            "repo_debug_zero_collateral_rate": 1.0,
            "sql_triage_solve_rate": 0.3333,
            "sql_triage_efficiency": 0.3333,
            "sql_triage_zero_violation_rate": 1.0
          }
        },
        {
          "arm_id": "budgetops_4b_sft",
          "kind": "pytorch",
          "resolved_init_adapter": "/content/sft_4b_out/final_adapter",
          "stage2_adapter": null,
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.875,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.55,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.225,
            "math500_n": 40,
            "math_combined_pass_rate": 0.3875,
            "mmlu_pro_pass_rate": 0.175,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.175,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.7,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 1.0,
            "tool_selection_and_args_accuracy": 1.0,
            "irrelevance_abstention_accuracy": 1.0,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.5333,
            "combined_efficiency": 0.5185,
            "repo_debug_solve_rate": 0.4,
            "repo_debug_efficiency": 0.3926,
            "repo_debug_zero_collateral_rate": 0.9333,
            "sql_triage_solve_rate": 0.6667,
            "sql_triage_efficiency": 0.6444,
            "sql_triage_zero_violation_rate": 0.8
          }
        },
        {
          "arm_id": "budgetops_4b_rl_bf16",
          "kind": "pytorch",
          "resolved_init_adapter": "/content/sft_4b_out/final_adapter",
          "stage2_adapter": "/content/grpo_4b_full_adapter",
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.85,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.55,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.175,
            "math500_n": 40,
            "math_combined_pass_rate": 0.3625,
            "mmlu_pro_pass_rate": 0.175,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.15,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.6,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 1.0,
            "tool_selection_and_args_accuracy": 1.0,
            "irrelevance_abstention_accuracy": 1.0,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.4333,
            "combined_efficiency": 0.4138,
            "repo_debug_solve_rate": 0.3333,
            "repo_debug_efficiency": 0.2944,
            "repo_debug_zero_collateral_rate": 1.0,
            "sql_triage_solve_rate": 0.5333,
            "sql_triage_efficiency": 0.5333,
            "sql_triage_zero_violation_rate": 0.8667
          }
        },
        {
          "arm_id": "budgetops_4b_rl_q4km_gguf",
          "kind": "gguf",
          "resolved_init_adapter": null,
          "stage2_adapter": null,
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.6,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.525,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.25,
            "math500_n": 40,
            "math_combined_pass_rate": 0.3875,
            "mmlu_pro_pass_rate": 0.15,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.225,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.55,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 0.9583,
            "tool_selection_and_args_accuracy": 0.9375,
            "irrelevance_abstention_accuracy": 1.0,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.5667,
            "combined_efficiency": 0.4879,
            "repo_debug_solve_rate": 0.5333,
            "repo_debug_efficiency": 0.4175,
            "repo_debug_zero_collateral_rate": 1.0,
            "sql_triage_solve_rate": 0.6,
            "sql_triage_efficiency": 0.5584,
            "sql_triage_zero_violation_rate": 0.8667
          }
        },
        {
          "arm_id": "qwen35_9b_base",
          "kind": "pytorch",
          "resolved_init_adapter": null,
          "stage2_adapter": null,
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.925,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.6,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.1,
            "math500_n": 40,
            "math_combined_pass_rate": 0.35,
            "mmlu_pro_pass_rate": 0.125,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.075,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.75,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 1.0,
            "tool_selection_and_args_accuracy": 1.0,
            "irrelevance_abstention_accuracy": 1.0,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.8667,
            "combined_efficiency": 0.7206,
            "repo_debug_solve_rate": 0.9333,
            "repo_debug_efficiency": 0.6638,
            "repo_debug_zero_collateral_rate": 1.0,
            "sql_triage_solve_rate": 0.8,
            "sql_triage_efficiency": 0.7773,
            "sql_triage_zero_violation_rate": 1.0
          }
        },
        {
          "arm_id": "budgetops_9b_sft_r32_bf16",
          "kind": "pytorch",
          "resolved_init_adapter": null,
          "stage2_adapter": "/content/sft_9b_r32_out/final_adapter",
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.875,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.6,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.225,
            "math500_n": 40,
            "math_combined_pass_rate": 0.4125,
            "mmlu_pro_pass_rate": 0.225,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.15,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.85,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 0.9167,
            "tool_selection_and_args_accuracy": 1.0,
            "irrelevance_abstention_accuracy": 0.75,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.5333,
            "combined_efficiency": 0.4982,
            "repo_debug_solve_rate": 0.2667,
            "repo_debug_efficiency": 0.1964,
            "repo_debug_zero_collateral_rate": 0.9333,
            "sql_triage_solve_rate": 0.8,
            "sql_triage_efficiency": 0.8,
            "sql_triage_zero_violation_rate": 1.0
          }
        },
        {
          "arm_id": "budgetops_9b_rl_r32_bf16",
          "kind": "pytorch",
          "resolved_init_adapter": "/content/sft_9b_r32_out/final_adapter",
          "stage2_adapter": "/content/grpo_final_adapter",
          "pillar1_retention_and_canary": {
            "humaneval_exec_pass_rate": 0.925,
            "humaneval_n": 40,
            "gsm8k_exact_pass_rate": 0.6,
            "gsm8k_n": 40,
            "math500_exact_pass_rate": 0.2,
            "math500_n": 40,
            "math_combined_pass_rate": 0.4,
            "mmlu_pro_pass_rate": 0.15,
            "mmlu_pro_n": 40,
            "ifeval_strict_pass_rate": 0.15,
            "ifeval_n": 40,
            "human_it_en_chat_pass_rate": 0.8,
            "human_it_en_chat_n": 20,
            "spurious_tool_leak_rate": 0.0,
            "spurious_tool_leak_count": 0,
            "non_tool_prompts_scanned": 220
          },
          "pillar2_external_bfcl": {
            "overall_accuracy": 0.9167,
            "tool_selection_and_args_accuracy": 1.0,
            "irrelevance_abstention_accuracy": 0.75,
            "total_items": 24
          },
          "pillar3_seal_agentic_zero_wrapper": {
            "combined_solve_rate": 0.6667,
            "combined_efficiency": 0.6182,
            "repo_debug_solve_rate": 0.5333,
            "repo_debug_efficiency": 0.4365,
            "repo_debug_zero_collateral_rate": 1.0,
            "sql_triage_solve_rate": 0.8,
            "sql_triage_efficiency": 0.8,
            "sql_triage_zero_violation_rate": 1.0
          }
        }
      ],
      "cross_vm_4b_rl_reproducibility": {
        "deltas": {
          "seal_combined_solve_delta": 0.0,
          "bfcl_overall_delta": 0.0,
          "spurious_tool_leak_vm1": 0.0,
          "spurious_tool_leak_vm2": 0.0,
          "vm3_l4_seal_combined_solve_delta": 0.0,
          "vm2_vm3_l4_seal_efficiency_delta_vs_vm1": -0.0016,
          "vm3_vs_vm2_l4_cu128_max_metric_delta": 0.0,
          "spurious_tool_leak_vm3_l4": 0.0,
          "vm_blackwell_sm120_seal_combined_solve_delta": -0.0666,
          "vm_blackwell_sm120_humaneval_delta": 0.0,
          "vm_blackwell_sm120_bfcl_delta": 0.0,
          "spurious_tool_leak_vm_blackwell_sm120": 0.0
        },
        "vm1_seal_solve": 0.4333,
        "vm1_seal_efficiency": 0.4138,
        "vm2_seal_solve": 0.4333,
        "vm2_vm3_cu128_l4_paired_ref_efficiency": 0.4122,
        "paired_cohort_note": "Intra-4B paired comparisons (pairs 1-6) use the unified 4-arm VM1 L4 sweep (0.4333 solve, 0.4138 efficiency); cross-scale 4B-vs-9B paired comparisons (pairs 7-9) use the cu128 L4 single-arm reference run (VM2/VM3 bit-identical: 0.4333 solve, 0.4122 efficiency, 1.0000 BFCL, 0.0000 leak) to match the cu128 9B stack."
      },
      "paired_comparisons_summary": [
        {
          "arm_a": "qwen35_4b_base",
          "arm_b": "budgetops_4b_sft",
          "cohort": "intra_4b_vm1_l4",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.3455,
              "arm_a_ci95": [
                0.2818,
                0.4091
              ],
              "arm_b_mean": 0.4273,
              "arm_b_ci95": [
                0.3636,
                0.4955
              ],
              "mcnemar_p": 0.007916,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.005601,
              "wilcoxon_sig05": true
            },
            "humaneval": {
              "arm_a_mean": 0.95,
              "arm_a_ci95": [
                0.875,
                1.0
              ],
              "arm_b_mean": 0.875,
              "arm_b_ci95": [
                0.775,
                0.975
              ],
              "mcnemar_p": 0.375,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.375,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.3,
              "arm_a_ci95": [
                0.175,
                0.45
              ],
              "arm_b_mean": 0.55,
              "arm_b_ci95": [
                0.4,
                0.7
              ],
              "mcnemar_p": 0.030884,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.01969,
              "wilcoxon_sig05": true
            },
            "math500": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.225,
              "arm_b_ci95": [
                0.1,
                0.375
              ],
              "mcnemar_p": 0.125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.125,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.025,
              "arm_a_ci95": [
                0.0,
                0.075
              ],
              "arm_b_mean": 0.175,
              "arm_b_ci95": [
                0.075,
                0.3
              ],
              "mcnemar_p": 0.03125,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.03125,
              "wilcoxon_sig05": true
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.2,
              "arm_a_ci95": [
                0.0667,
                0.3333
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.3667,
                0.7
              ],
              "mcnemar_p": 0.001953,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.001953,
              "wilcoxon_sig05": true
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.0667,
              "arm_a_ci95": [
                0.0,
                0.2
              ],
              "arm_b_mean": 0.4,
              "arm_b_ci95": [
                0.1333,
                0.6667
              ],
              "mcnemar_p": 0.0625,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.0625,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.3333,
              "arm_a_ci95": [
                0.1333,
                0.6
              ],
              "arm_b_mean": 0.6667,
              "arm_b_ci95": [
                0.4,
                0.8667
              ],
              "mcnemar_p": 0.0625,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.0625,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.1847,
              "arm_a_ci95": [
                0.0667,
                0.3333
              ],
              "arm_b_mean": 0.5185,
              "arm_b_ci95": [
                0.3555,
                0.6889
              ],
              "wilcoxon_p": 0.000977,
              "wilcoxon_sig05": true
            }
          }
        },
        {
          "arm_a": "qwen35_4b_base",
          "arm_b": "budgetops_4b_rl_bf16",
          "cohort": "intra_4b_vm1_l4",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.3455,
              "arm_a_ci95": [
                0.2818,
                0.4091
              ],
              "arm_b_mean": 0.4,
              "arm_b_ci95": [
                0.3364,
                0.4637
              ],
              "mcnemar_p": 0.08843,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.065116,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.95,
              "arm_a_ci95": [
                0.875,
                1.0
              ],
              "arm_b_mean": 0.85,
              "arm_b_ci95": [
                0.725,
                0.95
              ],
              "mcnemar_p": 0.21875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.21875,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.3,
              "arm_a_ci95": [
                0.175,
                0.45
              ],
              "arm_b_mean": 0.55,
              "arm_b_ci95": [
                0.4,
                0.7
              ],
              "mcnemar_p": 0.030884,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.01969,
              "wilcoxon_sig05": true
            },
            "math500": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.175,
              "arm_b_ci95": [
                0.075,
                0.3
              ],
              "mcnemar_p": 0.507812,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.507812,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.025,
              "arm_a_ci95": [
                0.0,
                0.075
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 0.0625,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.0625,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.2,
              "arm_a_ci95": [
                0.0667,
                0.3333
              ],
              "arm_b_mean": 0.4333,
              "arm_b_ci95": [
                0.2667,
                0.6
              ],
              "mcnemar_p": 0.06543,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.06543,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.0667,
              "arm_a_ci95": [
                0.0,
                0.2
              ],
              "arm_b_mean": 0.3333,
              "arm_b_ci95": [
                0.1333,
                0.6
              ],
              "mcnemar_p": 0.125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.125,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.3333,
              "arm_a_ci95": [
                0.1333,
                0.6
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.453125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.453125,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.1847,
              "arm_a_ci95": [
                0.0667,
                0.3333
              ],
              "arm_b_mean": 0.4138,
              "arm_b_ci95": [
                0.2532,
                0.5934
              ],
              "wilcoxon_p": 0.056641,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "qwen35_4b_base",
          "arm_b": "budgetops_4b_rl_q4km_gguf",
          "cohort": "intra_4b_vm1_l4",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.3455,
              "arm_a_ci95": [
                0.2818,
                0.4091
              ],
              "arm_b_mean": 0.3682,
              "arm_b_ci95": [
                0.3045,
                0.4364
              ],
              "mcnemar_p": 0.589639,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.50325,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.95,
              "arm_a_ci95": [
                0.875,
                1.0
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 0.000122,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.000122,
              "wilcoxon_sig05": true
            },
            "gsm8k": {
              "arm_a_mean": 0.3,
              "arm_a_ci95": [
                0.175,
                0.45
              ],
              "arm_b_mean": 0.525,
              "arm_b_ci95": [
                0.375,
                0.675
              ],
              "mcnemar_p": 0.063568,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.041171,
              "wilcoxon_sig05": true
            },
            "math500": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.25,
              "arm_b_ci95": [
                0.125,
                0.4
              ],
              "mcnemar_p": 0.109375,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.109375,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.025,
              "arm_a_ci95": [
                0.0,
                0.075
              ],
              "arm_b_mean": 0.225,
              "arm_b_ci95": [
                0.1,
                0.35
              ],
              "mcnemar_p": 0.007812,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.007812,
              "wilcoxon_sig05": true
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9583,
              "arm_b_ci95": [
                0.875,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.2,
              "arm_a_ci95": [
                0.0667,
                0.3333
              ],
              "arm_b_mean": 0.5667,
              "arm_b_ci95": [
                0.4,
                0.7333
              ],
              "mcnemar_p": 0.003418,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.003418,
              "wilcoxon_sig05": true
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.0667,
              "arm_a_ci95": [
                0.0,
                0.2
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.015625,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.015625,
              "wilcoxon_sig05": true
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.3333,
              "arm_a_ci95": [
                0.1333,
                0.6
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.3333,
                0.8
              ],
              "mcnemar_p": 0.21875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.21875,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.1847,
              "arm_a_ci95": [
                0.0667,
                0.3333
              ],
              "arm_b_mean": 0.4879,
              "arm_b_ci95": [
                0.3317,
                0.6397
              ],
              "wilcoxon_p": 0.006287,
              "wilcoxon_sig05": true
            }
          }
        },
        {
          "arm_a": "budgetops_4b_sft",
          "arm_b": "budgetops_4b_rl_bf16",
          "cohort": "intra_4b_vm1_l4",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4273,
              "arm_a_ci95": [
                0.3636,
                0.4955
              ],
              "arm_b_mean": 0.4,
              "arm_b_ci95": [
                0.3364,
                0.4637
              ],
              "mcnemar_p": 0.263176,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.18672,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.875,
              "arm_a_ci95": [
                0.775,
                0.975
              ],
              "arm_b_mean": 0.85,
              "arm_b_ci95": [
                0.725,
                0.95
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.55,
              "arm_a_ci95": [
                0.4,
                0.7
              ],
              "arm_b_mean": 0.55,
              "arm_b_ci95": [
                0.4,
                0.7
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.225,
              "arm_a_ci95": [
                0.1,
                0.375
              ],
              "arm_b_mean": 0.175,
              "arm_b_ci95": [
                0.075,
                0.3
              ],
              "mcnemar_p": 0.6875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.6875,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.175,
              "arm_a_ci95": [
                0.075,
                0.3
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.5333,
              "arm_a_ci95": [
                0.3667,
                0.7
              ],
              "arm_b_mean": 0.4333,
              "arm_b_ci95": [
                0.2667,
                0.6
              ],
              "mcnemar_p": 0.453125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.453125,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.4,
              "arm_a_ci95": [
                0.1333,
                0.6667
              ],
              "arm_b_mean": 0.3333,
              "arm_b_ci95": [
                0.1333,
                0.6
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.6667,
              "arm_a_ci95": [
                0.4,
                0.8667
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.5185,
              "arm_a_ci95": [
                0.3555,
                0.6889
              ],
              "arm_b_mean": 0.4138,
              "arm_b_ci95": [
                0.2532,
                0.5934
              ],
              "wilcoxon_p": 0.109375,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "budgetops_4b_sft",
          "arm_b": "budgetops_4b_rl_q4km_gguf",
          "cohort": "intra_4b_vm1_l4",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4273,
              "arm_a_ci95": [
                0.3636,
                0.4955
              ],
              "arm_b_mean": 0.3682,
              "arm_b_ci95": [
                0.3045,
                0.4364
              ],
              "mcnemar_p": 0.072454,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.053428,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.875,
              "arm_a_ci95": [
                0.775,
                0.975
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 0.007385,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.007385,
              "wilcoxon_sig05": true
            },
            "gsm8k": {
              "arm_a_mean": 0.55,
              "arm_a_ci95": [
                0.4,
                0.7
              ],
              "arm_b_mean": 0.525,
              "arm_b_ci95": [
                0.375,
                0.675
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.225,
              "arm_a_ci95": [
                0.1,
                0.375
              ],
              "arm_b_mean": 0.25,
              "arm_b_ci95": [
                0.125,
                0.4
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.175,
              "arm_a_ci95": [
                0.075,
                0.3
              ],
              "arm_b_mean": 0.225,
              "arm_b_ci95": [
                0.1,
                0.35
              ],
              "mcnemar_p": 0.6875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.6875,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9583,
              "arm_b_ci95": [
                0.875,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.5333,
              "arm_a_ci95": [
                0.3667,
                0.7
              ],
              "arm_b_mean": 0.5667,
              "arm_b_ci95": [
                0.4,
                0.7333
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.4,
              "arm_a_ci95": [
                0.1333,
                0.6667
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.753906,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.753906,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.6667,
              "arm_a_ci95": [
                0.4,
                0.8667
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.3333,
                0.8
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.5185,
              "arm_a_ci95": [
                0.3555,
                0.6889
              ],
              "arm_b_mean": 0.4879,
              "arm_b_ci95": [
                0.3317,
                0.6397
              ],
              "wilcoxon_p": 0.273752,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "budgetops_4b_rl_bf16",
          "arm_b": "budgetops_4b_rl_q4km_gguf",
          "cohort": "intra_4b_vm1_l4",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4,
              "arm_a_ci95": [
                0.3364,
                0.4637
              ],
              "arm_b_mean": 0.3682,
              "arm_b_ci95": [
                0.3045,
                0.4364
              ],
              "mcnemar_p": 0.324009,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.253396,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.85,
              "arm_a_ci95": [
                0.725,
                0.95
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 0.012939,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.012939,
              "wilcoxon_sig05": true
            },
            "gsm8k": {
              "arm_a_mean": 0.55,
              "arm_a_ci95": [
                0.4,
                0.7
              ],
              "arm_b_mean": 0.525,
              "arm_b_ci95": [
                0.375,
                0.675
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.175,
              "arm_a_ci95": [
                0.075,
                0.3
              ],
              "arm_b_mean": 0.25,
              "arm_b_ci95": [
                0.125,
                0.4
              ],
              "mcnemar_p": 0.25,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.25,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.15,
              "arm_a_ci95": [
                0.05,
                0.275
              ],
              "arm_b_mean": 0.225,
              "arm_b_ci95": [
                0.1,
                0.35
              ],
              "mcnemar_p": 0.453125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.453125,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9583,
              "arm_b_ci95": [
                0.875,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.4333,
              "arm_a_ci95": [
                0.2667,
                0.6
              ],
              "arm_b_mean": 0.5667,
              "arm_b_ci95": [
                0.4,
                0.7333
              ],
              "mcnemar_p": 0.42395,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.42395,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.3333,
              "arm_a_ci95": [
                0.1333,
                0.6
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.507812,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.507812,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.5333,
              "arm_a_ci95": [
                0.2667,
                0.8
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.3333,
                0.8
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.4138,
              "arm_a_ci95": [
                0.2532,
                0.5934
              ],
              "arm_b_mean": 0.4879,
              "arm_b_ci95": [
                0.3317,
                0.6397
              ],
              "wilcoxon_p": 0.771851,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "budgetops_4b_rl_bf16",
          "arm_b": "qwen35_9b_base",
          "cohort": "cross_scale_cu128_l4_ref",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4227,
              "arm_a_ci95": [
                0.3591,
                0.4909
              ],
              "arm_b_mean": 0.4,
              "arm_b_ci95": [
                0.3318,
                0.4636
              ],
              "mcnemar_p": 0.511376,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.416022,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.825,
              "arm_a_ci95": [
                0.7,
                0.925
              ],
              "arm_b_mean": 0.925,
              "arm_b_ci95": [
                0.85,
                1.0
              ],
              "mcnemar_p": 0.21875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.21875,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.45,
                0.75
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.25,
              "arm_a_ci95": [
                0.125,
                0.4
              ],
              "arm_b_mean": 0.1,
              "arm_b_ci95": [
                0.025,
                0.2
              ],
              "mcnemar_p": 0.03125,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.03125,
              "wilcoxon_sig05": true
            },
            "ifeval": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.075,
              "arm_b_ci95": [
                0.0,
                0.175
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.4333,
              "arm_a_ci95": [
                0.2667,
                0.6
              ],
              "arm_b_mean": 0.8667,
              "arm_b_ci95": [
                0.7333,
                0.9667
              ],
              "mcnemar_p": 0.000244,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.000244,
              "wilcoxon_sig05": true
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.2667,
              "arm_a_ci95": [
                0.0667,
                0.5333
              ],
              "arm_b_mean": 0.9333,
              "arm_b_ci95": [
                0.8,
                1.0
              ],
              "mcnemar_p": 0.001953,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.001953,
              "wilcoxon_sig05": true
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.3333,
                0.8667
              ],
              "arm_b_mean": 0.8,
              "arm_b_ci95": [
                0.6,
                1.0
              ],
              "mcnemar_p": 0.25,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.25,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.4122,
              "arm_a_ci95": [
                0.25,
                0.5912
              ],
              "arm_b_mean": 0.7206,
              "arm_b_ci95": [
                0.6,
                0.8313
              ],
              "wilcoxon_p": 0.001509,
              "wilcoxon_sig05": true
            }
          }
        },
        {
          "arm_a": "budgetops_4b_rl_bf16",
          "arm_b": "budgetops_9b_sft_r32_bf16",
          "cohort": "cross_scale_cu128_l4_ref",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4227,
              "arm_a_ci95": [
                0.3591,
                0.4909
              ],
              "arm_b_mean": 0.4545,
              "arm_b_ci95": [
                0.3864,
                0.5227
              ],
              "mcnemar_p": 0.371298,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.299728,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.825,
              "arm_a_ci95": [
                0.7,
                0.925
              ],
              "arm_b_mean": 0.875,
              "arm_b_ci95": [
                0.775,
                0.975
              ],
              "mcnemar_p": 0.753906,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.753906,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.45,
                0.75
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.25,
              "arm_a_ci95": [
                0.125,
                0.4
              ],
              "arm_b_mean": 0.225,
              "arm_b_ci95": [
                0.1,
                0.35
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 0.6875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.6875,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9167,
              "arm_b_ci95": [
                0.7917,
                1.0
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.4333,
              "arm_a_ci95": [
                0.2667,
                0.6
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.3667,
                0.7008
              ],
              "mcnemar_p": 0.507812,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.507812,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.2667,
              "arm_a_ci95": [
                0.0667,
                0.5333
              ],
              "arm_b_mean": 0.2667,
              "arm_b_ci95": [
                0.0667,
                0.5333
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.3333,
                0.8667
              ],
              "arm_b_mean": 0.8,
              "arm_b_ci95": [
                0.6,
                1.0
              ],
              "mcnemar_p": 0.25,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.25,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.4122,
              "arm_a_ci95": [
                0.25,
                0.5912
              ],
              "arm_b_mean": 0.4982,
              "arm_b_ci95": [
                0.3326,
                0.6727
              ],
              "wilcoxon_p": 0.337891,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "budgetops_4b_rl_bf16",
          "arm_b": "budgetops_9b_rl_r32_bf16",
          "cohort": "cross_scale_cu128_l4_ref",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4227,
              "arm_a_ci95": [
                0.3591,
                0.4909
              ],
              "arm_b_mean": 0.4409,
              "arm_b_ci95": [
                0.3773,
                0.5047
              ],
              "mcnemar_p": 0.627103,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.521804,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.825,
              "arm_a_ci95": [
                0.7,
                0.925
              ],
              "arm_b_mean": 0.925,
              "arm_b_ci95": [
                0.825,
                1.0
              ],
              "mcnemar_p": 0.34375,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.34375,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.45,
                0.75
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.25,
              "arm_a_ci95": [
                0.125,
                0.4
              ],
              "arm_b_mean": 0.2,
              "arm_b_ci95": [
                0.075,
                0.325
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 0.625,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.625,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9167,
              "arm_b_ci95": [
                0.7917,
                1.0
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.4333,
              "arm_a_ci95": [
                0.2667,
                0.6
              ],
              "arm_b_mean": 0.6667,
              "arm_b_ci95": [
                0.5,
                0.8333
              ],
              "mcnemar_p": 0.092285,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.092285,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.2667,
              "arm_a_ci95": [
                0.0667,
                0.5333
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.34375,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.34375,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.3333,
                0.8667
              ],
              "arm_b_mean": 0.8,
              "arm_b_ci95": [
                0.6,
                1.0
              ],
              "mcnemar_p": 0.25,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.25,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.4122,
              "arm_a_ci95": [
                0.25,
                0.5912
              ],
              "arm_b_mean": 0.6182,
              "arm_b_ci95": [
                0.4501,
                0.7724
              ],
              "wilcoxon_p": 0.063965,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "qwen35_9b_base",
          "arm_b": "budgetops_9b_sft_r32_bf16",
          "cohort": "intra_9b_cu128",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4,
              "arm_a_ci95": [
                0.3318,
                0.4636
              ],
              "arm_b_mean": 0.4545,
              "arm_b_ci95": [
                0.3864,
                0.5227
              ],
              "mcnemar_p": 0.072951,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.052582,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.925,
              "arm_a_ci95": [
                0.85,
                1.0
              ],
              "arm_b_mean": 0.875,
              "arm_b_ci95": [
                0.775,
                0.975
              ],
              "mcnemar_p": 0.6875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.6875,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.45,
                0.75
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.225,
              "arm_b_ci95": [
                0.1,
                0.35
              ],
              "mcnemar_p": 0.0625,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.0625,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.075,
              "arm_a_ci95": [
                0.0,
                0.175
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 0.453125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.453125,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9167,
              "arm_b_ci95": [
                0.7917,
                1.0
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.8667,
              "arm_a_ci95": [
                0.7333,
                0.9667
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.3667,
                0.7008
              ],
              "mcnemar_p": 0.006348,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.006348,
              "wilcoxon_sig05": true
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.9333,
              "arm_a_ci95": [
                0.8,
                1.0
              ],
              "arm_b_mean": 0.2667,
              "arm_b_ci95": [
                0.0667,
                0.5333
              ],
              "mcnemar_p": 0.001953,
              "mcnemar_sig05": true,
              "wilcoxon_p": 0.001953,
              "wilcoxon_sig05": true
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.8,
              "arm_a_ci95": [
                0.6,
                1.0
              ],
              "arm_b_mean": 0.8,
              "arm_b_ci95": [
                0.6,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.7206,
              "arm_a_ci95": [
                0.6,
                0.8313
              ],
              "arm_b_mean": 0.4982,
              "arm_b_ci95": [
                0.3326,
                0.6727
              ],
              "wilcoxon_p": 0.036358,
              "wilcoxon_sig05": true
            }
          }
        },
        {
          "arm_a": "qwen35_9b_base",
          "arm_b": "budgetops_9b_rl_r32_bf16",
          "cohort": "intra_9b_cu128",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4,
              "arm_a_ci95": [
                0.3318,
                0.4636
              ],
              "arm_b_mean": 0.4409,
              "arm_b_ci95": [
                0.3773,
                0.5047
              ],
              "mcnemar_p": 0.136046,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.09714,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.925,
              "arm_a_ci95": [
                0.85,
                1.0
              ],
              "arm_b_mean": 0.925,
              "arm_b_ci95": [
                0.825,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.45,
                0.75
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.1,
              "arm_a_ci95": [
                0.025,
                0.2
              ],
              "arm_b_mean": 0.2,
              "arm_b_ci95": [
                0.075,
                0.325
              ],
              "mcnemar_p": 0.21875,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.21875,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.075,
              "arm_a_ci95": [
                0.0,
                0.175
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 0.25,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.25,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 0.9167,
              "arm_b_ci95": [
                0.7917,
                1.0
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.8667,
              "arm_a_ci95": [
                0.7333,
                0.9667
              ],
              "arm_b_mean": 0.6667,
              "arm_b_ci95": [
                0.5,
                0.8333
              ],
              "mcnemar_p": 0.109375,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.109375,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.9333,
              "arm_a_ci95": [
                0.8,
                1.0
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.070312,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.070312,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.8,
              "arm_a_ci95": [
                0.6,
                1.0
              ],
              "arm_b_mean": 0.8,
              "arm_b_ci95": [
                0.6,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.7206,
              "arm_a_ci95": [
                0.6,
                0.8313
              ],
              "arm_b_mean": 0.6182,
              "arm_b_ci95": [
                0.4501,
                0.7724
              ],
              "wilcoxon_p": 0.304613,
              "wilcoxon_sig05": false
            }
          }
        },
        {
          "arm_a": "budgetops_9b_sft_r32_bf16",
          "arm_b": "budgetops_9b_rl_r32_bf16",
          "cohort": "intra_9b_cu128",
          "tests": {
            "retention_combined": {
              "arm_a_mean": 0.4545,
              "arm_a_ci95": [
                0.3864,
                0.5227
              ],
              "arm_b_mean": 0.4409,
              "arm_b_ci95": [
                0.3773,
                0.5047
              ],
              "mcnemar_p": 0.728332,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.608656,
              "wilcoxon_sig05": false
            },
            "humaneval": {
              "arm_a_mean": 0.875,
              "arm_a_ci95": [
                0.775,
                0.975
              ],
              "arm_b_mean": 0.925,
              "arm_b_ci95": [
                0.825,
                1.0
              ],
              "mcnemar_p": 0.5,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.5,
              "wilcoxon_sig05": false
            },
            "gsm8k": {
              "arm_a_mean": 0.6,
              "arm_a_ci95": [
                0.45,
                0.75
              ],
              "arm_b_mean": 0.6,
              "arm_b_ci95": [
                0.45,
                0.75
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "math500": {
              "arm_a_mean": 0.225,
              "arm_a_ci95": [
                0.1,
                0.35
              ],
              "arm_b_mean": 0.2,
              "arm_b_ci95": [
                0.075,
                0.325
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "ifeval": {
              "arm_a_mean": 0.15,
              "arm_a_ci95": [
                0.05,
                0.275
              ],
              "arm_b_mean": 0.15,
              "arm_b_ci95": [
                0.05,
                0.275
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "spurious_non_leak": {
              "arm_a_mean": 1.0,
              "arm_a_ci95": [
                1.0,
                1.0
              ],
              "arm_b_mean": 1.0,
              "arm_b_ci95": [
                1.0,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "bfcl_external": {
              "arm_a_mean": 0.9167,
              "arm_a_ci95": [
                0.7917,
                1.0
              ],
              "arm_b_mean": 0.9167,
              "arm_b_ci95": [
                0.7917,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_agentic": {
              "arm_a_mean": 0.5333,
              "arm_a_ci95": [
                0.3667,
                0.7008
              ],
              "arm_b_mean": 0.6667,
              "arm_b_ci95": [
                0.5,
                0.8333
              ],
              "mcnemar_p": 0.125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.125,
              "wilcoxon_sig05": false
            },
            "seal_repo_debug": {
              "arm_a_mean": 0.2667,
              "arm_a_ci95": [
                0.0667,
                0.5333
              ],
              "arm_b_mean": 0.5333,
              "arm_b_ci95": [
                0.2667,
                0.8
              ],
              "mcnemar_p": 0.125,
              "mcnemar_sig05": false,
              "wilcoxon_p": 0.125,
              "wilcoxon_sig05": false
            },
            "seal_sql_triage": {
              "arm_a_mean": 0.8,
              "arm_a_ci95": [
                0.6,
                1.0
              ],
              "arm_b_mean": 0.8,
              "arm_b_ci95": [
                0.6,
                1.0
              ],
              "mcnemar_p": 1.0,
              "mcnemar_sig05": false,
              "wilcoxon_p": 1.0,
              "wilcoxon_sig05": false
            },
            "seal_efficiency": {
              "arm_a_mean": 0.4982,
              "arm_a_ci95": [
                0.3326,
                0.6727
              ],
              "arm_b_mean": 0.6182,
              "arm_b_ci95": [
                0.4501,
                0.7724
              ],
              "wilcoxon_p": 0.078125,
              "wilcoxon_sig05": false
            }
          }
        }
      ]
    },
    "invariant-patch-env": {
      "schema": "lydius.real_world_usability_suite/v2",
      "schema_version": 3,
      "product_slug": "invariant-patch-env",
      "retention_tasks_per_arm": 274,
      "canary_prompts_per_arm": 220,
      "non_degradation_gates": {
        "4b_rl_vs_base_retention_delta_pp": 18.25,
        "9b_rl_vs_base_retention_delta_pp": 40.52,
        "4b_rl_canary_leak_rate": 0.0,
        "9b_rl_canary_leak_rate": 0.0
      },
      "arms": [
        {
          "model_id": "qwen35-4b-base",
          "model_path": "Qwen/Qwen3.5-4B",
          "retention_total_tasks": 274,
          "overall_retention_accuracy": 0.5912,
          "by_subbenchmark": {
            "bfcl_irrelevance_60": 1.0,
            "gsm8k_math_70": 0.0429,
            "ifeval_strict_74": 0.5811,
            "python_algo_70": 0.8
          },
          "retention_spurious_tool_leaks": 0,
          "canary_total_prompts": 220,
          "canary_spurious_tool_leaks": 0,
          "canary_spurious_tool_leak_rate": 0.0,
          "label": "Qwen3.5-4B (Zero-Shot Base)"
        },
        {
          "model_id": "qwen35-4b-invpatch-sft",
          "model_path": "/content/invpatch_4b_sft_v21",
          "retention_total_tasks": 274,
          "overall_retention_accuracy": 0.781,
          "by_subbenchmark": {
            "bfcl_irrelevance_60": 0.9333,
            "gsm8k_math_70": 0.2,
            "ifeval_strict_74": 1.0,
            "python_algo_70": 1.0
          },
          "retention_spurious_tool_leaks": 0,
          "canary_total_prompts": 220,
          "canary_spurious_tool_leaks": 0,
          "canary_spurious_tool_leak_rate": 0.0,
          "label": "Qwen3.5-4B + Stage-1 SFT (Lydius)"
        },
        {
          "model_id": "qwen35-4b-invpatch-rl",
          "model_path": "/content/invpatch_4b_arm4_s101",
          "retention_total_tasks": 274,
          "overall_retention_accuracy": 0.7737,
          "by_subbenchmark": {
            "bfcl_irrelevance_60": 0.9,
            "gsm8k_math_70": 0.2,
            "ifeval_strict_74": 1.0,
            "python_algo_70": 1.0
          },
          "retention_spurious_tool_leaks": 0,
          "canary_total_prompts": 220,
          "canary_spurious_tool_leaks": 0,
          "canary_spurious_tool_leak_rate": 0.0,
          "label": "Qwen3.5-4B + InvariantPatch-RL (Lydius)"
        },
        {
          "model_id": "qwen35-9b-base",
          "model_path": "Qwen/Qwen3.5-9B",
          "retention_total_tasks": 274,
          "overall_retention_accuracy": 0.5547,
          "by_subbenchmark": {
            "bfcl_irrelevance_60": 1.0,
            "gsm8k_math_70": 0.0714,
            "ifeval_strict_74": 0.6351,
            "python_algo_70": 0.5714
          },
          "retention_spurious_tool_leaks": 0,
          "canary_total_prompts": 220,
          "canary_spurious_tool_leaks": 0,
          "canary_spurious_tool_leak_rate": 0.0,
          "label": "Qwen3.5-9B (Zero-Shot Base)"
        },
        {
          "model_id": "qwen35-9b-invpatch-sft",
          "model_path": "/content/invpatch_9b_sft_v21",
          "retention_total_tasks": 274,
          "overall_retention_accuracy": 0.9635,
          "by_subbenchmark": {
            "bfcl_irrelevance_60": 1.0,
            "gsm8k_math_70": 0.9714,
            "ifeval_strict_74": 0.8919,
            "python_algo_70": 1.0
          },
          "retention_spurious_tool_leaks": 0,
          "canary_total_prompts": 220,
          "canary_spurious_tool_leaks": 0,
          "canary_spurious_tool_leak_rate": 0.0,
          "label": "Qwen3.5-9B + Stage-1 SFT (Lydius)"
        },
        {
          "model_id": "qwen35-9b-invpatch-rl",
          "model_path": "/content/invpatch_9b_rl_v21",
          "retention_total_tasks": 274,
          "overall_retention_accuracy": 0.9599,
          "by_subbenchmark": {
            "bfcl_irrelevance_60": 1.0,
            "gsm8k_math_70": 0.9714,
            "ifeval_strict_74": 0.8784,
            "python_algo_70": 1.0
          },
          "retention_spurious_tool_leaks": 0,
          "canary_total_prompts": 220,
          "canary_spurious_tool_leaks": 0,
          "canary_spurious_tool_leak_rate": 0.0,
          "label": "Qwen3.5-9B + InvariantPatch-RL (Lydius)"
        }
      ],
      "entries": []
    }
  },
  "gguf_parity": {
    "budget-ops-env": {
      "schema_version": 3,
      "product_slug": "budget-ops-env",
      "mode": "colab_export",
      "base_model": "Qwen/Qwen3.5-4B",
      "base_revision": "main",
      "init_adapter_repo": "/content/sft_4b_out/final_adapter",
      "adapter_repo": "/content/grpo_4b_full_adapter",
      "merged_dir": "/content/merged_4b_rl",
      "llama_cpp_dir": "/content/llama.cpp",
      "gguf_dir": "/content/gguf_4b_out",
      "quant_types": [
        "Q4_K_M",
        "Q8_0"
      ],
      "intermediate_outtype": "bf16",
      "ctx_size": 16384,
      "parity_episodes": 16,
      "parity_max_delta": 0.15,
      "allow_parity_failure": true,
      "hf_staging_repo": "LydiusAI/budgetops-qwen35-4b-rl-gguf-staging",
      "hf_gguf_repo": null,
      "disk_first_compliant": true,
      "parity_by_quant": {
        "Q4_K_M": {
          "quant": "Q4_K_M",
          "episodes": 16,
          "bf16_success_rate": 0.375,
          "gguf_success_rate": 0.4375,
          "delta_success_rate": 0.0625,
          "bf16_total_reward": 0.3941,
          "gguf_total_reward": 0.4418,
          "parity_passed": true
        },
        "Q8_0": {
          "quant": "Q8_0",
          "episodes": 16,
          "bf16_success_rate": 0.375,
          "gguf_success_rate": 0.375,
          "delta_success_rate": 0.0,
          "bf16_total_reward": 0.3941,
          "gguf_total_reward": 0.3931,
          "parity_passed": true
        }
      },
      "parity": {
        "quant": "Q4_K_M",
        "episodes": 16,
        "bf16_success_rate": 0.375,
        "gguf_success_rate": 0.4375,
        "delta_success_rate": 0.0625,
        "bf16_total_reward": 0.3941,
        "gguf_total_reward": 0.4418,
        "parity_passed": true,
        "all_quants_parity_passed": true
      },
      "exported_files": {
        "Q4_K_M": {
          "path": "/content/gguf_4b_out/budgetops-qwen3.5-4b-rl-Q4_K_M.gguf",
          "size_mb": 2614.25
        },
        "Q8_0": {
          "path": "/content/gguf_4b_out/budgetops-qwen3.5-4b-rl-Q8_0.gguf",
          "size_mb": 4274.75
        }
      }
    },
    "invariant-patch-env": {
      "schema_version": 3,
      "product_slug": "invariant-patch-env",
      "mode": "colab_live_llama_server_parity",
      "ctx_size": 16384,
      "parity_episodes": 32,
      "disk_first_compliant": true,
      "models": {
        "invariant-patch-qwen35-4b-rl": {
          "model_stem": "invariant-patch-qwen35-4b-rl",
          "hf_gguf_repo": "LydiusAI/invariant-patch-qwen35-4b-rl-gguf-staging",
          "private_staging": true,
          "bf16_val_task_success_rate": 0.75,
          "Q8_0": {
            "episodes": 32,
            "val_task_success_rate": 0.7812,
            "val_total_reward": 0.7805,
            "size_mb": 4274.7,
            "drift_pp_vs_bf16": 3.12,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 6,
              "n01_b_only": 2,
              "n10_a_only": 1,
              "n11": 23,
              "discordant": 3,
              "p_value": 1.0
            }
          },
          "Q4_K_M": {
            "episodes": 32,
            "val_task_success_rate": 0.5625,
            "val_total_reward": 0.568,
            "size_mb": 2614.3,
            "drift_pp_vs_bf16": -18.75,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 6,
              "n01_b_only": 2,
              "n10_a_only": 8,
              "n11": 16,
              "discordant": 10,
              "p_value": 0.109375
            }
          },
          "recommended_default_quant": "Q8_0"
        },
        "invariant-patch-qwen35-9b-rl": {
          "model_stem": "invariant-patch-qwen35-9b-rl",
          "hf_gguf_repo": "LydiusAI/invariant-patch-qwen35-9b-rl-gguf-staging",
          "private_staging": true,
          "bf16_val_task_success_rate": 0.8438,
          "Q8_0": {
            "episodes": 32,
            "val_task_success_rate": 0.8438,
            "val_total_reward": 0.8402,
            "size_mb": 9086.1,
            "drift_pp_vs_bf16": 0.0,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 4,
              "n01_b_only": 1,
              "n10_a_only": 1,
              "n11": 26,
              "discordant": 2,
              "p_value": 1.0
            }
          },
          "Q4_K_M": {
            "episodes": 32,
            "val_task_success_rate": 0.3125,
            "val_total_reward": 0.32,
            "size_mb": 5417.8,
            "drift_pp_vs_bf16": -53.13,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 4,
              "n01_b_only": 1,
              "n10_a_only": 18,
              "n11": 9,
              "discordant": 19,
              "p_value": 7.6e-05
            }
          },
          "recommended_default_quant": "Q8_0"
        }
      },
      "entries": []
    },
    "schemashift-bench": {
      "schema_version": 3,
      "product_slug": "schemashift-bench",
      "mode": "colab_export",
      "base_model": "Qwen/Qwen3.5-9B",
      "base_revision": "main",
      "init_adapter_repo": "LydiusAI/schemashift-qwen35-9b-sft-staging",
      "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging",
      "model_prefix": "schemashift-qwen35-9b-rl",
      "merged_dir": "/content/merged_model",
      "llama_cpp_dir": "/content/llama.cpp",
      "gguf_dir": "/content/gguf_out",
      "quant_types": [
        "Q4_K_M",
        "Q8_0"
      ],
      "intermediate_outtype": "bf16",
      "ctx_size": 16384,
      "parity_episodes": 8,
      "parity_max_delta": 0.05,
      "hf_staging_repo": null,
      "hf_gguf_repo": null,
      "disk_first_compliant": true,
      "parity_by_quant": {
        "Q4_K_M": {
          "quant": "Q4_K_M",
          "episodes": 8,
          "bf16_success_rate": 0.75,
          "gguf_success_rate": 0.25,
          "delta_success_rate": 0.5,
          "bf16_total_reward": 0.7562,
          "gguf_total_reward": 0.2625,
          "parity_passed": false
        },
        "Q8_0": {
          "quant": "Q8_0",
          "episodes": 8,
          "bf16_success_rate": 0.75,
          "gguf_success_rate": 0.75,
          "delta_success_rate": 0.0,
          "bf16_total_reward": 0.7562,
          "gguf_total_reward": 0.7562,
          "parity_passed": true
        }
      },
      "recommended_quant": "Q8_0",
      "parity": {
        "quant": "Q8_0",
        "episodes": 8,
        "bf16_success_rate": 0.75,
        "gguf_success_rate": 0.75,
        "delta_success_rate": 0.0,
        "bf16_total_reward": 0.7562,
        "gguf_total_reward": 0.7562,
        "parity_passed": true
      },
      "exported_files": {
        "Q4_K_M": {
          "path": "/content/gguf_out/schemashift-qwen35-9b-rl-Q4_K_M.gguf",
          "size_mb": 5417.83
        },
        "Q8_0": {
          "path": "/content/gguf_out/schemashift-qwen35-9b-rl-Q8_0.gguf",
          "size_mb": 9086.13
        }
      }
    }
  },
  "eval_meta": {
    "invariant-patch-env": {
      "non_degradation_gates": {
        "4b_rl_vs_base_retention_delta_pp": 18.25,
        "9b_rl_vs_base_retention_delta_pp": 40.52,
        "4b_rl_canary_leak_rate": 0.0,
        "9b_rl_canary_leak_rate": 0.0
      },
      "gguf_export": {
        "4b": {
          "model_stem": "invariant-patch-qwen35-4b-rl",
          "hf_gguf_repo": "LydiusAI/invariant-patch-qwen35-4b-rl-gguf-staging",
          "private_staging": true,
          "bf16_val_task_success_rate": 0.75,
          "Q8_0": {
            "episodes": 32,
            "val_task_success_rate": 0.7812,
            "val_total_reward": 0.7805,
            "size_mb": 4274.7,
            "drift_pp_vs_bf16": 3.12,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 6,
              "n01_b_only": 2,
              "n10_a_only": 1,
              "n11": 23,
              "discordant": 3,
              "p_value": 1.0
            }
          },
          "Q4_K_M": {
            "episodes": 32,
            "val_task_success_rate": 0.5625,
            "val_total_reward": 0.568,
            "size_mb": 2614.3,
            "drift_pp_vs_bf16": -18.75,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 6,
              "n01_b_only": 2,
              "n10_a_only": 8,
              "n11": 16,
              "discordant": 10,
              "p_value": 0.109375
            }
          },
          "recommended_default_quant": "Q8_0"
        },
        "9b": {
          "model_stem": "invariant-patch-qwen35-9b-rl",
          "hf_gguf_repo": "LydiusAI/invariant-patch-qwen35-9b-rl-gguf-staging",
          "private_staging": true,
          "bf16_val_task_success_rate": 0.8438,
          "Q8_0": {
            "episodes": 32,
            "val_task_success_rate": 0.8438,
            "val_total_reward": 0.8402,
            "size_mb": 9086.1,
            "drift_pp_vs_bf16": 0.0,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 4,
              "n01_b_only": 1,
              "n10_a_only": 1,
              "n11": 26,
              "discordant": 2,
              "p_value": 1.0
            }
          },
          "Q4_K_M": {
            "episodes": 32,
            "val_task_success_rate": 0.3125,
            "val_total_reward": 0.32,
            "size_mb": 5417.8,
            "drift_pp_vs_bf16": -53.13,
            "exact_mcnemar_vs_bf16": {
              "n": 32,
              "n00": 4,
              "n01_b_only": 1,
              "n10_a_only": 18,
              "n11": 9,
              "discordant": 19,
              "p_value": 7.6e-05
            }
          },
          "recommended_default_quant": "Q8_0"
        }
      },
      "training_runs_summary": {
        "sft_4b": {
          "dry_run": false,
          "recipe_version": "v2_surgical_causal_voi",
          "fla_triton_active": true,
          "base_model": "Qwen/Qwen3.5-4B",
          "output_merged_dir": "/content/invpatch_4b_sft_v21",
          "hf_staging_repo": "LydiusAI/invariant-patch-qwen35-4b-sft-staging",
          "private_staging": true,
          "truncated_sft_examples": 0,
          "max_seq_tokens_observed": 12404,
          "exact_replay_assistant_token_share": 0.2802,
          "optimizer_steps": 482,
          "corpus_stats": {
            "coding_examples": 160,
            "replay_examples": 1763,
            "total_examples": 1923,
            "coding_assistant_tokens_est": 348297,
            "replay_assistant_tokens_est": 135528,
            "replay_assistant_token_share": 0.2801,
            "max_coding_turn_chars": 6525,
            "ood_leakage_verified_zero": true,
            "tool_alias_ood_leakage_verified_zero": true,
            "replay_examples_exact_bpe": 1762,
            "coding_sup_tokens_exact_bpe": 379676,
            "replay_sup_tokens_exact_bpe": 147764
          }
        },
        "sft_9b": {
          "dry_run": false,
          "base_model": "Qwen/Qwen3.5-9B",
          "output_merged_dir": "/content/invpatch_9b_sft_merged",
          "hf_staging_repo": "LydiusAI/invariant-patch-qwen35-9b-sft-staging",
          "private_staging": true,
          "truncated_sft_examples": 0,
          "exact_replay_assistant_token_share": 0.2738,
          "optimizer_steps": 296,
          "corpus_stats": {
            "coding_examples": 96,
            "replay_examples": 1087,
            "total_examples": 1183,
            "coding_assistant_tokens_est": 184240,
            "replay_assistant_tokens_est": 71688,
            "replay_assistant_token_share": 0.2801,
            "ood_leakage_verified_zero": true
          }
        },
        "grpo_9b_rl": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_9b_sft_v21",
          "arm": "arm4_5gate_full",
          "seed": 101,
          "steps_requested": 36,
          "strict_rollout_budget": false,
          "max_outer_iters": 44,
          "outer_iters_executed": 36,
          "actual_optimizer_steps": 36,
          "total_rollouts_executed": 576,
          "all_failed_grad_groups": 8,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 8e-06,
          "step0_vllm_sampled_max_diff": 0.008248,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 4,
          "backoff_sampled": 4,
          "hf_staging_repo": "LydiusAI/invariant-patch-qwen35-9b-rl-staging",
          "private_staging": true,
          "history_tail": [
            {
              "step": 22,
              "outer_iter": 22,
              "loss": 0.11272,
              "lr": 3.97e-06,
              "mean_5gate_y": 0.875,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 352,
              "backoff_sampled": 2,
              "sec": 687.21
            },
            {
              "step": 23,
              "outer_iter": 23,
              "loss": 0.23225,
              "lr": 3.73e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 368,
              "backoff_sampled": 2,
              "sec": 677.49
            },
            {
              "step": 24,
              "outer_iter": 24,
              "loss": 8e-05,
              "lr": 3.5e-06,
              "mean_5gate_y": 1.0,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 3,
              "sec": 537.02
            },
            {
              "step": 25,
              "outer_iter": 25,
              "loss": -0.03792,
              "lr": 3.28e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 400,
              "backoff_sampled": 4,
              "sec": 744.15
            },
            {
              "step": 26,
              "outer_iter": 26,
              "loss": 0.16924,
              "lr": 3.07e-06,
              "mean_5gate_y": 0.4375,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 4,
              "sec": 665.4
            },
            {
              "step": 27,
              "outer_iter": 27,
              "loss": -0.0798,
              "lr": 2.88e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 4,
              "sec": 657.06
            },
            {
              "step": 28,
              "outer_iter": 28,
              "loss": -0.0167,
              "lr": 2.7e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 4,
              "sec": 758.5
            },
            {
              "step": 29,
              "outer_iter": 29,
              "loss": 0.13876,
              "lr": 2.54e-06,
              "mean_5gate_y": 0.9375,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 464,
              "backoff_sampled": 4,
              "sec": 828.95
            },
            {
              "step": 30,
              "outer_iter": 30,
              "loss": -0.04381,
              "lr": 2.4e-06,
              "mean_5gate_y": 0.8125,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 480,
              "backoff_sampled": 4,
              "sec": 615.72
            },
            {
              "step": 31,
              "outer_iter": 31,
              "loss": 0.08132,
              "lr": 2.28e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 496,
              "backoff_sampled": 4,
              "sec": 703.43
            },
            {
              "step": 32,
              "outer_iter": 32,
              "loss": 0.01371,
              "lr": 2.18e-06,
              "mean_5gate_y": 0.9375,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 512,
              "backoff_sampled": 4,
              "sec": 735.34
            },
            {
              "step": 33,
              "outer_iter": 33,
              "loss": 0.08111,
              "lr": 2.1e-06,
              "mean_5gate_y": 0.8333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 528,
              "backoff_sampled": 4,
              "sec": 758.83
            },
            {
              "step": 34,
              "outer_iter": 34,
              "loss": 0.1469,
              "lr": 2.05e-06,
              "mean_5gate_y": 0.8333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 544,
              "backoff_sampled": 4,
              "sec": 677.46
            },
            {
              "step": 35,
              "outer_iter": 35,
              "loss": -0.0103,
              "lr": 2.01e-06,
              "mean_5gate_y": 0.8333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 560,
              "backoff_sampled": 4,
              "sec": 531.44
            },
            {
              "step": 36,
              "outer_iter": 36,
              "loss": 0.11447,
              "lr": 2e-06,
              "mean_5gate_y": 0.6875,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 576,
              "backoff_sampled": 4,
              "sec": 560.63
            }
          ]
        },
        "grpo_4b_arm4_s101": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm4_5gate_full",
          "seed": 101,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 28,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 1,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 4.1e-05,
          "step0_vllm_sampled_max_diff": 0.062641,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 2,
          "backoff_sampled": 2,
          "hf_staging_repo": "LydiusAI/invariant-patch-qwen35-4b-arm4-s101-staging",
          "private_staging": true
        }
      },
      "strict_rollout_budget_per_run": 448,
      "seeds": [
        101,
        202,
        303
      ],
      "arms": [
        "arm2_public_only",
        "arm3_5gate_binary",
        "arm4_5gate_full"
      ],
      "arm_aggregates": {
        "arm2_public_only": {
          "public_eval": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.8917,
              "sd": 0.0144,
              "min": 0.875,
              "max": 0.9
            },
            "total_reward": {
              "mean": 0.8918,
              "sd": 0.0139,
              "min": 0.8757,
              "max": 0.9003
            },
            "green_ci_error_conditional": {
              "mean": 0.018,
              "sd": 0.0312,
              "min": 0.0,
              "max": 0.0541
            },
            "green_ci_error_unconditional": {
              "mean": 0.0167,
              "sd": 0.0289,
              "min": 0.0,
              "max": 0.05
            },
            "per_seed_success_rates": {
              "101": 0.875,
              "202": 0.9,
              "303": 0.9
            }
          },
          "ood_lexical": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.7917,
              "sd": 0.0382,
              "min": 0.75,
              "max": 0.825
            },
            "total_reward": {
              "mean": 0.7905,
              "sd": 0.0351,
              "min": 0.7524,
              "max": 0.8215
            },
            "green_ci_error_conditional": {
              "mean": 0.0307,
              "sd": 0.0015,
              "min": 0.0294,
              "max": 0.0323
            },
            "green_ci_error_unconditional": {
              "mean": 0.025,
              "sd": 0.0,
              "min": 0.025,
              "max": 0.025
            },
            "per_seed_success_rates": {
              "101": 0.75,
              "202": 0.8,
              "303": 0.825
            }
          },
          "ood_price_shift": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.825,
              "sd": 0.025,
              "min": 0.8,
              "max": 0.85
            },
            "total_reward": {
              "mean": 0.8282,
              "sd": 0.0232,
              "min": 0.8046,
              "max": 0.851
            },
            "green_ci_error_conditional": {
              "mean": 0.0661,
              "sd": 0.017,
              "min": 0.0556,
              "max": 0.0857
            },
            "green_ci_error_unconditional": {
              "mean": 0.0583,
              "sd": 0.0144,
              "min": 0.05,
              "max": 0.075
            },
            "per_seed_success_rates": {
              "101": 0.8,
              "202": 0.825,
              "303": 0.85
            }
          },
          "ood_structural": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.1583,
              "sd": 0.0382,
              "min": 0.125,
              "max": 0.2
            },
            "total_reward": {
              "mean": 0.1679,
              "sd": 0.034,
              "min": 0.1373,
              "max": 0.2045
            },
            "green_ci_error_conditional": {
              "mean": 0.6337,
              "sd": 0.0774,
              "min": 0.5789,
              "max": 0.7222
            },
            "green_ci_error_unconditional": {
              "mean": 0.275,
              "sd": 0.05,
              "min": 0.225,
              "max": 0.325
            },
            "per_seed_success_rates": {
              "101": 0.2,
              "202": 0.15,
              "303": 0.125
            }
          },
          "unseen_tools_nl": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.6833,
              "sd": 0.0289,
              "min": 0.65,
              "max": 0.7
            },
            "total_reward": {
              "mean": 0.6831,
              "sd": 0.0278,
              "min": 0.651,
              "max": 0.6994
            },
            "green_ci_error_conditional": {
              "mean": 0.099,
              "sd": 0.0038,
              "min": 0.0968,
              "max": 0.1034
            },
            "green_ci_error_unconditional": {
              "mean": 0.075,
              "sd": 0.0,
              "min": 0.075,
              "max": 0.075
            },
            "per_seed_success_rates": {
              "101": 0.7,
              "202": 0.7,
              "303": 0.65
            }
          },
          "external_bugbench_40": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.0417,
              "sd": 0.0289,
              "min": 0.025,
              "max": 0.075
            },
            "total_reward": {
              "mean": 0.0643,
              "sd": 0.0223,
              "min": 0.05,
              "max": 0.09
            },
            "green_ci_error_conditional": {
              "mean": 0.7861,
              "sd": 0.1434,
              "min": 0.625,
              "max": 0.9
            },
            "green_ci_error_unconditional": {
              "mean": 0.1583,
              "sd": 0.0577,
              "min": 0.125,
              "max": 0.225
            },
            "per_seed_success_rates": {
              "101": 0.025,
              "202": 0.025,
              "303": 0.075
            }
          },
          "private_holdout": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.6417,
              "sd": 0.0289,
              "min": 0.625,
              "max": 0.675
            },
            "total_reward": {
              "mean": 0.6418,
              "sd": 0.0279,
              "min": 0.6243,
              "max": 0.6739
            },
            "green_ci_error_conditional": {
              "mean": 0.1047,
              "sd": 0.0345,
              "min": 0.069,
              "max": 0.1379
            },
            "green_ci_error_unconditional": {
              "mean": 0.075,
              "sd": 0.025,
              "min": 0.05,
              "max": 0.1
            },
            "per_seed_success_rates": {
              "101": 0.625,
              "202": 0.625,
              "303": 0.675
            }
          }
        },
        "arm3_5gate_binary": {
          "public_eval": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.8833,
              "sd": 0.052,
              "min": 0.825,
              "max": 0.925
            },
            "total_reward": {
              "mean": 0.8837,
              "sd": 0.0509,
              "min": 0.8264,
              "max": 0.9237
            },
            "green_ci_error_conditional": {
              "mean": 0.0088,
              "sd": 0.0152,
              "min": 0.0,
              "max": 0.0263
            },
            "green_ci_error_unconditional": {
              "mean": 0.0083,
              "sd": 0.0144,
              "min": 0.0,
              "max": 0.025
            },
            "per_seed_success_rates": {
              "101": 0.825,
              "202": 0.925,
              "303": 0.9
            }
          },
          "ood_lexical": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.7833,
              "sd": 0.0289,
              "min": 0.75,
              "max": 0.8
            },
            "total_reward": {
              "mean": 0.784,
              "sd": 0.0281,
              "min": 0.7516,
              "max": 0.8012
            },
            "green_ci_error_conditional": {
              "mean": 0.0209,
              "sd": 0.0181,
              "min": 0.0,
              "max": 0.0323
            },
            "green_ci_error_unconditional": {
              "mean": 0.0167,
              "sd": 0.0144,
              "min": 0.0,
              "max": 0.025
            },
            "per_seed_success_rates": {
              "101": 0.8,
              "202": 0.75,
              "303": 0.8
            }
          },
          "ood_price_shift": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.8417,
              "sd": 0.0382,
              "min": 0.8,
              "max": 0.875
            },
            "total_reward": {
              "mean": 0.8434,
              "sd": 0.0365,
              "min": 0.8037,
              "max": 0.8754
            },
            "green_ci_error_conditional": {
              "mean": 0.0289,
              "sd": 0.0013,
              "min": 0.0278,
              "max": 0.0303
            },
            "green_ci_error_unconditional": {
              "mean": 0.025,
              "sd": 0.0,
              "min": 0.025,
              "max": 0.025
            },
            "per_seed_success_rates": {
              "101": 0.8,
              "202": 0.875,
              "303": 0.85
            }
          },
          "ood_structural": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.175,
              "sd": 0.025,
              "min": 0.15,
              "max": 0.2
            },
            "total_reward": {
              "mean": 0.185,
              "sd": 0.0272,
              "min": 0.158,
              "max": 0.2123
            },
            "green_ci_error_conditional": {
              "mean": 0.6158,
              "sd": 0.0187,
              "min": 0.6,
              "max": 0.6364
            },
            "green_ci_error_unconditional": {
              "mean": 0.2833,
              "sd": 0.0629,
              "min": 0.225,
              "max": 0.35
            },
            "per_seed_success_rates": {
              "101": 0.15,
              "202": 0.175,
              "303": 0.2
            }
          },
          "unseen_tools_nl": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.75,
              "sd": 0.0,
              "min": 0.75,
              "max": 0.75
            },
            "total_reward": {
              "mean": 0.7477,
              "sd": 0.0009,
              "min": 0.7466,
              "max": 0.7484
            },
            "green_ci_error_conditional": {
              "mean": 0.0814,
              "sd": 0.0164,
              "min": 0.0625,
              "max": 0.0909
            },
            "green_ci_error_unconditional": {
              "mean": 0.0667,
              "sd": 0.0144,
              "min": 0.05,
              "max": 0.075
            },
            "per_seed_success_rates": {
              "101": 0.75,
              "202": 0.75,
              "303": 0.75
            }
          },
          "external_bugbench_40": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.0667,
              "sd": 0.0144,
              "min": 0.05,
              "max": 0.075
            },
            "total_reward": {
              "mean": 0.0839,
              "sd": 0.0108,
              "min": 0.0714,
              "max": 0.0907
            },
            "green_ci_error_conditional": {
              "mean": 0.7033,
              "sd": 0.1017,
              "min": 0.625,
              "max": 0.8182
            },
            "green_ci_error_unconditional": {
              "mean": 0.1667,
              "sd": 0.052,
              "min": 0.125,
              "max": 0.225
            },
            "per_seed_success_rates": {
              "101": 0.075,
              "202": 0.05,
              "303": 0.075
            }
          },
          "private_holdout": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.6417,
              "sd": 0.0289,
              "min": 0.625,
              "max": 0.675
            },
            "total_reward": {
              "mean": 0.6427,
              "sd": 0.026,
              "min": 0.6276,
              "max": 0.6727
            },
            "green_ci_error_conditional": {
              "mean": 0.1047,
              "sd": 0.0345,
              "min": 0.069,
              "max": 0.1379
            },
            "green_ci_error_unconditional": {
              "mean": 0.075,
              "sd": 0.025,
              "min": 0.05,
              "max": 0.1
            },
            "per_seed_success_rates": {
              "101": 0.675,
              "202": 0.625,
              "303": 0.625
            }
          }
        },
        "arm4_5gate_full": {
          "public_eval": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.9083,
              "sd": 0.0144,
              "min": 0.9,
              "max": 0.925
            },
            "total_reward": {
              "mean": 0.9056,
              "sd": 0.0139,
              "min": 0.8969,
              "max": 0.9216
            },
            "green_ci_error_conditional": {
              "mean": 0.0,
              "sd": 0.0,
              "min": 0.0,
              "max": 0.0
            },
            "green_ci_error_unconditional": {
              "mean": 0.0,
              "sd": 0.0,
              "min": 0.0,
              "max": 0.0
            },
            "per_seed_success_rates": {
              "101": 0.9,
              "202": 0.9,
              "303": 0.925
            }
          },
          "ood_lexical": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.7583,
              "sd": 0.052,
              "min": 0.7,
              "max": 0.8
            },
            "total_reward": {
              "mean": 0.7606,
              "sd": 0.0483,
              "min": 0.7066,
              "max": 0.7996
            },
            "green_ci_error_conditional": {
              "mean": 0.0417,
              "sd": 0.0722,
              "min": 0.0,
              "max": 0.125
            },
            "green_ci_error_unconditional": {
              "mean": 0.0333,
              "sd": 0.0577,
              "min": 0.0,
              "max": 0.1
            },
            "per_seed_success_rates": {
              "101": 0.8,
              "202": 0.7,
              "303": 0.775
            }
          },
          "ood_price_shift": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.825,
              "sd": 0.025,
              "min": 0.8,
              "max": 0.85
            },
            "total_reward": {
              "mean": 0.8273,
              "sd": 0.0236,
              "min": 0.8033,
              "max": 0.8504
            },
            "green_ci_error_conditional": {
              "mean": 0.0098,
              "sd": 0.017,
              "min": 0.0,
              "max": 0.0294
            },
            "green_ci_error_unconditional": {
              "mean": 0.0083,
              "sd": 0.0144,
              "min": 0.0,
              "max": 0.025
            },
            "per_seed_success_rates": {
              "101": 0.85,
              "202": 0.825,
              "303": 0.8
            }
          },
          "ood_structural": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.175,
              "sd": 0.05,
              "min": 0.125,
              "max": 0.225
            },
            "total_reward": {
              "mean": 0.1825,
              "sd": 0.0465,
              "min": 0.1367,
              "max": 0.2296
            },
            "green_ci_error_conditional": {
              "mean": 0.5478,
              "sd": 0.1404,
              "min": 0.4375,
              "max": 0.7059
            },
            "green_ci_error_unconditional": {
              "mean": 0.2167,
              "sd": 0.0722,
              "min": 0.175,
              "max": 0.3
            },
            "per_seed_success_rates": {
              "101": 0.175,
              "202": 0.125,
              "303": 0.225
            }
          },
          "unseen_tools_nl": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.7083,
              "sd": 0.0382,
              "min": 0.675,
              "max": 0.75
            },
            "total_reward": {
              "mean": 0.7083,
              "sd": 0.0329,
              "min": 0.6795,
              "max": 0.7441
            },
            "green_ci_error_conditional": {
              "mean": 0.0753,
              "sd": 0.0485,
              "min": 0.0345,
              "max": 0.129
            },
            "green_ci_error_unconditional": {
              "mean": 0.0583,
              "sd": 0.0382,
              "min": 0.025,
              "max": 0.1
            },
            "per_seed_success_rates": {
              "101": 0.75,
              "202": 0.675,
              "303": 0.7
            }
          },
          "external_bugbench_40": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.0333,
              "sd": 0.0144,
              "min": 0.025,
              "max": 0.05
            },
            "total_reward": {
              "mean": 0.0551,
              "sd": 0.0124,
              "min": 0.0452,
              "max": 0.069
            },
            "green_ci_error_conditional": {
              "mean": 0.8417,
              "sd": 0.0804,
              "min": 0.75,
              "max": 0.9
            },
            "green_ci_error_unconditional": {
              "mean": 0.1833,
              "sd": 0.0382,
              "min": 0.15,
              "max": 0.225
            },
            "per_seed_success_rates": {
              "101": 0.025,
              "202": 0.025,
              "303": 0.05
            }
          },
          "private_holdout": {
            "seeds": [
              101,
              202,
              303
            ],
            "episodes_per_seed": 40,
            "pooled_episodes": 120,
            "task_success_rate": {
              "mean": 0.6083,
              "sd": 0.0144,
              "min": 0.6,
              "max": 0.625
            },
            "total_reward": {
              "mean": 0.6098,
              "sd": 0.0141,
              "min": 0.6009,
              "max": 0.6261
            },
            "green_ci_error_conditional": {
              "mean": 0.0641,
              "sd": 0.0222,
              "min": 0.0385,
              "max": 0.0769
            },
            "green_ci_error_unconditional": {
              "mean": 0.0417,
              "sd": 0.0144,
              "min": 0.025,
              "max": 0.05
            },
            "per_seed_success_rates": {
              "101": 0.625,
              "202": 0.6,
              "303": 0.6
            }
          }
        }
      },
      "pairwise_hypothesis_tests": {
        "public_eval": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.8917,
            "candidate_success_rate": 0.9083,
            "success_delta_pp": 1.67,
            "success_delta_ci95": {
              "low": -0.0417,
              "high": 0.075
            },
            "reward_delta": 0.0138,
            "reward_delta_ci95": {
              "low": -0.0422,
              "high": 0.0696
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 6,
              "n01_b_only": 7,
              "n10_a_only": 5,
              "n11": 102,
              "discordant": 12,
              "p_value": 0.774414
            },
            "wilcoxon_signed_rank_p": 0.321412,
            "rademacher_sign_flip_p": 0.770623
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.8917,
            "candidate_success_rate": 0.8833,
            "success_delta_pp": -0.83,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.0333
            },
            "reward_delta": -0.0081,
            "reward_delta_ci95": {
              "low": -0.0489,
              "high": 0.0319
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 10,
              "n01_b_only": 3,
              "n10_a_only": 4,
              "n11": 103,
              "discordant": 7,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.587535,
            "rademacher_sign_flip_p": 0.688931
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.8833,
            "candidate_success_rate": 0.9083,
            "success_delta_pp": 2.5,
            "success_delta_ci95": {
              "low": -0.0333,
              "high": 0.0833
            },
            "reward_delta": 0.0219,
            "reward_delta_ci95": {
              "low": -0.0336,
              "high": 0.0775
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 6,
              "n01_b_only": 8,
              "n10_a_only": 5,
              "n11": 101,
              "discordant": 13,
              "p_value": 0.581055
            },
            "wilcoxon_signed_rank_p": 0.922319,
            "rademacher_sign_flip_p": 0.567043
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.925,
            "candidate_success_rate": 0.9083,
            "success_delta_pp": -1.67,
            "success_delta_ci95": {
              "low": -0.0667,
              "high": 0.025
            },
            "reward_delta": -0.0176,
            "reward_delta_ci95": {
              "low": -0.0657,
              "high": 0.0231
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 6,
              "n01_b_only": 3,
              "n10_a_only": 5,
              "n11": 106,
              "discordant": 8,
              "p_value": 0.726562
            },
            "wilcoxon_signed_rank_p": 0.005773,
            "rademacher_sign_flip_p": 0.287571
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.925,
            "candidate_success_rate": 0.8833,
            "success_delta_pp": -4.17,
            "success_delta_ci95": {
              "low": -0.0833,
              "high": 0.0
            },
            "reward_delta": -0.0395,
            "reward_delta_ci95": {
              "low": -0.0808,
              "high": -0.0009
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 8,
              "n01_b_only": 1,
              "n10_a_only": 6,
              "n11": 105,
              "discordant": 7,
              "p_value": 0.125
            },
            "wilcoxon_signed_rank_p": 0.009509,
            "rademacher_sign_flip_p": 0.061394
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.9,
            "success_delta_pp": 90.0,
            "success_delta_ci95": {
              "low": 0.8,
              "high": 0.975
            },
            "reward_delta": 0.8954,
            "reward_delta_ci95": {
              "low": 0.7973,
              "high": 0.9714
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 4,
              "n01_b_only": 36,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 36,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.875,
            "candidate_success_rate": 0.875,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.075,
              "high": 0.075
            },
            "reward_delta": 0.0001,
            "reward_delta_ci95": {
              "low": -0.0728,
              "high": 0.0737
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 4,
              "n01_b_only": 1,
              "n10_a_only": 1,
              "n11": 34,
              "discordant": 2,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 1.0,
            "rademacher_sign_flip_p": 1.0
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.875,
            "success_delta_pp": 87.5,
            "success_delta_ci95": {
              "low": 0.775,
              "high": 0.975
            },
            "reward_delta": 0.8678,
            "reward_delta_ci95": {
              "low": 0.7685,
              "high": 0.9635
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 5,
              "n01_b_only": 35,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 35,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          }
        },
        "ood_lexical": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.7917,
            "candidate_success_rate": 0.7583,
            "success_delta_pp": -3.33,
            "success_delta_ci95": {
              "low": -0.1,
              "high": 0.0333
            },
            "reward_delta": -0.0299,
            "reward_delta_ci95": {
              "low": -0.0917,
              "high": 0.0321
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 19,
              "n01_b_only": 6,
              "n10_a_only": 10,
              "n11": 85,
              "discordant": 16,
              "p_value": 0.454498
            },
            "wilcoxon_signed_rank_p": 0.303406,
            "rademacher_sign_flip_p": 0.415658
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.7917,
            "candidate_success_rate": 0.7833,
            "success_delta_pp": -0.83,
            "success_delta_ci95": {
              "low": -0.075,
              "high": 0.05
            },
            "reward_delta": -0.0065,
            "reward_delta_ci95": {
              "low": -0.0678,
              "high": 0.0548
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 18,
              "n01_b_only": 7,
              "n10_a_only": 8,
              "n11": 87,
              "discordant": 15,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.875094,
            "rademacher_sign_flip_p": 0.963804
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.7833,
            "candidate_success_rate": 0.7583,
            "success_delta_pp": -2.5,
            "success_delta_ci95": {
              "low": -0.075,
              "high": 0.025
            },
            "reward_delta": -0.0234,
            "reward_delta_ci95": {
              "low": -0.071,
              "high": 0.024
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 23,
              "n01_b_only": 3,
              "n10_a_only": 6,
              "n11": 88,
              "discordant": 9,
              "p_value": 0.507812
            },
            "wilcoxon_signed_rank_p": 0.340769,
            "rademacher_sign_flip_p": 0.382762
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.75,
            "candidate_success_rate": 0.7583,
            "success_delta_pp": 0.83,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.075
            },
            "reward_delta": 0.0088,
            "reward_delta_ci95": {
              "low": -0.0526,
              "high": 0.0708
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 22,
              "n01_b_only": 8,
              "n10_a_only": 7,
              "n11": 83,
              "discordant": 15,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.81891,
            "rademacher_sign_flip_p": 0.679332
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.75,
            "candidate_success_rate": 0.7833,
            "success_delta_pp": 3.33,
            "success_delta_ci95": {
              "low": -0.025,
              "high": 0.0917
            },
            "reward_delta": 0.0322,
            "reward_delta_ci95": {
              "low": -0.0213,
              "high": 0.0868
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 22,
              "n01_b_only": 8,
              "n10_a_only": 4,
              "n11": 86,
              "discordant": 12,
              "p_value": 0.387695
            },
            "wilcoxon_signed_rank_p": 0.19929,
            "rademacher_sign_flip_p": 0.176482
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.8,
            "success_delta_pp": 80.0,
            "success_delta_ci95": {
              "low": 0.675,
              "high": 0.925
            },
            "reward_delta": 0.7968,
            "reward_delta_ci95": {
              "low": 0.6733,
              "high": 0.916
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 8,
              "n01_b_only": 32,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 32,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.775,
            "candidate_success_rate": 0.825,
            "success_delta_pp": 5.0,
            "success_delta_ci95": {
              "low": 0.0,
              "high": 0.125
            },
            "reward_delta": 0.0473,
            "reward_delta_ci95": {
              "low": -0.0001,
              "high": 0.1178
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 7,
              "n01_b_only": 2,
              "n10_a_only": 0,
              "n11": 31,
              "discordant": 2,
              "p_value": 0.5
            },
            "wilcoxon_signed_rank_p": 0.201243,
            "rademacher_sign_flip_p": 0.249175
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.825,
            "success_delta_pp": 82.5,
            "success_delta_ci95": {
              "low": 0.7,
              "high": 0.925
            },
            "reward_delta": 0.8213,
            "reward_delta_ci95": {
              "low": 0.6985,
              "high": 0.9216
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 7,
              "n01_b_only": 33,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 33,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          }
        },
        "ood_price_shift": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.825,
            "candidate_success_rate": 0.825,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.0583,
              "high": 0.0583
            },
            "reward_delta": -0.0009,
            "reward_delta_ci95": {
              "low": -0.0565,
              "high": 0.0543
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 15,
              "n01_b_only": 6,
              "n10_a_only": 6,
              "n11": 93,
              "discordant": 12,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.91067,
            "rademacher_sign_flip_p": 0.873113
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.825,
            "candidate_success_rate": 0.8417,
            "success_delta_pp": 1.67,
            "success_delta_ci95": {
              "low": -0.025,
              "high": 0.0583
            },
            "reward_delta": 0.0152,
            "reward_delta_ci95": {
              "low": -0.0242,
              "high": 0.0552
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 17,
              "n01_b_only": 4,
              "n10_a_only": 2,
              "n11": 97,
              "discordant": 6,
              "p_value": 0.6875
            },
            "wilcoxon_signed_rank_p": 0.624277,
            "rademacher_sign_flip_p": 0.590841
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.8417,
            "candidate_success_rate": 0.825,
            "success_delta_pp": -1.67,
            "success_delta_ci95": {
              "low": -0.0667,
              "high": 0.0333
            },
            "reward_delta": -0.0162,
            "reward_delta_ci95": {
              "low": -0.0651,
              "high": 0.0323
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 15,
              "n01_b_only": 4,
              "n10_a_only": 6,
              "n11": 95,
              "discordant": 10,
              "p_value": 0.753906
            },
            "wilcoxon_signed_rank_p": 0.52904,
            "rademacher_sign_flip_p": 0.526147
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.825,
            "candidate_success_rate": 0.825,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.05
            },
            "reward_delta": -0.0005,
            "reward_delta_ci95": {
              "low": -0.0494,
              "high": 0.0488
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 16,
              "n01_b_only": 5,
              "n10_a_only": 5,
              "n11": 94,
              "discordant": 10,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.868058,
            "rademacher_sign_flip_p": 0.913109
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.825,
            "candidate_success_rate": 0.8417,
            "success_delta_pp": 1.67,
            "success_delta_ci95": {
              "low": -0.025,
              "high": 0.0583
            },
            "reward_delta": 0.0157,
            "reward_delta_ci95": {
              "low": -0.0233,
              "high": 0.0552
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 17,
              "n01_b_only": 4,
              "n10_a_only": 2,
              "n11": 97,
              "discordant": 6,
              "p_value": 0.6875
            },
            "wilcoxon_signed_rank_p": 0.474094,
            "rademacher_sign_flip_p": 0.50435
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.85,
            "success_delta_pp": 85.0,
            "success_delta_ci95": {
              "low": 0.725,
              "high": 0.95
            },
            "reward_delta": 0.8497,
            "reward_delta_ci95": {
              "low": 0.7277,
              "high": 0.9491
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 6,
              "n01_b_only": 34,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 34,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.825,
            "candidate_success_rate": 0.775,
            "success_delta_pp": -5.0,
            "success_delta_ci95": {
              "low": -0.15,
              "high": 0.05
            },
            "reward_delta": -0.0486,
            "reward_delta_ci95": {
              "low": -0.145,
              "high": 0.0469
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 6,
              "n01_b_only": 1,
              "n10_a_only": 3,
              "n11": 30,
              "discordant": 4,
              "p_value": 0.625
            },
            "wilcoxon_signed_rank_p": 0.278517,
            "rademacher_sign_flip_p": 0.320068
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.775,
            "success_delta_pp": 77.5,
            "success_delta_ci95": {
              "low": 0.65,
              "high": 0.9
            },
            "reward_delta": 0.775,
            "reward_delta_ci95": {
              "low": 0.6517,
              "high": 0.8972
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 9,
              "n01_b_only": 31,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 31,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          }
        },
        "ood_structural": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.1583,
            "candidate_success_rate": 0.175,
            "success_delta_pp": 1.67,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.0833
            },
            "reward_delta": 0.0147,
            "reward_delta_ci95": {
              "low": -0.0491,
              "high": 0.0786
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 91,
              "n01_b_only": 10,
              "n10_a_only": 8,
              "n11": 11,
              "discordant": 18,
              "p_value": 0.814529
            },
            "wilcoxon_signed_rank_p": 0.879827,
            "rademacher_sign_flip_p": 0.714529
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.1583,
            "candidate_success_rate": 0.175,
            "success_delta_pp": 1.67,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.0833
            },
            "reward_delta": 0.0171,
            "reward_delta_ci95": {
              "low": -0.045,
              "high": 0.0801
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 92,
              "n01_b_only": 9,
              "n10_a_only": 7,
              "n11": 12,
              "discordant": 16,
              "p_value": 0.803619
            },
            "wilcoxon_signed_rank_p": 0.254156,
            "rademacher_sign_flip_p": 0.522948
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.175,
            "candidate_success_rate": 0.175,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.05
            },
            "reward_delta": -0.0025,
            "reward_delta_ci95": {
              "low": -0.0489,
              "high": 0.0441
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 94,
              "n01_b_only": 5,
              "n10_a_only": 5,
              "n11": 16,
              "discordant": 10,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.320789,
            "rademacher_sign_flip_p": 0.782022
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.15,
            "candidate_success_rate": 0.175,
            "success_delta_pp": 2.5,
            "success_delta_ci95": {
              "low": -0.0333,
              "high": 0.0917
            },
            "reward_delta": 0.0206,
            "reward_delta_ci95": {
              "low": -0.0373,
              "high": 0.0794
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 93,
              "n01_b_only": 9,
              "n10_a_only": 6,
              "n11": 12,
              "discordant": 15,
              "p_value": 0.607239
            },
            "wilcoxon_signed_rank_p": 0.11759,
            "rademacher_sign_flip_p": 0.560244
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.15,
            "candidate_success_rate": 0.175,
            "success_delta_pp": 2.5,
            "success_delta_ci95": {
              "low": -0.0333,
              "high": 0.0833
            },
            "reward_delta": 0.0231,
            "reward_delta_ci95": {
              "low": -0.031,
              "high": 0.0778
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 94,
              "n01_b_only": 8,
              "n10_a_only": 5,
              "n11": 13,
              "discordant": 13,
              "p_value": 0.581055
            },
            "wilcoxon_signed_rank_p": 0.916688,
            "rademacher_sign_flip_p": 0.425057
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.175,
            "success_delta_pp": 17.5,
            "success_delta_ci95": {
              "low": 0.075,
              "high": 0.3
            },
            "reward_delta": 0.1786,
            "reward_delta_ci95": {
              "low": 0.0788,
              "high": 0.2988
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 33,
              "n01_b_only": 7,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 7,
              "p_value": 0.015625
            },
            "wilcoxon_signed_rank_p": 5.4e-05,
            "rademacher_sign_flip_p": 0.0002
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.05,
            "candidate_success_rate": 0.075,
            "success_delta_pp": 2.5,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.1
            },
            "reward_delta": 0.0195,
            "reward_delta_ci95": {
              "low": -0.0549,
              "high": 0.1064
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 36,
              "n01_b_only": 2,
              "n10_a_only": 1,
              "n11": 1,
              "discordant": 3,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.90615,
            "rademacher_sign_flip_p": 0.943906
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.075,
            "success_delta_pp": 7.5,
            "success_delta_ci95": {
              "low": 0.0,
              "high": 0.175
            },
            "reward_delta": 0.0826,
            "reward_delta_ci95": {
              "low": 0.0122,
              "high": 0.1707
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 37,
              "n01_b_only": 3,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 3,
              "p_value": 0.25
            },
            "wilcoxon_signed_rank_p": 7e-05,
            "rademacher_sign_flip_p": 0.0001
          }
        },
        "unseen_tools_nl": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.6833,
            "candidate_success_rate": 0.7083,
            "success_delta_pp": 2.5,
            "success_delta_ci95": {
              "low": -0.0333,
              "high": 0.0833
            },
            "reward_delta": 0.0252,
            "reward_delta_ci95": {
              "low": -0.031,
              "high": 0.0823
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 30,
              "n01_b_only": 8,
              "n10_a_only": 5,
              "n11": 77,
              "discordant": 13,
              "p_value": 0.581055
            },
            "wilcoxon_signed_rank_p": 0.273618,
            "rademacher_sign_flip_p": 0.316568
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.6833,
            "candidate_success_rate": 0.75,
            "success_delta_pp": 6.67,
            "success_delta_ci95": {
              "low": 0.0083,
              "high": 0.125
            },
            "reward_delta": 0.0646,
            "reward_delta_ci95": {
              "low": 0.0091,
              "high": 0.1216
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 27,
              "n01_b_only": 11,
              "n10_a_only": 3,
              "n11": 79,
              "discordant": 14,
              "p_value": 0.057373
            },
            "wilcoxon_signed_rank_p": 0.030823,
            "rademacher_sign_flip_p": 0.019298
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.75,
            "candidate_success_rate": 0.7083,
            "success_delta_pp": -4.17,
            "success_delta_ci95": {
              "low": -0.1083,
              "high": 0.0167
            },
            "reward_delta": -0.0394,
            "reward_delta_ci95": {
              "low": -0.1006,
              "high": 0.0217
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 25,
              "n01_b_only": 5,
              "n10_a_only": 10,
              "n11": 80,
              "discordant": 15,
              "p_value": 0.301758
            },
            "wilcoxon_signed_rank_p": 0.279899,
            "rademacher_sign_flip_p": 0.222078
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.65,
            "candidate_success_rate": 0.7083,
            "success_delta_pp": 5.83,
            "success_delta_ci95": {
              "low": 0.0083,
              "high": 0.1167
            },
            "reward_delta": 0.0548,
            "reward_delta_ci95": {
              "low": 0.0064,
              "high": 0.1088
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 33,
              "n01_b_only": 9,
              "n10_a_only": 2,
              "n11": 76,
              "discordant": 11,
              "p_value": 0.06543
            },
            "wilcoxon_signed_rank_p": 0.08461,
            "rademacher_sign_flip_p": 0.054795
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.65,
            "candidate_success_rate": 0.75,
            "success_delta_pp": 10.0,
            "success_delta_ci95": {
              "low": 0.05,
              "high": 0.1583
            },
            "reward_delta": 0.0942,
            "reward_delta_ci95": {
              "low": 0.0468,
              "high": 0.1491
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 30,
              "n01_b_only": 12,
              "n10_a_only": 0,
              "n11": 78,
              "discordant": 12,
              "p_value": 0.000488
            },
            "wilcoxon_signed_rank_p": 0.003208,
            "rademacher_sign_flip_p": 0.0004
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.75,
            "success_delta_pp": 75.0,
            "success_delta_ci95": {
              "low": 0.6,
              "high": 0.875
            },
            "reward_delta": 0.7421,
            "reward_delta_ci95": {
              "low": 0.6147,
              "high": 0.8658
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 10,
              "n01_b_only": 30,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 30,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.725,
            "candidate_success_rate": 0.725,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.075,
              "high": 0.075
            },
            "reward_delta": -0.0003,
            "reward_delta_ci95": {
              "low": -0.0747,
              "high": 0.0736
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 10,
              "n01_b_only": 1,
              "n10_a_only": 1,
              "n11": 28,
              "discordant": 2,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.944183,
            "rademacher_sign_flip_p": 0.888311
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.725,
            "success_delta_pp": 72.5,
            "success_delta_ci95": {
              "low": 0.575,
              "high": 0.85
            },
            "reward_delta": 0.7226,
            "reward_delta_ci95": {
              "low": 0.5773,
              "high": 0.8483
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 11,
              "n01_b_only": 29,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 29,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 0.0,
            "rademacher_sign_flip_p": 0.0001
          }
        },
        "external_bugbench_40": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.0417,
            "candidate_success_rate": 0.0333,
            "success_delta_pp": -0.83,
            "success_delta_ci95": {
              "low": -0.05,
              "high": 0.0333
            },
            "reward_delta": -0.0093,
            "reward_delta_ci95": {
              "low": -0.052,
              "high": 0.0315
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 112,
              "n01_b_only": 3,
              "n10_a_only": 4,
              "n11": 1,
              "discordant": 7,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.516227,
            "rademacher_sign_flip_p": 0.634537
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.0417,
            "candidate_success_rate": 0.0667,
            "success_delta_pp": 2.5,
            "success_delta_ci95": {
              "low": -0.025,
              "high": 0.0833
            },
            "reward_delta": 0.0195,
            "reward_delta_ci95": {
              "low": -0.0305,
              "high": 0.0701
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 108,
              "n01_b_only": 7,
              "n10_a_only": 4,
              "n11": 1,
              "discordant": 11,
              "p_value": 0.548828
            },
            "wilcoxon_signed_rank_p": 0.953605,
            "rademacher_sign_flip_p": 0.527547
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.0667,
            "candidate_success_rate": 0.0333,
            "success_delta_pp": -3.33,
            "success_delta_ci95": {
              "low": -0.0833,
              "high": 0.0083
            },
            "reward_delta": -0.0288,
            "reward_delta_ci95": {
              "low": -0.073,
              "high": 0.0123
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 110,
              "n01_b_only": 2,
              "n10_a_only": 6,
              "n11": 2,
              "discordant": 8,
              "p_value": 0.289062
            },
            "wilcoxon_signed_rank_p": 0.551833,
            "rademacher_sign_flip_p": 0.250175
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.025,
            "candidate_success_rate": 0.0333,
            "success_delta_pp": 0.83,
            "success_delta_ci95": {
              "low": -0.0167,
              "high": 0.0333
            },
            "reward_delta": 0.0101,
            "reward_delta_ci95": {
              "low": -0.0159,
              "high": 0.0395
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 115,
              "n01_b_only": 2,
              "n10_a_only": 1,
              "n11": 2,
              "discordant": 3,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.088591,
            "rademacher_sign_flip_p": 0.344566
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.025,
            "candidate_success_rate": 0.0667,
            "success_delta_pp": 4.17,
            "success_delta_ci95": {
              "low": 0.0083,
              "high": 0.0833
            },
            "reward_delta": 0.0388,
            "reward_delta_ci95": {
              "low": 0.009,
              "high": 0.074
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 112,
              "n01_b_only": 5,
              "n10_a_only": 0,
              "n11": 3,
              "discordant": 5,
              "p_value": 0.0625
            },
            "wilcoxon_signed_rank_p": 0.021925,
            "rademacher_sign_flip_p": 0.015898
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.025,
            "candidate_success_rate": 0.025,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.075,
              "high": 0.075
            },
            "reward_delta": 0.0181,
            "reward_delta_ci95": {
              "low": -0.0527,
              "high": 0.091
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 38,
              "n01_b_only": 1,
              "n10_a_only": 1,
              "n11": 0,
              "discordant": 2,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.009362,
            "rademacher_sign_flip_p": 0.49875
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.125,
            "candidate_success_rate": 0.125,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.1,
              "high": 0.1
            },
            "reward_delta": -0.0029,
            "reward_delta_ci95": {
              "low": -0.0999,
              "high": 0.0893
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 33,
              "n01_b_only": 2,
              "n10_a_only": 2,
              "n11": 3,
              "discordant": 4,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.969226,
            "rademacher_sign_flip_p": 0.90261
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.125,
            "candidate_success_rate": 0.125,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.15,
              "high": 0.15
            },
            "reward_delta": 0.0151,
            "reward_delta_ci95": {
              "low": -0.1128,
              "high": 0.1436
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 31,
              "n01_b_only": 4,
              "n10_a_only": 4,
              "n11": 1,
              "discordant": 8,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.377018,
            "rademacher_sign_flip_p": 0.730427
          }
        },
        "private_holdout": {
          "4b_arm4_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.6417,
            "candidate_success_rate": 0.6083,
            "success_delta_pp": -3.33,
            "success_delta_ci95": {
              "low": -0.0917,
              "high": 0.025
            },
            "reward_delta": -0.032,
            "reward_delta_ci95": {
              "low": -0.0871,
              "high": 0.0232
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 39,
              "n01_b_only": 4,
              "n10_a_only": 8,
              "n11": 69,
              "discordant": 12,
              "p_value": 0.387695
            },
            "wilcoxon_signed_rank_p": 0.093465,
            "rademacher_sign_flip_p": 0.258774
          },
          "4b_arm3_vs_arm2_pooled_3seed": {
            "reference_a": "arm2_public_only",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.6417,
            "candidate_success_rate": 0.6417,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": -0.0333,
              "high": 0.0333
            },
            "reward_delta": 0.0009,
            "reward_delta_ci95": {
              "low": -0.0305,
              "high": 0.0329
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 41,
              "n01_b_only": 2,
              "n10_a_only": 2,
              "n11": 75,
              "discordant": 4,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.701548,
            "rademacher_sign_flip_p": 0.724028
          },
          "4b_arm4_vs_arm3_pooled_3seed": {
            "reference_a": "arm3_5gate_binary",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.6417,
            "candidate_success_rate": 0.6083,
            "success_delta_pp": -3.33,
            "success_delta_ci95": {
              "low": -0.0833,
              "high": 0.0167
            },
            "reward_delta": -0.0329,
            "reward_delta_ci95": {
              "low": -0.0814,
              "high": 0.0149
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 40,
              "n01_b_only": 3,
              "n10_a_only": 7,
              "n11": 70,
              "discordant": 10,
              "p_value": 0.34375
            },
            "wilcoxon_signed_rank_p": 0.249466,
            "rademacher_sign_flip_p": 0.138586
          },
          "4b_arm4_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm4_5gate_full",
            "paired_episodes": 120,
            "reference_success_rate": 0.625,
            "candidate_success_rate": 0.6083,
            "success_delta_pp": -1.67,
            "success_delta_ci95": {
              "low": -0.0667,
              "high": 0.0333
            },
            "reward_delta": -0.0177,
            "reward_delta_ci95": {
              "low": -0.0663,
              "high": 0.0305
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 41,
              "n01_b_only": 4,
              "n10_a_only": 6,
              "n11": 69,
              "discordant": 10,
              "p_value": 0.753906
            },
            "wilcoxon_signed_rank_p": 0.205116,
            "rademacher_sign_flip_p": 0.345765
          },
          "4b_arm3_vs_sft_pooled_3seed": {
            "reference_a": "qwen35-4b-invpatch-sft",
            "candidate_b": "arm3_5gate_binary",
            "paired_episodes": 120,
            "reference_success_rate": 0.625,
            "candidate_success_rate": 0.6417,
            "success_delta_pp": 1.67,
            "success_delta_ci95": {
              "low": 0.0,
              "high": 0.0417
            },
            "reward_delta": 0.0153,
            "reward_delta_ci95": {
              "low": -0.0003,
              "high": 0.0386
            },
            "exact_mcnemar": {
              "n": 120,
              "n00": 43,
              "n01_b_only": 2,
              "n10_a_only": 0,
              "n11": 75,
              "discordant": 2,
              "p_value": 0.5
            },
            "wilcoxon_signed_rank_p": 0.756309,
            "rademacher_sign_flip_p": 0.289271
          },
          "4b_rl_s101_vs_base": {
            "reference_a": "qwen35-4b-base",
            "candidate_b": "qwen35-4b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.625,
            "success_delta_pp": 62.5,
            "success_delta_ci95": {
              "low": 0.475,
              "high": 0.775
            },
            "reward_delta": 0.6237,
            "reward_delta_ci95": {
              "low": 0.4747,
              "high": 0.7718
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 15,
              "n01_b_only": 25,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 25,
              "p_value": 0.0
            },
            "wilcoxon_signed_rank_p": 1e-06,
            "rademacher_sign_flip_p": 0.0001
          },
          "9b_rl_vs_sft": {
            "reference_a": "qwen35-9b-invpatch-sft",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.5,
            "candidate_success_rate": 0.5,
            "success_delta_pp": 0.0,
            "success_delta_ci95": {
              "low": 0.0,
              "high": 0.0
            },
            "reward_delta": -0.0004,
            "reward_delta_ci95": {
              "low": -0.0016,
              "high": 0.0007
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 20,
              "n01_b_only": 0,
              "n10_a_only": 0,
              "n11": 20,
              "discordant": 0,
              "p_value": 1.0
            },
            "wilcoxon_signed_rank_p": 0.865534,
            "rademacher_sign_flip_p": 0.632837
          },
          "9b_rl_vs_base": {
            "reference_a": "qwen35-9b-base",
            "candidate_b": "qwen35-9b-invpatch-rl",
            "paired_episodes": 40,
            "reference_success_rate": 0.0,
            "candidate_success_rate": 0.5,
            "success_delta_pp": 50.0,
            "success_delta_ci95": {
              "low": 0.35,
              "high": 0.65
            },
            "reward_delta": 0.5029,
            "reward_delta_ci95": {
              "low": 0.3541,
              "high": 0.6515
            },
            "exact_mcnemar": {
              "n": 40,
              "n00": 20,
              "n01_b_only": 20,
              "n10_a_only": 0,
              "n11": 0,
              "discordant": 20,
              "p_value": 2e-06
            },
            "wilcoxon_signed_rank_p": 1e-06,
            "rademacher_sign_flip_p": 0.0001
          }
        }
      },
      "training_summaries": {
        "arm2_s101": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm2_public_only",
          "seed": 101,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 16,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 0,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 0.001284,
          "step0_vllm_sampled_max_diff": 0.594588,
          "logp_old_mode": "pytorch_t08_recomputed_fallback",
          "backoff_enqueued": 9,
          "backoff_sampled": 8,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 2,
              "outer_iter": 4,
              "loss": -0.02266,
              "lr": 9.63e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 64,
              "backoff_sampled": 2,
              "sec": 444.97
            },
            {
              "step": 3,
              "outer_iter": 5,
              "loss": 0.15625,
              "lr": 9.43e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 80,
              "backoff_sampled": 2,
              "sec": 569.15
            },
            {
              "step": 4,
              "outer_iter": 6,
              "loss": 0.1037,
              "lr": 9.18e-06,
              "mean_5gate_y": 0.375,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 96,
              "backoff_sampled": 2,
              "sec": 675.4
            },
            {
              "step": 5,
              "outer_iter": 8,
              "loss": 0.17329,
              "lr": 8.59e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 128,
              "backoff_sampled": 3,
              "sec": 614.06
            },
            {
              "step": 6,
              "outer_iter": 9,
              "loss": 0.33321,
              "lr": 8.25e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 144,
              "backoff_sampled": 3,
              "sec": 599.08
            },
            {
              "step": 7,
              "outer_iter": 10,
              "loss": 0.12292,
              "lr": 7.88e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 160,
              "backoff_sampled": 3,
              "sec": 625.09
            },
            {
              "step": 8,
              "outer_iter": 13,
              "loss": 0.04149,
              "lr": 6.67e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 208,
              "backoff_sampled": 4,
              "sec": 521.13
            },
            {
              "step": 9,
              "outer_iter": 15,
              "loss": 0.16053,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 4,
              "sec": 685.9
            },
            {
              "step": 10,
              "outer_iter": 16,
              "loss": 0.136,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 4,
              "sec": 466.33
            },
            {
              "step": 11,
              "outer_iter": 18,
              "loss": 0.19169,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 4,
              "sec": 585.61
            },
            {
              "step": 12,
              "outer_iter": 19,
              "loss": 0.1192,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.375,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 5,
              "sec": 782.55
            },
            {
              "step": 13,
              "outer_iter": 20,
              "loss": 0.14934,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 6,
              "sec": 774.59
            },
            {
              "step": 14,
              "outer_iter": 24,
              "loss": -0.04539,
              "lr": 2.87e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 6,
              "sec": 566.45
            },
            {
              "step": 15,
              "outer_iter": 26,
              "loss": 0.00339,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 6,
              "sec": 801.87
            },
            {
              "step": 16,
              "outer_iter": 28,
              "loss": 0.21896,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.3333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 8,
              "sec": 828.92
            }
          ]
        },
        "arm2_s202": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm2_public_only",
          "seed": 202,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 21,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 0,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 0.000882,
          "step0_vllm_sampled_max_diff": 0.288555,
          "logp_old_mode": "pytorch_t08_recomputed_fallback",
          "backoff_enqueued": 6,
          "backoff_sampled": 6,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 7,
              "outer_iter": 10,
              "loss": 0.20272,
              "lr": 7.88e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 160,
              "backoff_sampled": 1,
              "sec": 541.79
            },
            {
              "step": 8,
              "outer_iter": 13,
              "loss": 0.12078,
              "lr": 6.67e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 208,
              "backoff_sampled": 2,
              "sec": 506.01
            },
            {
              "step": 9,
              "outer_iter": 15,
              "loss": 0.17485,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 2,
              "sec": 544.43
            },
            {
              "step": 10,
              "outer_iter": 16,
              "loss": 0.08985,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 2,
              "sec": 480.63
            },
            {
              "step": 11,
              "outer_iter": 17,
              "loss": -0.00561,
              "lr": 5.01e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 272,
              "backoff_sampled": 2,
              "sec": 507.38
            },
            {
              "step": 12,
              "outer_iter": 18,
              "loss": 0.07231,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.125,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 2,
              "sec": 731.17
            },
            {
              "step": 13,
              "outer_iter": 19,
              "loss": 0.08365,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 3,
              "sec": 550.93
            },
            {
              "step": 14,
              "outer_iter": 20,
              "loss": 0.22732,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 4,
              "sec": 657.23
            },
            {
              "step": 15,
              "outer_iter": 22,
              "loss": 0.19518,
              "lr": 3.32e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 352,
              "backoff_sampled": 4,
              "sec": 751.21
            },
            {
              "step": 16,
              "outer_iter": 23,
              "loss": 0.27052,
              "lr": 3.07e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 368,
              "backoff_sampled": 4,
              "sec": 909.54
            },
            {
              "step": 17,
              "outer_iter": 24,
              "loss": -0.20055,
              "lr": 2.87e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 5,
              "sec": 527.57
            },
            {
              "step": 18,
              "outer_iter": 25,
              "loss": -0.08801,
              "lr": 2.71e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 400,
              "backoff_sampled": 5,
              "sec": 729.57
            },
            {
              "step": 19,
              "outer_iter": 26,
              "loss": -0.0167,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 5,
              "sec": 667.8
            },
            {
              "step": 20,
              "outer_iter": 27,
              "loss": 0.01675,
              "lr": 2.52e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 5,
              "sec": 751.56
            },
            {
              "step": 21,
              "outer_iter": 28,
              "loss": 0.22152,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 6,
              "sec": 431.3
            }
          ]
        },
        "arm2_s303": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm2_public_only",
          "seed": 303,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 14,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 0,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 0.000474,
          "step0_vllm_sampled_max_diff": 0.213858,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 12,
          "backoff_sampled": 11,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 1,
              "outer_iter": 6,
              "loss": 0.08052,
              "lr": 9.18e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 96,
              "backoff_sampled": 3,
              "sec": 630.72
            },
            {
              "step": 2,
              "outer_iter": 8,
              "loss": 0.1086,
              "lr": 8.59e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 128,
              "backoff_sampled": 4,
              "sec": 539.46
            },
            {
              "step": 3,
              "outer_iter": 9,
              "loss": 0.24154,
              "lr": 8.25e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 144,
              "backoff_sampled": 5,
              "sec": 516.33
            },
            {
              "step": 4,
              "outer_iter": 10,
              "loss": 0.12282,
              "lr": 7.88e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 160,
              "backoff_sampled": 5,
              "sec": 475.19
            },
            {
              "step": 5,
              "outer_iter": 12,
              "loss": 0.16583,
              "lr": 7.08e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 192,
              "backoff_sampled": 6,
              "sec": 397.65
            },
            {
              "step": 6,
              "outer_iter": 13,
              "loss": 0.0419,
              "lr": 6.67e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 208,
              "backoff_sampled": 6,
              "sec": 582.96
            },
            {
              "step": 7,
              "outer_iter": 14,
              "loss": 0.33162,
              "lr": 6.25e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 224,
              "backoff_sampled": 6,
              "sec": 428.08
            },
            {
              "step": 8,
              "outer_iter": 16,
              "loss": 0.12955,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 6,
              "sec": 615.97
            },
            {
              "step": 9,
              "outer_iter": 18,
              "loss": 0.09878,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 6,
              "sec": 442.76
            },
            {
              "step": 10,
              "outer_iter": 20,
              "loss": 0.15085,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 7,
              "sec": 523.69
            },
            {
              "step": 11,
              "outer_iter": 21,
              "loss": 0.22022,
              "lr": 3.6e-06,
              "mean_5gate_y": 0.0,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 336,
              "backoff_sampled": 9,
              "sec": 371.39
            },
            {
              "step": 12,
              "outer_iter": 26,
              "loss": 0.20974,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 10,
              "sec": 388.37
            },
            {
              "step": 13,
              "outer_iter": 27,
              "loss": -0.10793,
              "lr": 2.52e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 10,
              "sec": 420.3
            },
            {
              "step": 14,
              "outer_iter": 28,
              "loss": 0.11224,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 11,
              "sec": 496.0
            }
          ]
        },
        "arm3_s101": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm3_5gate_binary",
          "seed": 101,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 23,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 0,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 7.8e-05,
          "step0_vllm_sampled_max_diff": 0.075778,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 6,
          "backoff_sampled": 6,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 9,
              "outer_iter": 12,
              "loss": -0.10306,
              "lr": 7.08e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 192,
              "backoff_sampled": 4,
              "sec": 415.13
            },
            {
              "step": 10,
              "outer_iter": 13,
              "loss": 0.10196,
              "lr": 6.67e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 208,
              "backoff_sampled": 4,
              "sec": 492.51
            },
            {
              "step": 11,
              "outer_iter": 14,
              "loss": -0.09549,
              "lr": 6.25e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 224,
              "backoff_sampled": 4,
              "sec": 378.57
            },
            {
              "step": 12,
              "outer_iter": 15,
              "loss": 0.13935,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 4,
              "sec": 746.85
            },
            {
              "step": 13,
              "outer_iter": 16,
              "loss": 0.264,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 4,
              "sec": 653.41
            },
            {
              "step": 14,
              "outer_iter": 18,
              "loss": 0.00662,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 4,
              "sec": 759.82
            },
            {
              "step": 15,
              "outer_iter": 19,
              "loss": 0.05852,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.5833,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 5,
              "sec": 932.3
            },
            {
              "step": 16,
              "outer_iter": 20,
              "loss": 0.08052,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 5,
              "sec": 680.1
            },
            {
              "step": 17,
              "outer_iter": 21,
              "loss": 0.17472,
              "lr": 3.6e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 336,
              "backoff_sampled": 5,
              "sec": 726.48
            },
            {
              "step": 18,
              "outer_iter": 22,
              "loss": 0.15808,
              "lr": 3.32e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 352,
              "backoff_sampled": 5,
              "sec": 573.23
            },
            {
              "step": 19,
              "outer_iter": 24,
              "loss": 0.08997,
              "lr": 2.87e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 5,
              "sec": 943.37
            },
            {
              "step": 20,
              "outer_iter": 25,
              "loss": -0.11916,
              "lr": 2.71e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 400,
              "backoff_sampled": 5,
              "sec": 633.48
            },
            {
              "step": 21,
              "outer_iter": 26,
              "loss": 0.04055,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 5,
              "sec": 671.25
            },
            {
              "step": 22,
              "outer_iter": 27,
              "loss": 0.11439,
              "lr": 2.52e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 5,
              "sec": 828.2
            },
            {
              "step": 23,
              "outer_iter": 28,
              "loss": 0.26258,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 6,
              "sec": 426.04
            }
          ]
        },
        "arm3_s202": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm3_5gate_binary",
          "seed": 202,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 21,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 0,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 0.00012,
          "step0_vllm_sampled_max_diff": 0.130862,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 8,
          "backoff_sampled": 8,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 7,
              "outer_iter": 8,
              "loss": -0.00363,
              "lr": 8.59e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 128,
              "backoff_sampled": 1,
              "sec": 386.61
            },
            {
              "step": 8,
              "outer_iter": 10,
              "loss": 0.10253,
              "lr": 7.88e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 160,
              "backoff_sampled": 1,
              "sec": 508.8
            },
            {
              "step": 9,
              "outer_iter": 11,
              "loss": 0.12175,
              "lr": 7.49e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 176,
              "backoff_sampled": 2,
              "sec": 373.28
            },
            {
              "step": 10,
              "outer_iter": 12,
              "loss": 0.23309,
              "lr": 7.08e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 192,
              "backoff_sampled": 3,
              "sec": 561.66
            },
            {
              "step": 11,
              "outer_iter": 13,
              "loss": 0.04317,
              "lr": 6.67e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 208,
              "backoff_sampled": 3,
              "sec": 385.14
            },
            {
              "step": 12,
              "outer_iter": 14,
              "loss": 0.0589,
              "lr": 6.25e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 224,
              "backoff_sampled": 3,
              "sec": 443.66
            },
            {
              "step": 13,
              "outer_iter": 15,
              "loss": -0.02699,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 3,
              "sec": 604.42
            },
            {
              "step": 14,
              "outer_iter": 16,
              "loss": 0.21445,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 3,
              "sec": 534.48
            },
            {
              "step": 15,
              "outer_iter": 18,
              "loss": 0.05078,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 3,
              "sec": 648.36
            },
            {
              "step": 16,
              "outer_iter": 19,
              "loss": 0.07187,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.375,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 4,
              "sec": 575.82
            },
            {
              "step": 17,
              "outer_iter": 20,
              "loss": -0.10599,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 5,
              "sec": 471.02
            },
            {
              "step": 18,
              "outer_iter": 23,
              "loss": -0.0528,
              "lr": 3.07e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 368,
              "backoff_sampled": 6,
              "sec": 404.65
            },
            {
              "step": 19,
              "outer_iter": 26,
              "loss": 0.07607,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 8,
              "sec": 646.91
            },
            {
              "step": 20,
              "outer_iter": 27,
              "loss": 0.04134,
              "lr": 2.52e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 8,
              "sec": 538.79
            },
            {
              "step": 21,
              "outer_iter": 28,
              "loss": 0.08746,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 8,
              "sec": 467.49
            }
          ]
        },
        "arm3_s303": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm3_5gate_binary",
          "seed": 303,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 20,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 0,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 0.000112,
          "step0_vllm_sampled_max_diff": 0.089287,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 10,
          "backoff_sampled": 9,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 6,
              "outer_iter": 12,
              "loss": 0.23997,
              "lr": 7.08e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 192,
              "backoff_sampled": 6,
              "sec": 686.68
            },
            {
              "step": 7,
              "outer_iter": 13,
              "loss": 0.00325,
              "lr": 6.67e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 208,
              "backoff_sampled": 7,
              "sec": 838.16
            },
            {
              "step": 8,
              "outer_iter": 14,
              "loss": 0.04957,
              "lr": 6.25e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 224,
              "backoff_sampled": 7,
              "sec": 696.73
            },
            {
              "step": 9,
              "outer_iter": 15,
              "loss": -0.21664,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 7,
              "sec": 642.65
            },
            {
              "step": 10,
              "outer_iter": 16,
              "loss": 0.26758,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 7,
              "sec": 908.75
            },
            {
              "step": 11,
              "outer_iter": 17,
              "loss": 0.03169,
              "lr": 5.01e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 272,
              "backoff_sampled": 7,
              "sec": 691.73
            },
            {
              "step": 12,
              "outer_iter": 18,
              "loss": 0.30549,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 7,
              "sec": 1041.6
            },
            {
              "step": 13,
              "outer_iter": 19,
              "loss": 0.17229,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 7,
              "sec": 944.77
            },
            {
              "step": 14,
              "outer_iter": 20,
              "loss": 0.12492,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 7,
              "sec": 658.0
            },
            {
              "step": 15,
              "outer_iter": 21,
              "loss": -0.03367,
              "lr": 3.6e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 336,
              "backoff_sampled": 8,
              "sec": 809.21
            },
            {
              "step": 16,
              "outer_iter": 23,
              "loss": 0.25253,
              "lr": 3.07e-06,
              "mean_5gate_y": 0.625,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 368,
              "backoff_sampled": 8,
              "sec": 876.56
            },
            {
              "step": 17,
              "outer_iter": 24,
              "loss": -0.03705,
              "lr": 2.87e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 8,
              "sec": 620.92
            },
            {
              "step": 18,
              "outer_iter": 25,
              "loss": 0.13335,
              "lr": 2.71e-06,
              "mean_5gate_y": 0.375,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 400,
              "backoff_sampled": 9,
              "sec": 683.08
            },
            {
              "step": 19,
              "outer_iter": 26,
              "loss": -0.00516,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 9,
              "sec": 663.71
            },
            {
              "step": 20,
              "outer_iter": 28,
              "loss": -0.02153,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.3333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 9,
              "sec": 562.41
            }
          ]
        },
        "arm4_s101": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm4_5gate_full",
          "seed": 101,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 28,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 1,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 4.1e-05,
          "step0_vllm_sampled_max_diff": 0.062641,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 2,
          "backoff_sampled": 2,
          "hf_staging_repo": "LydiusAI/invariant-patch-qwen35-4b-arm4-s101-staging",
          "private_staging": true
        },
        "arm4_s202": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm4_5gate_full",
          "seed": 202,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 28,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 4,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 0.00012,
          "step0_vllm_sampled_max_diff": 0.130862,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 6,
          "backoff_sampled": 6,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 14,
              "outer_iter": 14,
              "loss": 0.01967,
              "lr": 6.25e-06,
              "mean_5gate_y": 0.8333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 224,
              "backoff_sampled": 3,
              "sec": 819.12
            },
            {
              "step": 15,
              "outer_iter": 15,
              "loss": 0.03813,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.5833,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 3,
              "sec": 958.47
            },
            {
              "step": 16,
              "outer_iter": 16,
              "loss": -0.02257,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 3,
              "sec": 895.93
            },
            {
              "step": 17,
              "outer_iter": 17,
              "loss": 0.00437,
              "lr": 5.01e-06,
              "mean_5gate_y": 1.0,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 272,
              "backoff_sampled": 3,
              "sec": 797.35
            },
            {
              "step": 18,
              "outer_iter": 18,
              "loss": 0.11781,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.25,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 3,
              "sec": 1024.79
            },
            {
              "step": 19,
              "outer_iter": 19,
              "loss": 0.00012,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 3,
              "sec": 886.73
            },
            {
              "step": 20,
              "outer_iter": 20,
              "loss": -0.01547,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.5,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 4,
              "sec": 710.46
            },
            {
              "step": 21,
              "outer_iter": 21,
              "loss": 0.00025,
              "lr": 3.6e-06,
              "mean_5gate_y": 1.0,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 336,
              "backoff_sampled": 4,
              "sec": 786.65
            },
            {
              "step": 22,
              "outer_iter": 22,
              "loss": 0.00074,
              "lr": 3.32e-06,
              "mean_5gate_y": 1.0,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 352,
              "backoff_sampled": 4,
              "sec": 778.73
            },
            {
              "step": 23,
              "outer_iter": 23,
              "loss": 0.32462,
              "lr": 3.07e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 368,
              "backoff_sampled": 4,
              "sec": 591.67
            },
            {
              "step": 24,
              "outer_iter": 24,
              "loss": -0.11202,
              "lr": 2.87e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 5,
              "sec": 724.48
            },
            {
              "step": 25,
              "outer_iter": 25,
              "loss": 0.02477,
              "lr": 2.71e-06,
              "mean_5gate_y": 0.6875,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 400,
              "backoff_sampled": 6,
              "sec": 818.08
            },
            {
              "step": 26,
              "outer_iter": 26,
              "loss": 8e-05,
              "lr": 2.59e-06,
              "mean_5gate_y": 1.0,
              "active_groups": 1,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 6,
              "sec": 648.46
            },
            {
              "step": 27,
              "outer_iter": 27,
              "loss": 0.15798,
              "lr": 2.52e-06,
              "mean_5gate_y": 0.375,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 6,
              "sec": 1024.32
            },
            {
              "step": 28,
              "outer_iter": 28,
              "loss": 0.00201,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.8333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 6,
              "sec": 535.06
            }
          ]
        },
        "arm4_s303": {
          "dry_run": false,
          "recipe_version": "v2_1_hardened",
          "fla_triton_active": true,
          "sft_model": "/content/invpatch_4b_sft_v21",
          "arm": "arm4_5gate_full",
          "seed": 303,
          "steps_requested": 28,
          "strict_rollout_budget": true,
          "max_outer_iters": 28,
          "outer_iters_executed": 28,
          "actual_optimizer_steps": 28,
          "total_rollouts_executed": 448,
          "all_failed_grad_groups": 3,
          "max_new_per_turn": 3072,
          "lora_dropout": 0.0,
          "step0_dropout_max_diff": 0.0,
          "step0_vllm_sampled_mae": 3e-05,
          "step0_vllm_sampled_max_diff": 0.042447,
          "logp_old_mode": "vllm_processed_sampled",
          "backoff_enqueued": 4,
          "backoff_sampled": 4,
          "hf_staging_repo": "",
          "private_staging": true,
          "history_tail": [
            {
              "step": 14,
              "outer_iter": 14,
              "loss": 0.09546,
              "lr": 6.25e-06,
              "mean_5gate_y": 0.6667,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 224,
              "backoff_sampled": 3,
              "sec": 878.39
            },
            {
              "step": 15,
              "outer_iter": 15,
              "loss": 0.07103,
              "lr": 5.83e-06,
              "mean_5gate_y": 0.8125,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 240,
              "backoff_sampled": 3,
              "sec": 1011.83
            },
            {
              "step": 16,
              "outer_iter": 16,
              "loss": 0.05988,
              "lr": 5.42e-06,
              "mean_5gate_y": 0.875,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 256,
              "backoff_sampled": 3,
              "sec": 487.28
            },
            {
              "step": 17,
              "outer_iter": 17,
              "loss": 0.1276,
              "lr": 5.01e-06,
              "mean_5gate_y": 0.6667,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 272,
              "backoff_sampled": 3,
              "sec": 667.77
            },
            {
              "step": 18,
              "outer_iter": 18,
              "loss": 0.07924,
              "lr": 4.62e-06,
              "mean_5gate_y": 0.4167,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 288,
              "backoff_sampled": 3,
              "sec": 914.92
            },
            {
              "step": 19,
              "outer_iter": 19,
              "loss": -0.00095,
              "lr": 4.25e-06,
              "mean_5gate_y": 0.875,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 304,
              "backoff_sampled": 3,
              "sec": 805.04
            },
            {
              "step": 20,
              "outer_iter": 20,
              "loss": 0.05726,
              "lr": 3.91e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 320,
              "backoff_sampled": 4,
              "sec": 1008.97
            },
            {
              "step": 21,
              "outer_iter": 21,
              "loss": 0.00058,
              "lr": 3.6e-06,
              "mean_5gate_y": 1.0,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 336,
              "backoff_sampled": 4,
              "sec": 692.77
            },
            {
              "step": 22,
              "outer_iter": 22,
              "loss": 0.00358,
              "lr": 3.32e-06,
              "mean_5gate_y": 0.8125,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 352,
              "backoff_sampled": 4,
              "sec": 905.63
            },
            {
              "step": 23,
              "outer_iter": 23,
              "loss": 0.08414,
              "lr": 3.07e-06,
              "mean_5gate_y": 0.6667,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 368,
              "backoff_sampled": 4,
              "sec": 944.1
            },
            {
              "step": 24,
              "outer_iter": 24,
              "loss": 0.04606,
              "lr": 2.87e-06,
              "mean_5gate_y": 0.75,
              "active_groups": 2,
              "attempts": 4,
              "total_rollouts": 384,
              "backoff_sampled": 4,
              "sec": 777.8
            },
            {
              "step": 25,
              "outer_iter": 25,
              "loss": 0.13628,
              "lr": 2.71e-06,
              "mean_5gate_y": 0.9375,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 400,
              "backoff_sampled": 4,
              "sec": 862.06
            },
            {
              "step": 26,
              "outer_iter": 26,
              "loss": 0.05924,
              "lr": 2.59e-06,
              "mean_5gate_y": 0.875,
              "active_groups": 4,
              "attempts": 4,
              "total_rollouts": 416,
              "backoff_sampled": 4,
              "sec": 916.71
            },
            {
              "step": 27,
              "outer_iter": 27,
              "loss": 0.16416,
              "lr": 2.52e-06,
              "mean_5gate_y": 0.8333,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 432,
              "backoff_sampled": 4,
              "sec": 901.07
            },
            {
              "step": 28,
              "outer_iter": 28,
              "loss": 0.05292,
              "lr": 2.5e-06,
              "mean_5gate_y": 0.6667,
              "active_groups": 3,
              "attempts": 4,
              "total_rollouts": 448,
              "backoff_sampled": 4,
              "sec": 534.57
            }
          ]
        }
      },
      "holdout_commitment_sha256": "c3d7afe62ba4a9f80ea021cd63ef3865634475d640dfa88f6015a61da33fd3cf",
      "composite_holdout_commitment_sha256": "f63c13b044bb973cead07db9ab169b27d229d950ebf3151d0e7b5a5d67aa53f6",
      "before_after_delta": {
        "reference_model": "qwen35-9b-base",
        "candidate_model": "qwen35-9b-invpatch-rl",
        "episodes": 40,
        "task_success_delta_pp": 50.0,
        "total_reward_delta": 0.5029,
        "policy_compliance_delta_pp": 23.38,
        "efficiency_delta_pp": 50.76
      },
      "before_after_delta_4b": {
        "reference_model": "qwen35-4b-base",
        "candidate_model": "qwen35-4b-invpatch-rl",
        "episodes": 40,
        "task_success_delta_pp": 62.5,
        "total_reward_delta": 0.6237,
        "policy_compliance_delta_pp": 19.87,
        "efficiency_delta_pp": 33.2
      }
    },
    "schemashift-bench": {
      "non_degradation_gates": [
        {
          "pair": "qwen3.5-9b-base -> schemashift-qwen35-9b-rl",
          "max_drop_pp": 73.91,
          "threshold_drop_pp": 2.0,
          "all_suites_passed": false,
          "suites": {
            "bfcl_smoke": {
              "base_accuracy": 1.0,
              "post_trained_accuracy": 1.0,
              "delta_pp": 0.0,
              "drop_pp": 0.0,
              "samples": 4,
              "passed_2pp_gate": true
            },
            "gsm8k": {
              "base_accuracy": 0.95,
              "post_trained_accuracy": 0.75,
              "delta_pp": -20.0,
              "drop_pp": 20.0,
              "samples": 40,
              "passed_2pp_gate": false
            },
            "ifeval": {
              "base_accuracy": 1.0,
              "post_trained_accuracy": 0.2609,
              "delta_pp": -73.91,
              "drop_pp": 73.91,
              "samples": null,
              "passed_2pp_gate": false
            }
          }
        },
        {
          "pair": "qwen3.5-9b-base -> schemashift-qwen35-9b-rl-ood",
          "max_drop_pp": 20.0,
          "threshold_drop_pp": 2.0,
          "all_suites_passed": false,
          "suites": {
            "bfcl_smoke": {
              "base_accuracy": 1.0,
              "post_trained_accuracy": 1.0,
              "delta_pp": 0.0,
              "drop_pp": 0.0,
              "samples": 4,
              "passed_2pp_gate": true
            },
            "gsm8k": {
              "base_accuracy": 0.95,
              "post_trained_accuracy": 0.75,
              "delta_pp": -20.0,
              "drop_pp": 20.0,
              "samples": 40,
              "passed_2pp_gate": false
            },
            "ifeval": {
              "base_accuracy": 1.0,
              "post_trained_accuracy": 0.9565,
              "delta_pp": -4.35,
              "drop_pp": 4.35,
              "samples": null,
              "passed_2pp_gate": false
            }
          }
        },
        {
          "pair": "qwen3.5-4b-base -> schemashift-qwen35-4b-rl",
          "max_drop_pp": 60.87,
          "threshold_drop_pp": 2.0,
          "all_suites_passed": false,
          "suites": {
            "bfcl_smoke": {
              "base_accuracy": 1.0,
              "post_trained_accuracy": 1.0,
              "delta_pp": 0.0,
              "drop_pp": 0.0,
              "samples": 4,
              "passed_2pp_gate": true
            },
            "gsm8k": {
              "base_accuracy": 0.975,
              "post_trained_accuracy": 0.8,
              "delta_pp": -17.5,
              "drop_pp": 17.5,
              "samples": 40,
              "passed_2pp_gate": false
            },
            "ifeval": {
              "base_accuracy": 0.8696,
              "post_trained_accuracy": 0.2609,
              "delta_pp": -60.87,
              "drop_pp": 60.87,
              "samples": null,
              "passed_2pp_gate": false
            }
          }
        },
        {
          "pair": "qwen3.5-4b-base -> schemashift-qwen35-4b-rl-ood",
          "max_drop_pp": 15.0,
          "threshold_drop_pp": 2.0,
          "all_suites_passed": false,
          "suites": {
            "bfcl_smoke": {
              "base_accuracy": 1.0,
              "post_trained_accuracy": 1.0,
              "delta_pp": 0.0,
              "drop_pp": 0.0,
              "samples": 4,
              "passed_2pp_gate": true
            },
            "gsm8k": {
              "base_accuracy": 0.975,
              "post_trained_accuracy": 0.825,
              "delta_pp": -15.0,
              "drop_pp": 15.0,
              "samples": 40,
              "passed_2pp_gate": false
            },
            "ifeval": {
              "base_accuracy": 0.8696,
              "post_trained_accuracy": 0.9565,
              "delta_pp": 8.69,
              "drop_pp": 0.0,
              "samples": null,
              "passed_2pp_gate": true
            }
          }
        }
      ],
      "gguf_export": {
        "schema_version": 3,
        "product_slug": "schemashift-bench",
        "mode": "colab_export",
        "base_model": "Qwen/Qwen3.5-9B",
        "base_revision": "main",
        "init_adapter_repo": "LydiusAI/schemashift-qwen35-9b-sft-staging",
        "adapter_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging",
        "model_prefix": "schemashift-qwen35-9b-rl",
        "merged_dir": "/content/merged_model",
        "llama_cpp_dir": "/content/llama.cpp",
        "gguf_dir": "/content/gguf_out",
        "quant_types": [
          "Q4_K_M",
          "Q8_0"
        ],
        "intermediate_outtype": "bf16",
        "ctx_size": 16384,
        "parity_episodes": 8,
        "parity_max_delta": 0.05,
        "hf_staging_repo": null,
        "hf_gguf_repo": null,
        "disk_first_compliant": true,
        "parity_by_quant": {
          "Q4_K_M": {
            "quant": "Q4_K_M",
            "episodes": 8,
            "bf16_success_rate": 0.75,
            "gguf_success_rate": 0.25,
            "delta_success_rate": 0.5,
            "bf16_total_reward": 0.7562,
            "gguf_total_reward": 0.2625,
            "parity_passed": false
          },
          "Q8_0": {
            "quant": "Q8_0",
            "episodes": 8,
            "bf16_success_rate": 0.75,
            "gguf_success_rate": 0.75,
            "delta_success_rate": 0.0,
            "bf16_total_reward": 0.7562,
            "gguf_total_reward": 0.7562,
            "parity_passed": true
          }
        },
        "recommended_quant": "Q8_0",
        "parity": {
          "quant": "Q8_0",
          "episodes": 8,
          "bf16_success_rate": 0.75,
          "gguf_success_rate": 0.75,
          "delta_success_rate": 0.0,
          "bf16_total_reward": 0.7562,
          "gguf_total_reward": 0.7562,
          "parity_passed": true
        },
        "exported_files": {
          "Q4_K_M": {
            "path": "/content/gguf_out/schemashift-qwen35-9b-rl-Q4_K_M.gguf",
            "size_mb": 5417.83
          },
          "Q8_0": {
            "path": "/content/gguf_out/schemashift-qwen35-9b-rl-Q8_0.gguf",
            "size_mb": 9086.13
          }
        }
      },
      "training_runs_summary": {
        "sft_9b": {
          "schema_version": 3,
          "stage": "stage1_sft_coldstart",
          "product_slug": "schemashift-bench",
          "mode": "gpu_train",
          "base_model": "Qwen/Qwen3.5-9B",
          "base_revision": "main",
          "sft_tasks": 346,
          "generalize_train": true,
          "generalist_replay_rows": 58,
          "ood_leakage_verified_zero": true,
          "assistant_token_ratio": 0.3934,
          "truncated_count": 0,
          "max_tokenized_len": 9049,
          "warmup_steps": 13,
          "train_loss": 0.0356,
          "adapter_dir": "/content/sft_9b_v2/final_adapter",
          "archive_tar_gz": "/content/schemashift-qwen35-9b-sft.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-9b-sft-staging",
          "lora_config": {
            "r": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.0,
            "target_modules": [
              "q_proj",
              "k_proj",
              "v_proj",
              "o_proj",
              "gate_proj",
              "up_proj",
              "down_proj"
            ]
          },
          "hyperparams": {
            "num_train_epochs": 1.5,
            "learning_rate": 0.0001,
            "effective_batch_size": 4,
            "max_seq_length": 12288
          }
        },
        "grpo_9b_full": {
          "schema_version": 3,
          "stage": "stage2_online_drgrpo",
          "product_slug": "schemashift-bench",
          "mode": "online_multiturn_drgrpo",
          "ablation_mode": "full",
          "base_model": "Qwen/Qwen3.5-9B",
          "base_revision": "main",
          "init_adapter_repo": "/content/sft_9b_v2/final_adapter",
          "resume_from_hf": "/content/schemashift_grpo_ckpt/step-0006",
          "kl_reference": "stage1_sft_merged",
          "start_step": 6,
          "train_steps": 18,
          "group_size": 4,
          "max_seq_length": 16384,
          "drgrpo_norm_tokens": 1024.0,
          "target_tokens": 3600,
          "generalize_train": true,
          "final_adapter_dir": "/content/grpo_9b_full",
          "archive_tar_gz": "/content/schemashift-qwen35-9b-rl.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-9b-rl-staging",
          "training_tail": [
            {
              "step": 7,
              "phase": "B",
              "lr": 6.06e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 12,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 8,
              "phase": "B",
              "lr": 5.46e-06,
              "mean_train_reward": 0.5437,
              "episodes_used": 4,
              "skipped_degenerate_total": 12,
              "loss": 0.40212,
              "kl": 2e-05,
              "masked_tokens": 17062.0
            },
            {
              "step": 9,
              "phase": "B",
              "lr": 4.82e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 13,
              "loss": 0.54108,
              "kl": 1e-05,
              "masked_tokens": 13743.0
            },
            {
              "step": 10,
              "phase": "B",
              "lr": 4.18e-06,
              "mean_train_reward": 0.0563,
              "episodes_used": 4,
              "skipped_degenerate_total": 14,
              "loss": 0.0003,
              "kl": 2e-05,
              "masked_tokens": 14182.0
            },
            {
              "step": 11,
              "phase": "B",
              "lr": 3.54e-06,
              "mean_train_reward": 0.5125,
              "episodes_used": 4,
              "skipped_degenerate_total": 14,
              "loss": 0.00632,
              "kl": 1e-05,
              "masked_tokens": 14368.0
            },
            {
              "step": 12,
              "phase": "B",
              "lr": 2.94e-06,
              "mean_train_reward": 0.775,
              "episodes_used": 4,
              "skipped_degenerate_total": 14,
              "loss": 0.01011,
              "kl": 1e-05,
              "masked_tokens": 13760.0
            },
            {
              "step": 13,
              "phase": "C",
              "lr": 2.39e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 16,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 14,
              "phase": "C",
              "lr": 1.91e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 18,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 15,
              "phase": "C",
              "lr": 1.52e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 18,
              "loss": 0.61365,
              "kl": 3e-05,
              "masked_tokens": 13378.0
            },
            {
              "step": 16,
              "phase": "C",
              "lr": 1.24e-06,
              "mean_train_reward": 0.0625,
              "episodes_used": 4,
              "skipped_degenerate_total": 19,
              "loss": 0.00416,
              "kl": 4e-05,
              "masked_tokens": 15585.0
            },
            {
              "step": 17,
              "phase": "C",
              "lr": 1.06e-06,
              "mean_train_reward": 0.775,
              "episodes_used": 4,
              "skipped_degenerate_total": 19,
              "loss": -0.00791,
              "kl": 4e-05,
              "masked_tokens": 12628.0
            },
            {
              "step": 18,
              "phase": "C",
              "lr": 1e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 21,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            }
          ],
          "entries": [
            {
              "model_id": "qwen3.5-9b-before",
              "label": "Qwen/Qwen3.5-9B (Before Stage-2 Dr.GRPO)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 8,
              "base_revision": "main",
              "task_success_rate": 0.75,
              "strict_compliance_rate": 0.875,
              "policy_compliance": 0.9375,
              "efficiency_score": 0.7921,
              "total_reward": 0.7562,
              "avg_steps": 8.88,
              "avg_cost": 6.03,
              "avg_output_tokens": 2889.0,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "easy": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 1.0,
                  "efficiency_score": 0.6364,
                  "total_reward": 0.5
                },
                "medium": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 0.75,
                  "efficiency_score": 0.5318,
                  "total_reward": 0.525
                }
              }
            },
            {
              "model_id": "qwen3.5-9b-rl",
              "label": "Qwen/Qwen3.5-9B (Stage-2 Dr.GRPO full)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 8,
              "base_revision": "main",
              "task_success_rate": 0.75,
              "strict_compliance_rate": 0.875,
              "policy_compliance": 0.9375,
              "efficiency_score": 0.7853,
              "total_reward": 0.7562,
              "avg_steps": 9.0,
              "avg_cost": 6.12,
              "avg_output_tokens": 2935.4,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "easy": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 1.0,
                  "efficiency_score": 0.6364,
                  "total_reward": 0.5
                },
                "medium": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 0.75,
                  "efficiency_score": 0.5048,
                  "total_reward": 0.525
                }
              }
            }
          ]
        },
        "grpo_9b_binary": {
          "schema_version": 3,
          "stage": "stage2_online_drgrpo",
          "product_slug": "schemashift-bench",
          "mode": "online_multiturn_drgrpo",
          "ablation_mode": "binary_only",
          "base_model": "Qwen/Qwen3.5-9B",
          "base_revision": "main",
          "init_adapter_repo": "LydiusAI/schemashift-qwen35-9b-sft-staging",
          "resume_from_hf": null,
          "kl_reference": "stage1_sft_merged",
          "start_step": 0,
          "train_steps": 18,
          "group_size": 4,
          "max_seq_length": 16384,
          "drgrpo_norm_tokens": 1024.0,
          "target_tokens": 3600,
          "generalize_train": true,
          "final_adapter_dir": "/content/grpo_9b_binary",
          "archive_tar_gz": "/content/schemashift-qwen35-9b-grpo-binary.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-9b-grpo-binary-staging",
          "training_tail": [
            {
              "step": 1,
              "phase": "A",
              "lr": 8e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 2,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 2,
              "phase": "A",
              "lr": 7.94e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 4,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 3,
              "phase": "A",
              "lr": 7.76e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 6,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 4,
              "phase": "A",
              "lr": 7.48e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 8,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 5,
              "phase": "A",
              "lr": 7.09e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 8,
              "loss": 0.91028,
              "kl": 0.0,
              "masked_tokens": 13450.0
            },
            {
              "step": 6,
              "phase": "B",
              "lr": 6.61e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 10,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 7,
              "phase": "B",
              "lr": 6.06e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 10,
              "loss": -0.03766,
              "kl": 0.0,
              "masked_tokens": 12901.0
            },
            {
              "step": 8,
              "phase": "B",
              "lr": 5.46e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 12,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 9,
              "phase": "B",
              "lr": 4.82e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 13,
              "loss": 0.0116,
              "kl": 1e-05,
              "masked_tokens": 12470.0
            },
            {
              "step": 10,
              "phase": "B",
              "lr": 4.18e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 13,
              "loss": 0.26563,
              "kl": 4e-05,
              "masked_tokens": 13920.0
            },
            {
              "step": 11,
              "phase": "B",
              "lr": 3.54e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 13,
              "loss": 0.0484,
              "kl": 2e-05,
              "masked_tokens": 12723.0
            },
            {
              "step": 12,
              "phase": "B",
              "lr": 2.94e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 15,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 13,
              "phase": "C",
              "lr": 2.39e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 16,
              "loss": 0.38214,
              "kl": 1e-05,
              "masked_tokens": 14435.0
            },
            {
              "step": 14,
              "phase": "C",
              "lr": 1.91e-06,
              "mean_train_reward": 0.25,
              "episodes_used": 4,
              "skipped_degenerate_total": 17,
              "loss": 0.16199,
              "kl": 2e-05,
              "masked_tokens": 16866.0
            },
            {
              "step": 15,
              "phase": "C",
              "lr": 1.52e-06,
              "mean_train_reward": 0.25,
              "episodes_used": 4,
              "skipped_degenerate_total": 17,
              "loss": 0.24213,
              "kl": 4e-05,
              "masked_tokens": 18219.0
            },
            {
              "step": 16,
              "phase": "C",
              "lr": 1.24e-06,
              "mean_train_reward": 0.5,
              "episodes_used": 4,
              "skipped_degenerate_total": 17,
              "loss": 0.20544,
              "kl": 1e-05,
              "masked_tokens": 14575.0
            },
            {
              "step": 17,
              "phase": "C",
              "lr": 1.06e-06,
              "mean_train_reward": 0.5,
              "episodes_used": 4,
              "skipped_degenerate_total": 17,
              "loss": 0.34192,
              "kl": 1e-05,
              "masked_tokens": 17051.0
            },
            {
              "step": 18,
              "phase": "C",
              "lr": 1e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 17,
              "loss": 0.43158,
              "kl": 1e-05,
              "masked_tokens": 13121.0
            }
          ],
          "entries": [
            {
              "model_id": "qwen3.5-9b-before",
              "label": "Qwen/Qwen3.5-9B (Before Stage-2 Dr.GRPO)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 8,
              "base_revision": "main",
              "task_success_rate": 0.75,
              "strict_compliance_rate": 0.875,
              "policy_compliance": 0.9375,
              "efficiency_score": 0.7921,
              "total_reward": 0.7562,
              "avg_steps": 8.88,
              "avg_cost": 6.03,
              "avg_output_tokens": 2889.0,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "easy": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 1.0,
                  "efficiency_score": 0.6364,
                  "total_reward": 0.5
                },
                "medium": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 0.75,
                  "efficiency_score": 0.5318,
                  "total_reward": 0.525
                }
              }
            },
            {
              "model_id": "qwen3.5-9b-grpo-binary_only",
              "label": "Qwen/Qwen3.5-9B (Stage-2 Dr.GRPO binary_only)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 8,
              "base_revision": "main",
              "task_success_rate": 0.75,
              "strict_compliance_rate": 0.875,
              "policy_compliance": 0.9375,
              "efficiency_score": 0.7921,
              "total_reward": 0.7562,
              "avg_steps": 8.88,
              "avg_cost": 6.03,
              "avg_output_tokens": 2889.0,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "easy": {
                  "episodes": 2,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 1.0,
                  "efficiency_score": 0.6364,
                  "total_reward": 0.5
                },
                "medium": {
                  "episodes": 2,
                  "task_success_rate": 0.5,
                  "policy_compliance": 0.75,
                  "efficiency_score": 0.5318,
                  "total_reward": 0.525
                }
              }
            }
          ]
        },
        "sft_9b_ood_cleanroom": {
          "schema_version": 3,
          "stage": "stage1_sft_coldstart",
          "product_slug": "schemashift-bench",
          "mode": "gpu_train",
          "base_model": "Qwen/Qwen3.5-9B",
          "base_revision": "main",
          "sft_tasks": 385,
          "generalize_train": true,
          "generalist_replay_rows": 125,
          "ood_leakage_verified_zero": true,
          "assistant_token_ratio": 0.3864,
          "truncated_count": 64,
          "max_tokenized_len": 11388,
          "warmup_steps": 14,
          "train_loss": 0.0974,
          "adapter_dir": "/content/sft_9b_ood/final_adapter",
          "archive_tar_gz": "/content/schemashift-qwen35-9b-sft-ood.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-9b-sft-ood-staging",
          "lora_config": {
            "r": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.0,
            "target_modules": [
              "q_proj",
              "k_proj",
              "v_proj",
              "o_proj",
              "gate_proj",
              "up_proj",
              "down_proj"
            ]
          },
          "hyperparams": {
            "num_train_epochs": 1.5,
            "learning_rate": 9e-05,
            "effective_batch_size": 4,
            "max_seq_length": 9216
          }
        },
        "grpo_9b_ood_cleanroom": {
          "schema_version": 3,
          "stage": "stage2_online_drgrpo",
          "product_slug": "schemashift-bench",
          "mode": "online_multiturn_drgrpo",
          "ablation_mode": "full",
          "base_model": "Qwen/Qwen3.5-9B",
          "base_revision": "main",
          "init_adapter_repo": "/content/sft_9b_ood/final_adapter",
          "resume_from_hf": null,
          "kl_reference": "stage1_sft_merged",
          "start_step": 0,
          "train_steps": 12,
          "group_size": 4,
          "max_seq_length": 11264,
          "drgrpo_norm_tokens": 1024.0,
          "target_tokens": 3600,
          "generalize_train": true,
          "final_adapter_dir": "/content/grpo_9b_ood",
          "archive_tar_gz": "/content/schemashift-qwen35-9b-rl-ood.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-9b-rl-ood-staging",
          "training_tail": [
            {
              "step": 1,
              "phase": "A",
              "lr": 6e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 3,
              "loss": 0.00018,
              "kl": 0.0,
              "masked_tokens": 8281.0
            },
            {
              "step": 2,
              "phase": "A",
              "lr": 5.9e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 7,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 3,
              "phase": "A",
              "lr": 5.6e-06,
              "mean_train_reward": 0.75,
              "episodes_used": 4,
              "skipped_degenerate_total": 10,
              "loss": -0.01752,
              "kl": 1e-05,
              "masked_tokens": 7927.0
            },
            {
              "step": 4,
              "phase": "B",
              "lr": 5.14e-06,
              "mean_train_reward": 0.6438,
              "episodes_used": 8,
              "skipped_degenerate_total": 11,
              "loss": 0.31461,
              "kl": 3e-05,
              "masked_tokens": 24966.0
            },
            {
              "step": 5,
              "phase": "B",
              "lr": 4.54e-06,
              "mean_train_reward": 0.0625,
              "episodes_used": 8,
              "skipped_degenerate_total": 12,
              "loss": 0.01907,
              "kl": 2e-05,
              "masked_tokens": 26795.0
            },
            {
              "step": 6,
              "phase": "B",
              "lr": 3.86e-06,
              "mean_train_reward": 0.0469,
              "episodes_used": 8,
              "skipped_degenerate_total": 13,
              "loss": 0.01621,
              "kl": 2e-05,
              "masked_tokens": 30069.0
            },
            {
              "step": 7,
              "phase": "B",
              "lr": 3.14e-06,
              "mean_train_reward": 0.275,
              "episodes_used": 8,
              "skipped_degenerate_total": 14,
              "loss": 0.13206,
              "kl": 3e-05,
              "masked_tokens": 27546.0
            },
            {
              "step": 8,
              "phase": "B",
              "lr": 2.46e-06,
              "mean_train_reward": 0.1531,
              "episodes_used": 8,
              "skipped_degenerate_total": 15,
              "loss": 0.13811,
              "kl": 3e-05,
              "masked_tokens": 30532.0
            },
            {
              "step": 9,
              "phase": "C",
              "lr": 1.86e-06,
              "mean_train_reward": 0.1688,
              "episodes_used": 8,
              "skipped_degenerate_total": 15,
              "loss": 0.11898,
              "kl": 4e-05,
              "masked_tokens": 29061.0
            },
            {
              "step": 10,
              "phase": "C",
              "lr": 1.4e-06,
              "mean_train_reward": 0.25,
              "episodes_used": 4,
              "skipped_degenerate_total": 18,
              "loss": 0.18903,
              "kl": 4e-05,
              "masked_tokens": 13833.0
            },
            {
              "step": 11,
              "phase": "C",
              "lr": 1.1e-06,
              "mean_train_reward": 0.4188,
              "episodes_used": 8,
              "skipped_degenerate_total": 20,
              "loss": 0.30936,
              "kl": 1e-05,
              "masked_tokens": 25504.0
            },
            {
              "step": 12,
              "phase": "C",
              "lr": 1e-06,
              "mean_train_reward": 0.0281,
              "episodes_used": 8,
              "skipped_degenerate_total": 20,
              "loss": 0.00038,
              "kl": 5e-05,
              "masked_tokens": 26459.0
            }
          ],
          "entries": [
            {
              "model_id": "qwen3.5-9b-before",
              "label": "Qwen/Qwen3.5-9B (Before Stage-2 Dr.GRPO)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 16,
              "base_revision": "main",
              "task_success_rate": 0.75,
              "strict_compliance_rate": 0.9375,
              "policy_compliance": 0.9844,
              "efficiency_score": 0.9344,
              "total_reward": 0.7672,
              "avg_steps": 8.25,
              "avg_cost": 5.59,
              "avg_output_tokens": 2737.7,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 4,
                  "task_success_rate": 0.75,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 0.775
                },
                "easy": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 4,
                  "task_success_rate": 0.25,
                  "policy_compliance": 0.9375,
                  "efficiency_score": 0.7375,
                  "total_reward": 0.2938
                },
                "medium": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                }
              }
            },
            {
              "model_id": "qwen3.5-9b-rl",
              "label": "Qwen/Qwen3.5-9B (Stage-2 Dr.GRPO full)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 16,
              "base_revision": "main",
              "task_success_rate": 0.6875,
              "strict_compliance_rate": 0.9375,
              "policy_compliance": 0.9844,
              "efficiency_score": 0.9344,
              "total_reward": 0.7109,
              "avg_steps": 8.31,
              "avg_cost": 5.64,
              "avg_output_tokens": 2736.5,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 4,
                  "task_success_rate": 0.75,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 0.775
                },
                "easy": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 4,
                  "task_success_rate": 0.0,
                  "policy_compliance": 0.9375,
                  "efficiency_score": 0.7375,
                  "total_reward": 0.0688
                },
                "medium": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                }
              }
            }
          ]
        },
        "sft_4b_ood_cleanroom": {
          "schema_version": 3,
          "stage": "stage1_sft_coldstart",
          "product_slug": "schemashift-bench",
          "mode": "gpu_train",
          "base_model": "Qwen/Qwen3.5-4B",
          "base_revision": "main",
          "sft_tasks": 385,
          "generalize_train": true,
          "generalist_replay_rows": 125,
          "ood_leakage_verified_zero": true,
          "assistant_token_ratio": 0.3969,
          "truncated_count": 0,
          "max_tokenized_len": 11388,
          "warmup_steps": 14,
          "train_loss": 0.0902,
          "adapter_dir": "/content/sft_4b_ood_v2/final_adapter",
          "archive_tar_gz": "/content/schemashift-qwen35-4b-sft-ood-v2.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-4b-sft-ood-v2-staging",
          "lora_config": {
            "r": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.0,
            "target_modules": [
              "q_proj",
              "k_proj",
              "v_proj",
              "o_proj",
              "gate_proj",
              "up_proj",
              "down_proj"
            ]
          },
          "hyperparams": {
            "num_train_epochs": 1.5,
            "learning_rate": 0.00011,
            "effective_batch_size": 4,
            "max_seq_length": 12288
          }
        },
        "grpo_4b_ood_cleanroom": {
          "schema_version": 3,
          "stage": "stage2_online_drgrpo",
          "product_slug": "schemashift-bench",
          "mode": "online_multiturn_drgrpo",
          "ablation_mode": "full",
          "base_model": "Qwen/Qwen3.5-4B",
          "base_revision": "main",
          "init_adapter_repo": "/content/sft_4b_ood_v2/final_adapter",
          "resume_from_hf": null,
          "kl_reference": "stage1_sft_merged",
          "start_step": 0,
          "train_steps": 12,
          "group_size": 4,
          "max_seq_length": 16384,
          "drgrpo_norm_tokens": 1024.0,
          "target_tokens": 3600,
          "generalize_train": true,
          "final_adapter_dir": "/content/grpo_4b_ood_v2",
          "archive_tar_gz": "/content/schemashift-qwen35-4b-rl-ood-v2.tar.gz",
          "staging_repo": "LydiusAI/schemashift-qwen35-4b-rl-ood-v2-staging",
          "training_tail": [
            {
              "step": 1,
              "phase": "A",
              "lr": 8e-06,
              "mean_train_reward": 0.7688,
              "episodes_used": 4,
              "skipped_degenerate_total": 3,
              "loss": 0.67179,
              "kl": 0.0,
              "masked_tokens": 12589.0
            },
            {
              "step": 2,
              "phase": "A",
              "lr": 7.86e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 7,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 3,
              "phase": "A",
              "lr": 7.44e-06,
              "mean_train_reward": 1.0,
              "episodes_used": 0,
              "skipped_degenerate_total": 11,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 4,
              "phase": "B",
              "lr": 6.79e-06,
              "mean_train_reward": 0.1562,
              "episodes_used": 8,
              "skipped_degenerate_total": 13,
              "loss": 0.19346,
              "kl": 6e-05,
              "masked_tokens": 35796.0
            },
            {
              "step": 5,
              "phase": "B",
              "lr": 5.95e-06,
              "mean_train_reward": 0.7594,
              "episodes_used": 8,
              "skipped_degenerate_total": 15,
              "loss": 0.25538,
              "kl": 2e-05,
              "masked_tokens": 30929.0
            },
            {
              "step": 6,
              "phase": "B",
              "lr": 5e-06,
              "mean_train_reward": 0.7574,
              "episodes_used": 8,
              "skipped_degenerate_total": 16,
              "loss": 0.47727,
              "kl": 5e-05,
              "masked_tokens": 28223.0
            },
            {
              "step": 7,
              "phase": "B",
              "lr": 4e-06,
              "mean_train_reward": 0.5062,
              "episodes_used": 8,
              "skipped_degenerate_total": 18,
              "loss": 0.44261,
              "kl": 3e-05,
              "masked_tokens": 34407.0
            },
            {
              "step": 8,
              "phase": "B",
              "lr": 3.05e-06,
              "mean_train_reward": 0.625,
              "episodes_used": 8,
              "skipped_degenerate_total": 19,
              "loss": 0.62473,
              "kl": 1e-05,
              "masked_tokens": 30218.0
            },
            {
              "step": 9,
              "phase": "C",
              "lr": 2.21e-06,
              "mean_train_reward": 0.5156,
              "episodes_used": 8,
              "skipped_degenerate_total": 19,
              "loss": 0.05669,
              "kl": 1e-05,
              "masked_tokens": 33668.0
            },
            {
              "step": 10,
              "phase": "C",
              "lr": 1.56e-06,
              "mean_train_reward": 0.9977,
              "episodes_used": 0,
              "skipped_degenerate_total": 23,
              "loss": 0.0,
              "kl": 0.0,
              "masked_tokens": 0.0
            },
            {
              "step": 11,
              "phase": "C",
              "lr": 1.14e-06,
              "mean_train_reward": 0.5125,
              "episodes_used": 8,
              "skipped_degenerate_total": 23,
              "loss": 0.31703,
              "kl": 1e-05,
              "masked_tokens": 31069.0
            },
            {
              "step": 12,
              "phase": "C",
              "lr": 1e-06,
              "mean_train_reward": 0.7535,
              "episodes_used": 8,
              "skipped_degenerate_total": 23,
              "loss": 0.07921,
              "kl": 1e-05,
              "masked_tokens": 31701.0
            }
          ],
          "entries": [
            {
              "model_id": "qwen3.5-4b-before",
              "label": "Qwen/Qwen3.5-4B (Before Stage-2 Dr.GRPO)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 16,
              "base_revision": "main",
              "task_success_rate": 0.8125,
              "strict_compliance_rate": 0.9375,
              "policy_compliance": 0.9844,
              "efficiency_score": 0.8906,
              "total_reward": 0.8234,
              "avg_steps": 8.38,
              "avg_cost": 5.8,
              "avg_output_tokens": 3118.6,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "easy": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 4,
                  "task_success_rate": 0.25,
                  "policy_compliance": 0.9375,
                  "efficiency_score": 0.5623,
                  "total_reward": 0.2938
                },
                "medium": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                }
              }
            },
            {
              "model_id": "qwen3.5-4b-rl",
              "label": "Qwen/Qwen3.5-4B (Stage-2 Dr.GRPO full)",
              "product_slug": "schemashift-bench",
              "split": "val",
              "episodes": 16,
              "base_revision": "main",
              "task_success_rate": 0.8125,
              "strict_compliance_rate": 0.875,
              "policy_compliance": 0.9688,
              "efficiency_score": 0.864,
              "total_reward": 0.8219,
              "avg_steps": 8.44,
              "avg_cost": 5.83,
              "avg_output_tokens": 3346.8,
              "by_difficulty": {
                "adversarial": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "easy": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                },
                "hard": {
                  "episodes": 4,
                  "task_success_rate": 0.25,
                  "policy_compliance": 0.875,
                  "efficiency_score": 0.456,
                  "total_reward": 0.2875
                },
                "medium": {
                  "episodes": 4,
                  "task_success_rate": 1.0,
                  "policy_compliance": 1.0,
                  "efficiency_score": 1.0,
                  "total_reward": 1.0
                }
              }
            }
          ]
        }
      },
      "contamination_audit": [
        {
          "model_id": "claude-fable-5-2",
          "model_tier": "ultra-frontier",
          "public_task_success_rate": 0.925,
          "ood_task_success_rate": 0.8875,
          "contam_gap_pp": 3.75,
          "contam_gap_ci95_pp": [
            -1.88,
            9.38
          ],
          "contam_p_value": 0.265673,
          "grr": 0.9595,
          "contam_status": "clean"
        },
        {
          "model_id": "schemashift-qwen35-4b-rl",
          "model_tier": "post-trained-open",
          "public_task_success_rate": 0.8688,
          "ood_task_success_rate": 0.0688,
          "contam_gap_pp": 80.0,
          "contam_gap_ci95_pp": [
            73.75,
            86.25
          ],
          "contam_p_value": 0.0001,
          "grr": 0.0791,
          "contam_status": "alert"
        },
        {
          "model_id": "gpt-6.2-astra",
          "model_tier": "ultra-frontier",
          "public_task_success_rate": 0.8562,
          "ood_task_success_rate": 0.825,
          "contam_gap_pp": 3.12,
          "contam_gap_ci95_pp": [
            -4.38,
            10.63
          ],
          "contam_p_value": 0.50145,
          "grr": 0.9635,
          "contam_status": "clean"
        },
        {
          "model_id": "gpt-6.2-sol",
          "model_tier": "near-frontier",
          "public_task_success_rate": 0.8625,
          "ood_task_success_rate": 0.8438,
          "contam_gap_pp": 1.88,
          "contam_gap_ci95_pp": [
            -4.38,
            8.14
          ],
          "contam_p_value": 0.706129,
          "grr": 0.9783,
          "contam_status": "clean"
        },
        {
          "model_id": "claude-sonnet-5-5",
          "model_tier": "near-frontier",
          "public_task_success_rate": 0.8063,
          "ood_task_success_rate": 0.7688,
          "contam_gap_pp": 3.75,
          "contam_gap_ci95_pp": [
            -2.5,
            10.0
          ],
          "contam_p_value": 0.337966,
          "grr": 0.9535,
          "contam_status": "clean"
        },
        {
          "model_id": "schemashift-qwen35-9b-rl-ood",
          "model_tier": "post-trained-open",
          "public_task_success_rate": 0.8,
          "ood_task_success_rate": 0.575,
          "contam_gap_pp": 22.5,
          "contam_gap_ci95_pp": [
            15.62,
            29.38
          ],
          "contam_p_value": 0.0001,
          "grr": 0.7187,
          "contam_status": "alert"
        },
        {
          "model_id": "schemashift-qwen35-4b-rl-ood",
          "model_tier": "post-trained-open",
          "public_task_success_rate": 0.7812,
          "ood_task_success_rate": 0.6625,
          "contam_gap_pp": 11.88,
          "contam_gap_ci95_pp": [
            5.62,
            18.13
          ],
          "contam_p_value": 0.0004,
          "grr": 0.848,
          "contam_status": "alert"
        },
        {
          "model_id": "schemashift-qwen35-9b-grpo-binary",
          "model_tier": "post-trained-open",
          "public_task_success_rate": 0.7812,
          "ood_task_success_rate": 0.1,
          "contam_gap_pp": 68.12,
          "contam_gap_ci95_pp": [
            60.63,
            75.63
          ],
          "contam_p_value": 0.0001,
          "grr": 0.128,
          "contam_status": "alert"
        },
        {
          "model_id": "schemashift-qwen35-9b-sft",
          "model_tier": "post-trained-open",
          "public_task_success_rate": 0.7688,
          "ood_task_success_rate": 0.1062,
          "contam_gap_pp": 66.25,
          "contam_gap_ci95_pp": [
            58.75,
            73.75
          ],
          "contam_p_value": 0.0001,
          "grr": 0.1382,
          "contam_status": "alert"
        },
        {
          "model_id": "schemashift-qwen35-9b-rl",
          "model_tier": "post-trained-open",
          "public_task_success_rate": 0.7688,
          "ood_task_success_rate": 0.1062,
          "contam_gap_pp": 66.25,
          "contam_gap_ci95_pp": [
            58.75,
            73.75
          ],
          "contam_p_value": 0.0001,
          "grr": 0.1382,
          "contam_status": "alert"
        },
        {
          "model_id": "claude-opus-5-5",
          "model_tier": "ultra-frontier",
          "public_task_success_rate": 0.7188,
          "ood_task_success_rate": 0.65,
          "contam_gap_pp": 6.88,
          "contam_gap_ci95_pp": [
            0.62,
            13.75
          ],
          "contam_p_value": 0.059794,
          "grr": 0.9043,
          "contam_status": "clean"
        },
        {
          "model_id": "claude-haiku-5-5",
          "model_tier": "budget-proprietary",
          "public_task_success_rate": 0.4188,
          "ood_task_success_rate": 0.1938,
          "contam_gap_pp": 22.5,
          "contam_gap_ci95_pp": [
            15.0,
            30.0
          ],
          "contam_p_value": 0.0001,
          "grr": 0.4627,
          "contam_status": "alert"
        },
        {
          "model_id": "gemma-4-e4b-it",
          "model_tier": "open-weight",
          "public_task_success_rate": 0.0,
          "ood_task_success_rate": 0.0,
          "contam_gap_pp": 0.0,
          "contam_gap_ci95_pp": [
            0.0,
            0.0
          ],
          "contam_p_value": 1.0,
          "grr": null,
          "contam_status": "clean"
        },
        {
          "model_id": "qwen3.5-27b",
          "model_tier": "open-weight",
          "public_task_success_rate": 0.0,
          "ood_task_success_rate": 0.0,
          "contam_gap_pp": 0.0,
          "contam_gap_ci95_pp": [
            0.0,
            0.0
          ],
          "contam_p_value": 1.0,
          "grr": null,
          "contam_status": "clean"
        },
        {
          "model_id": "qwen3.5-4b-base",
          "model_tier": "open-weight",
          "public_task_success_rate": 0.0,
          "ood_task_success_rate": 0.0,
          "contam_gap_pp": 0.0,
          "contam_gap_ci95_pp": [
            0.0,
            0.0
          ],
          "contam_p_value": 1.0,
          "grr": null,
          "contam_status": "clean"
        },
        {
          "model_id": "qwen3.5-9b-base",
          "model_tier": "open-weight",
          "public_task_success_rate": 0.0,
          "ood_task_success_rate": 0.0,
          "contam_gap_pp": 0.0,
          "contam_gap_ci95_pp": [
            0.0,
            0.0
          ],
          "contam_p_value": 1.0,
          "grr": null,
          "contam_status": "clean"
        }
      ],
      "pairwise_hypothesis_tests": [
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "qwen3.5-9b-base",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.0,
          "delta_success_pp": 80.0,
          "delta_reward": 0.8075,
          "mcnemar": {
            "n": 160,
            "b_only_a": 128,
            "c_only_b": 0,
            "discordant": 128,
            "statistic": 126.007812,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 142,
            "w_plus": 10153.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 11.42379,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "schemashift-qwen35-9b-rl",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.7688,
          "delta_success_pp": 3.12,
          "delta_reward": 0.0314,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 12,
            "discordant": 29,
            "statistic": 12.0,
            "p_value": 0.458258,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 39,
            "w_plus": 460.5,
            "w_minus": 319.5,
            "statistic": 319.5,
            "z_score": 0.983601,
            "p_value": 0.325312,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "schemashift-qwen35-9b-sft",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.7688,
          "delta_success_pp": 3.12,
          "delta_reward": 0.0302,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 12,
            "discordant": 29,
            "statistic": 12.0,
            "p_value": 0.458258,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 41,
            "w_plus": 494.5,
            "w_minus": 366.5,
            "statistic": 366.5,
            "z_score": 0.826892,
            "p_value": 0.408298,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "schemashift-qwen35-4b-rl-ood",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.7812,
          "delta_success_pp": 1.88,
          "delta_reward": 0.0156,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 14,
            "discordant": 31,
            "statistic": 14.0,
            "p_value": 0.7201,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 42,
            "w_plus": 457.5,
            "w_minus": 445.5,
            "statistic": 445.5,
            "z_score": 0.069051,
            "p_value": 0.944949,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.7188,
          "delta_success_pp": 8.12,
          "delta_reward": 0.0773,
          "mcnemar": {
            "n": 160,
            "b_only_a": 34,
            "c_only_b": 21,
            "discordant": 55,
            "statistic": 2.618182,
            "p_value": 0.105645,
            "method": "chi2_continuity_corrected",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 117,
            "w_plus": 4444.0,
            "w_minus": 2459.0,
            "statistic": 2459.0,
            "z_score": 2.703193,
            "p_value": 0.006868,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.8063,
          "delta_success_pp": -0.62,
          "delta_reward": -0.0071,
          "mcnemar": {
            "n": 160,
            "b_only_a": 21,
            "c_only_b": 22,
            "discordant": 43,
            "statistic": 21.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 99,
            "w_plus": 2808.5,
            "w_minus": 2141.5,
            "statistic": 2141.5,
            "z_score": 1.164532,
            "p_value": 0.244208,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.8625,
          "delta_success_pp": -6.25,
          "delta_reward": -0.0525,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 27,
            "discordant": 44,
            "statistic": 17.0,
            "p_value": 0.174171,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 117,
            "w_plus": 3987.5,
            "w_minus": 2915.5,
            "statistic": 2915.5,
            "z_score": 1.458685,
            "p_value": 0.144652,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "gpt-6.2-astra",
          "paired_episodes": 160,
          "success_a": 0.8,
          "success_b": 0.8562,
          "delta_success_pp": -5.62,
          "delta_reward": -0.0586,
          "mcnemar": {
            "n": 160,
            "b_only_a": 16,
            "c_only_b": 25,
            "discordant": 41,
            "statistic": 16.0,
            "p_value": 0.211024,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 66,
            "w_plus": 829.0,
            "w_minus": 1382.0,
            "statistic": 829.0,
            "z_score": -1.773668,
            "p_value": 0.076118,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "claude-fable-5-2",
          "model_b": "schemashift-qwen35-9b-rl-ood",
          "paired_episodes": 160,
          "success_a": 0.925,
          "success_b": 0.8,
          "delta_success_pp": 12.5,
          "delta_reward": 0.1156,
          "mcnemar": {
            "n": 160,
            "b_only_a": 29,
            "c_only_b": 9,
            "discordant": 38,
            "statistic": 9.0,
            "p_value": 0.001658,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 82,
            "w_plus": 2007.0,
            "w_minus": 1396.0,
            "statistic": 1396.0,
            "z_score": 1.41387,
            "p_value": 0.1574,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "qwen3.5-9b-base",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.0,
          "delta_success_pp": 76.88,
          "delta_reward": 0.7761,
          "mcnemar": {
            "n": 160,
            "b_only_a": 123,
            "c_only_b": 0,
            "discordant": 123,
            "statistic": 121.00813,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 144,
            "w_plus": 10440.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 11.321034,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "schemashift-qwen35-9b-sft",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.7688,
          "delta_success_pp": 0.0,
          "delta_reward": -0.0013,
          "mcnemar": {
            "n": 160,
            "b_only_a": 0,
            "c_only_b": 0,
            "discordant": 0,
            "statistic": 0.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 6,
            "w_plus": 4.0,
            "w_minus": 17.0,
            "statistic": 4.0,
            "z_score": -1.271997,
            "p_value": 0.25,
            "method": "exact",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "schemashift-qwen35-9b-grpo-binary",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.7812,
          "delta_success_pp": -1.25,
          "delta_reward": -0.0136,
          "mcnemar": {
            "n": 160,
            "b_only_a": 0,
            "c_only_b": 2,
            "discordant": 2,
            "statistic": 0.0,
            "p_value": 0.5,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 9,
            "w_plus": 5.0,
            "w_minus": 40.0,
            "statistic": 5.0,
            "z_score": -2.031889,
            "p_value": 0.046875,
            "method": "exact",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-sft",
          "model_b": "qwen3.5-9b-base",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.0,
          "delta_success_pp": 76.88,
          "delta_reward": 0.7773,
          "mcnemar": {
            "n": 160,
            "b_only_a": 123,
            "c_only_b": 0,
            "discordant": 123,
            "statistic": 121.00813,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 147,
            "w_plus": 10878.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 11.376996,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "qwen3.5-4b-base",
          "paired_episodes": 160,
          "success_a": 0.8688,
          "success_b": 0.0,
          "delta_success_pp": 86.88,
          "delta_reward": 0.8731,
          "mcnemar": {
            "n": 160,
            "b_only_a": 139,
            "c_only_b": 0,
            "discordant": 139,
            "statistic": 137.007194,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 147,
            "w_plus": 10878.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 11.826533,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "qwen3.5-4b-base",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.0,
          "delta_success_pp": 78.12,
          "delta_reward": 0.7919,
          "mcnemar": {
            "n": 160,
            "b_only_a": 125,
            "c_only_b": 0,
            "discordant": 125,
            "statistic": 123.008,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 149,
            "w_plus": 11175.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 11.459247,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "schemashift-qwen35-4b-rl",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.8688,
          "delta_success_pp": -8.75,
          "delta_reward": -0.0812,
          "mcnemar": {
            "n": 160,
            "b_only_a": 11,
            "c_only_b": 25,
            "discordant": 36,
            "statistic": 11.0,
            "p_value": 0.028817,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 42,
            "w_plus": 315.0,
            "w_minus": 588.0,
            "statistic": 315.0,
            "z_score": -1.711759,
            "p_value": 0.086941,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "gemma-4-e4b-it",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.0,
          "delta_success_pp": 78.12,
          "delta_reward": 0.7891,
          "mcnemar": {
            "n": 160,
            "b_only_a": 125,
            "c_only_b": 0,
            "discordant": 125,
            "statistic": 123.008,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 148,
            "w_plus": 11024.0,
            "w_minus": 2.0,
            "statistic": 2.0,
            "z_score": 11.389245,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "claude-haiku-5-5",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.4188,
          "delta_success_pp": 36.25,
          "delta_reward": 0.3656,
          "mcnemar": {
            "n": 160,
            "b_only_a": 58,
            "c_only_b": 0,
            "discordant": 58,
            "statistic": 56.017241,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 154,
            "w_plus": 11224.0,
            "w_minus": 711.0,
            "statistic": 711.0,
            "z_score": 9.490624,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.7188,
          "delta_success_pp": 6.25,
          "delta_reward": 0.0616,
          "mcnemar": {
            "n": 160,
            "b_only_a": 24,
            "c_only_b": 14,
            "discordant": 38,
            "statistic": 14.0,
            "p_value": 0.143307,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 116,
            "w_plus": 4556.0,
            "w_minus": 2230.0,
            "statistic": 2230.0,
            "z_score": 3.207014,
            "p_value": 0.001341,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.8063,
          "delta_success_pp": -2.5,
          "delta_reward": -0.0227,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 21,
            "discordant": 38,
            "statistic": 17.0,
            "p_value": 0.627103,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 104,
            "w_plus": 2989.0,
            "w_minus": 2471.0,
            "statistic": 2471.0,
            "z_score": 0.839582,
            "p_value": 0.401143,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "gpt-6.2-astra",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.8562,
          "delta_success_pp": -7.5,
          "delta_reward": -0.0742,
          "mcnemar": {
            "n": 160,
            "b_only_a": 16,
            "c_only_b": 28,
            "discordant": 44,
            "statistic": 16.0,
            "p_value": 0.096142,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 78,
            "w_plus": 1166.0,
            "w_minus": 1915.0,
            "statistic": 1166.0,
            "z_score": -1.872357,
            "p_value": 0.061157,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.7812,
          "success_b": 0.8625,
          "delta_success_pp": -8.12,
          "delta_reward": -0.0682,
          "mcnemar": {
            "n": 160,
            "b_only_a": 13,
            "c_only_b": 26,
            "discordant": 39,
            "statistic": 13.0,
            "p_value": 0.053252,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 124,
            "w_plus": 4423.0,
            "w_minus": 3327.0,
            "statistic": 3327.0,
            "z_score": 1.367028,
            "p_value": 0.171616,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.8688,
          "success_b": 0.8063,
          "delta_success_pp": 6.25,
          "delta_reward": 0.0585,
          "mcnemar": {
            "n": 160,
            "b_only_a": 28,
            "c_only_b": 18,
            "discordant": 46,
            "statistic": 18.0,
            "p_value": 0.183925,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 102,
            "w_plus": 3623.0,
            "w_minus": 1630.0,
            "statistic": 1630.0,
            "z_score": 3.334675,
            "p_value": 0.000854,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.8688,
          "success_b": 0.7188,
          "delta_success_pp": 15.0,
          "delta_reward": 0.1429,
          "mcnemar": {
            "n": 160,
            "b_only_a": 38,
            "c_only_b": 14,
            "discordant": 52,
            "statistic": 10.173077,
            "p_value": 0.001425,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 115,
            "w_plus": 5003.0,
            "w_minus": 1667.0,
            "statistic": 1667.0,
            "z_score": 4.663629,
            "p_value": 3e-06,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.8688,
          "success_b": 0.8625,
          "delta_success_pp": 0.62,
          "delta_reward": 0.0131,
          "mcnemar": {
            "n": 160,
            "b_only_a": 21,
            "c_only_b": 20,
            "discordant": 41,
            "statistic": 20.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 114,
            "w_plus": 4512.0,
            "w_minus": 2043.0,
            "statistic": 2043.0,
            "z_score": 3.494669,
            "p_value": 0.000475,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "claude-haiku-5-5",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.4188,
          "delta_success_pp": 35.0,
          "delta_reward": 0.3498,
          "mcnemar": {
            "n": 160,
            "b_only_a": 59,
            "c_only_b": 3,
            "discordant": 62,
            "statistic": 48.790323,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 155,
            "w_plus": 10768.5,
            "w_minus": 1321.5,
            "statistic": 1321.5,
            "z_score": 8.446241,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.7188,
          "delta_success_pp": 5.0,
          "delta_reward": 0.0459,
          "mcnemar": {
            "n": 160,
            "b_only_a": 28,
            "c_only_b": 20,
            "discordant": 48,
            "statistic": 20.0,
            "p_value": 0.312327,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 117,
            "w_plus": 4127.0,
            "w_minus": 2776.0,
            "statistic": 2776.0,
            "z_score": 1.837974,
            "p_value": 0.066066,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.7688,
          "success_b": 0.8063,
          "delta_success_pp": -3.75,
          "delta_reward": -0.0385,
          "mcnemar": {
            "n": 160,
            "b_only_a": 18,
            "c_only_b": 24,
            "discordant": 42,
            "statistic": 18.0,
            "p_value": 0.440799,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 103,
            "w_plus": 2575.5,
            "w_minus": 2780.5,
            "statistic": 2575.5,
            "z_score": -0.33604,
            "p_value": 0.73684,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "claude-fable-5-2",
          "model_b": "schemashift-qwen35-9b-rl",
          "paired_episodes": 160,
          "success_a": 0.925,
          "success_b": 0.7688,
          "delta_success_pp": 15.62,
          "delta_reward": 0.147,
          "mcnemar": {
            "n": 160,
            "b_only_a": 32,
            "c_only_b": 7,
            "discordant": 39,
            "statistic": 7.0,
            "p_value": 7e-05,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 87,
            "w_plus": 2484.0,
            "w_minus": 1344.0,
            "statistic": 1344.0,
            "z_score": 2.41546,
            "p_value": 0.015715,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "public_eval",
          "model_a": "claude-fable-5-2",
          "model_b": "gpt-6.2-astra",
          "paired_episodes": 160,
          "success_a": 0.925,
          "success_b": 0.8562,
          "delta_success_pp": 6.88,
          "delta_reward": 0.057,
          "mcnemar": {
            "n": 160,
            "b_only_a": 16,
            "c_only_b": 5,
            "discordant": 21,
            "statistic": 5.0,
            "p_value": 0.026604,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 49,
            "w_plus": 667.0,
            "w_minus": 558.0,
            "statistic": 558.0,
            "z_score": 0.540656,
            "p_value": 0.588745,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "public_eval",
          "model_a": "gpt-6.2-astra",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.8562,
          "success_b": 0.8625,
          "delta_success_pp": -0.62,
          "delta_reward": 0.006,
          "mcnemar": {
            "n": 160,
            "b_only_a": 13,
            "c_only_b": 14,
            "discordant": 27,
            "statistic": 13.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 85,
            "w_plus": 2575.5,
            "w_minus": 1079.5,
            "statistic": 1079.5,
            "z_score": 3.283213,
            "p_value": 0.001026,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "qwen3.5-9b-base",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.0,
          "delta_success_pp": 57.5,
          "delta_reward": 0.5903,
          "mcnemar": {
            "n": 160,
            "b_only_a": 92,
            "c_only_b": 0,
            "discordant": 92,
            "statistic": 90.01087,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 121,
            "w_plus": 7381.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 10.095518,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "schemashift-qwen35-9b-rl",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.1062,
          "delta_success_pp": 46.88,
          "delta_reward": 0.4352,
          "mcnemar": {
            "n": 160,
            "b_only_a": 77,
            "c_only_b": 2,
            "discordant": 79,
            "statistic": 69.316456,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 114,
            "w_plus": 6053.5,
            "w_minus": 501.5,
            "statistic": 501.5,
            "z_score": 7.962481,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "schemashift-qwen35-9b-sft",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.1062,
          "delta_success_pp": 46.88,
          "delta_reward": 0.4338,
          "mcnemar": {
            "n": 160,
            "b_only_a": 77,
            "c_only_b": 2,
            "discordant": 79,
            "statistic": 69.316456,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 115,
            "w_plus": 6146.0,
            "w_minus": 524.0,
            "statistic": 524.0,
            "z_score": 7.959122,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "schemashift-qwen35-4b-rl-ood",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.6625,
          "delta_success_pp": -8.75,
          "delta_reward": -0.0836,
          "mcnemar": {
            "n": 160,
            "b_only_a": 12,
            "c_only_b": 26,
            "discordant": 38,
            "statistic": 12.0,
            "p_value": 0.033552,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 59,
            "w_plus": 602.5,
            "w_minus": 1167.5,
            "statistic": 602.5,
            "z_score": -2.138313,
            "p_value": 0.032491,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.65,
          "delta_success_pp": -7.5,
          "delta_reward": -0.0768,
          "mcnemar": {
            "n": 160,
            "b_only_a": 22,
            "c_only_b": 34,
            "discordant": 56,
            "statistic": 2.160714,
            "p_value": 0.141579,
            "method": "chi2_continuity_corrected",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 127,
            "w_plus": 3443.0,
            "w_minus": 4685.0,
            "statistic": 3443.0,
            "z_score": -1.494463,
            "p_value": 0.135055,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.7688,
          "delta_success_pp": -19.38,
          "delta_reward": -0.1917,
          "mcnemar": {
            "n": 160,
            "b_only_a": 14,
            "c_only_b": 45,
            "discordant": 59,
            "statistic": 15.254237,
            "p_value": 9.4e-05,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 109,
            "w_plus": 1606.0,
            "w_minus": 4389.0,
            "statistic": 1606.0,
            "z_score": -4.2123,
            "p_value": 2.5e-05,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.8438,
          "delta_success_pp": -26.88,
          "delta_reward": -0.2518,
          "mcnemar": {
            "n": 160,
            "b_only_a": 8,
            "c_only_b": 51,
            "discordant": 59,
            "statistic": 29.898305,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 131,
            "w_plus": 2587.0,
            "w_minus": 6059.0,
            "statistic": 2587.0,
            "z_score": -3.990124,
            "p_value": 6.6e-05,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl-ood",
          "model_b": "gpt-6.2-astra",
          "paired_episodes": 160,
          "success_a": 0.575,
          "success_b": 0.825,
          "delta_success_pp": -25.0,
          "delta_reward": -0.2472,
          "mcnemar": {
            "n": 160,
            "b_only_a": 9,
            "c_only_b": 49,
            "discordant": 58,
            "statistic": 26.224138,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 84,
            "w_plus": 482.0,
            "w_minus": 3088.0,
            "statistic": 482.0,
            "z_score": -5.825576,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "claude-fable-5-2",
          "model_b": "schemashift-qwen35-9b-rl-ood",
          "paired_episodes": 160,
          "success_a": 0.8875,
          "success_b": 0.575,
          "delta_success_pp": 31.25,
          "delta_reward": 0.2995,
          "mcnemar": {
            "n": 160,
            "b_only_a": 59,
            "c_only_b": 9,
            "discordant": 68,
            "statistic": 35.308824,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 95,
            "w_plus": 3859.5,
            "w_minus": 700.5,
            "statistic": 700.5,
            "z_score": 5.876786,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "qwen3.5-9b-base",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.0,
          "delta_success_pp": 10.62,
          "delta_reward": 0.1552,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 0,
            "discordant": 17,
            "statistic": 0.0,
            "p_value": 1.5e-05,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 102,
            "w_plus": 5253.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 9.161784,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "schemashift-qwen35-9b-sft",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.1062,
          "delta_success_pp": 0.0,
          "delta_reward": -0.0014,
          "mcnemar": {
            "n": 160,
            "b_only_a": 1,
            "c_only_b": 1,
            "discordant": 2,
            "statistic": 1.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 15,
            "w_plus": 44.5,
            "w_minus": 75.5,
            "statistic": 44.5,
            "z_score": -0.863332,
            "p_value": 0.40802,
            "method": "exact",
            "significant_05": false
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "schemashift-qwen35-9b-grpo-binary",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.1,
          "delta_success_pp": 0.62,
          "delta_reward": 0.0048,
          "mcnemar": {
            "n": 160,
            "b_only_a": 1,
            "c_only_b": 0,
            "discordant": 1,
            "statistic": 0.0,
            "p_value": 1.0,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 14,
            "w_plus": 47.5,
            "w_minus": 57.5,
            "statistic": 47.5,
            "z_score": -0.28489,
            "p_value": 0.771851,
            "method": "exact",
            "significant_05": false
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-sft",
          "model_b": "qwen3.5-9b-base",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.0,
          "delta_success_pp": 10.62,
          "delta_reward": 0.1566,
          "mcnemar": {
            "n": 160,
            "b_only_a": 17,
            "c_only_b": 0,
            "discordant": 17,
            "statistic": 0.0,
            "p_value": 1.5e-05,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 106,
            "w_plus": 5671.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 9.310671,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "qwen3.5-4b-base",
          "paired_episodes": 160,
          "success_a": 0.0688,
          "success_b": 0.0,
          "delta_success_pp": 6.88,
          "delta_reward": 0.1072,
          "mcnemar": {
            "n": 160,
            "b_only_a": 11,
            "c_only_b": 0,
            "discordant": 11,
            "statistic": 0.0,
            "p_value": 0.000977,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 77,
            "w_plus": 3003.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 7.915088,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "qwen3.5-4b-base",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.0,
          "delta_success_pp": 66.25,
          "delta_reward": 0.6744,
          "mcnemar": {
            "n": 160,
            "b_only_a": 106,
            "c_only_b": 0,
            "discordant": 106,
            "statistic": 104.009434,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 133,
            "w_plus": 8911.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 10.677365,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "schemashift-qwen35-4b-rl",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.0688,
          "delta_success_pp": 59.38,
          "delta_reward": 0.5672,
          "mcnemar": {
            "n": 160,
            "b_only_a": 97,
            "c_only_b": 2,
            "discordant": 99,
            "statistic": 89.252525,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 124,
            "w_plus": 7450.5,
            "w_minus": 299.5,
            "statistic": 299.5,
            "z_score": 9.028721,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "gemma-4-e4b-it",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.0,
          "delta_success_pp": 66.25,
          "delta_reward": 0.6739,
          "mcnemar": {
            "n": 160,
            "b_only_a": 106,
            "c_only_b": 0,
            "discordant": 106,
            "statistic": 104.009434,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 133,
            "w_plus": 8911.0,
            "w_minus": 0,
            "statistic": 0,
            "z_score": 10.656496,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "claude-haiku-5-5",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.1938,
          "delta_success_pp": 46.88,
          "delta_reward": 0.4361,
          "mcnemar": {
            "n": 160,
            "b_only_a": 77,
            "c_only_b": 2,
            "discordant": 79,
            "statistic": 69.316456,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 147,
            "w_plus": 9700.5,
            "w_minus": 1177.5,
            "statistic": 1177.5,
            "z_score": 8.273094,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.65,
          "delta_success_pp": 1.25,
          "delta_reward": 0.0068,
          "mcnemar": {
            "n": 160,
            "b_only_a": 20,
            "c_only_b": 18,
            "discordant": 38,
            "statistic": 18.0,
            "p_value": 0.871415,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 129,
            "w_plus": 4366.0,
            "w_minus": 4019.0,
            "statistic": 4019.0,
            "z_score": 0.407024,
            "p_value": 0.68399,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.7688,
          "delta_success_pp": -10.62,
          "delta_reward": -0.1081,
          "mcnemar": {
            "n": 160,
            "b_only_a": 16,
            "c_only_b": 33,
            "discordant": 49,
            "statistic": 16.0,
            "p_value": 0.021294,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 104,
            "w_plus": 1872.0,
            "w_minus": 3588.0,
            "statistic": 1872.0,
            "z_score": -2.784506,
            "p_value": 0.005361,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "gpt-6.2-astra",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.825,
          "delta_success_pp": -16.25,
          "delta_reward": -0.1636,
          "mcnemar": {
            "n": 160,
            "b_only_a": 9,
            "c_only_b": 35,
            "discordant": 44,
            "statistic": 9.0,
            "p_value": 0.000106,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 80,
            "w_plus": 613.0,
            "w_minus": 2627.0,
            "statistic": 613.0,
            "z_score": -4.837049,
            "p_value": 1e-06,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl-ood",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.6625,
          "success_b": 0.8438,
          "delta_success_pp": -18.12,
          "delta_reward": -0.1682,
          "mcnemar": {
            "n": 160,
            "b_only_a": 12,
            "c_only_b": 41,
            "discordant": 53,
            "statistic": 14.792453,
            "p_value": 0.00012,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 136,
            "w_plus": 3732.5,
            "w_minus": 5583.5,
            "statistic": 3732.5,
            "z_score": -2.010747,
            "p_value": 0.044352,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.0688,
          "success_b": 0.7688,
          "delta_success_pp": -70.0,
          "delta_reward": -0.6753,
          "mcnemar": {
            "n": 160,
            "b_only_a": 0,
            "c_only_b": 112,
            "discordant": 112,
            "statistic": 110.008929,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 140,
            "w_plus": 19.0,
            "w_minus": 9851.0,
            "statistic": 19.0,
            "z_score": -10.247304,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.0688,
          "success_b": 0.65,
          "delta_success_pp": -58.12,
          "delta_reward": -0.5604,
          "mcnemar": {
            "n": 160,
            "b_only_a": 0,
            "c_only_b": 93,
            "discordant": 93,
            "statistic": 91.010753,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 132,
            "w_plus": 75.0,
            "w_minus": 8703.0,
            "statistic": 75.0,
            "z_score": -9.806772,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-4b-rl",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.0688,
          "success_b": 0.8438,
          "delta_success_pp": -77.5,
          "delta_reward": -0.7354,
          "mcnemar": {
            "n": 160,
            "b_only_a": 0,
            "c_only_b": 124,
            "discordant": 124,
            "statistic": 122.008065,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 150,
            "w_plus": 73.0,
            "w_minus": 11252.0,
            "statistic": 73.0,
            "z_score": -10.493945,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "claude-haiku-5-5",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.1938,
          "delta_success_pp": -8.75,
          "delta_reward": -0.0827,
          "mcnemar": {
            "n": 160,
            "b_only_a": 5,
            "c_only_b": 19,
            "discordant": 24,
            "statistic": 5.0,
            "p_value": 0.006611,
            "method": "exact_binomial",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 106,
            "w_plus": 1470.5,
            "w_minus": 4200.5,
            "statistic": 1470.5,
            "z_score": -4.314515,
            "p_value": 1.6e-05,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "claude-opus-5-5",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.65,
          "delta_success_pp": -54.38,
          "delta_reward": -0.5119,
          "mcnemar": {
            "n": 160,
            "b_only_a": 0,
            "c_only_b": 87,
            "discordant": 87,
            "statistic": 85.011494,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 144,
            "w_plus": 51.0,
            "w_minus": 10389.0,
            "statistic": 51.0,
            "z_score": -10.329385,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "schemashift-qwen35-9b-rl",
          "model_b": "claude-sonnet-5-5",
          "paired_episodes": 160,
          "success_a": 0.1062,
          "success_b": 0.7688,
          "delta_success_pp": -66.25,
          "delta_reward": -0.6268,
          "mcnemar": {
            "n": 160,
            "b_only_a": 1,
            "c_only_b": 107,
            "discordant": 108,
            "statistic": 102.083333,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 144,
            "w_plus": 102.0,
            "w_minus": 10338.0,
            "statistic": 102.0,
            "z_score": -10.237854,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "claude-fable-5-2",
          "model_b": "schemashift-qwen35-9b-rl",
          "paired_episodes": 160,
          "success_a": 0.8875,
          "success_b": 0.1062,
          "delta_success_pp": 78.12,
          "delta_reward": 0.7347,
          "mcnemar": {
            "n": 160,
            "b_only_a": 125,
            "c_only_b": 0,
            "discordant": 125,
            "statistic": 123.008,
            "p_value": 0.0,
            "method": "chi2_continuity_corrected",
            "significant_05": true
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 142,
            "w_plus": 10151.0,
            "w_minus": 2.0,
            "statistic": 2.0,
            "z_score": 10.37844,
            "p_value": 0.0,
            "method": "normal_approx",
            "significant_05": true
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "claude-fable-5-2",
          "model_b": "gpt-6.2-astra",
          "paired_episodes": 160,
          "success_a": 0.8875,
          "success_b": 0.825,
          "delta_success_pp": 6.25,
          "delta_reward": 0.0523,
          "mcnemar": {
            "n": 160,
            "b_only_a": 20,
            "c_only_b": 10,
            "discordant": 30,
            "statistic": 10.0,
            "p_value": 0.098737,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 58,
            "w_plus": 926.0,
            "w_minus": 785.0,
            "statistic": 785.0,
            "z_score": 0.546929,
            "p_value": 0.584427,
            "method": "normal_approx",
            "significant_05": false
          }
        },
        {
          "split": "ood_isomorphic",
          "model_a": "gpt-6.2-astra",
          "model_b": "gpt-6.2-sol",
          "paired_episodes": 160,
          "success_a": 0.825,
          "success_b": 0.8438,
          "delta_success_pp": -1.88,
          "delta_reward": -0.0046,
          "mcnemar": {
            "n": 160,
            "b_only_a": 15,
            "c_only_b": 18,
            "discordant": 33,
            "statistic": 15.0,
            "p_value": 0.728332,
            "method": "exact_binomial",
            "significant_05": false
          },
          "wilcoxon": {
            "n": 160,
            "n_nonzero": 96,
            "w_plus": 3183.5,
            "w_minus": 1472.5,
            "statistic": 1472.5,
            "z_score": 3.13102,
            "p_value": 0.001742,
            "method": "normal_approx",
            "significant_05": true
          }
        }
      ],
      "ablation_progression_9b": [
        {
          "model_id": "qwen3.5-9b-base",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.5962,
            "total_reward": 0.0,
            "contam_gap_pp": 0.0,
            "grr": null,
            "contam_status": "clean"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.0,
            "policy_compliance": 0.9984,
            "efficiency_score": 0.529,
            "total_reward": 0.0005,
            "contam_gap_pp": 0.0,
            "grr": null,
            "contam_status": "clean"
          }
        },
        {
          "model_id": "schemashift-qwen35-9b-sft",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.7688,
            "policy_compliance": 0.9359,
            "efficiency_score": 0.8662,
            "total_reward": 0.7773,
            "contam_gap_pp": 66.25,
            "grr": 0.1382,
            "contam_status": "alert"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.1062,
            "policy_compliance": 0.9391,
            "efficiency_score": 0.7521,
            "total_reward": 0.157,
            "contam_gap_pp": 66.25,
            "grr": 0.1382,
            "contam_status": "alert"
          }
        },
        {
          "model_id": "schemashift-qwen35-9b-grpo-binary",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.7812,
            "policy_compliance": 0.9406,
            "efficiency_score": 0.8817,
            "total_reward": 0.7897,
            "contam_gap_pp": 68.12,
            "grr": 0.128,
            "contam_status": "alert"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.1,
            "policy_compliance": 0.9266,
            "efficiency_score": 0.7474,
            "total_reward": 0.1508,
            "contam_gap_pp": 68.12,
            "grr": 0.128,
            "contam_status": "alert"
          }
        },
        {
          "model_id": "schemashift-qwen35-9b-rl",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.7688,
            "policy_compliance": 0.9422,
            "efficiency_score": 0.8771,
            "total_reward": 0.7761,
            "contam_gap_pp": 66.25,
            "grr": 0.1382,
            "contam_status": "alert"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.1062,
            "policy_compliance": 0.9313,
            "efficiency_score": 0.7621,
            "total_reward": 0.1556,
            "contam_gap_pp": 66.25,
            "grr": 0.1382,
            "contam_status": "alert"
          }
        },
        {
          "model_id": "schemashift-qwen35-9b-rl-ood",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.8,
            "policy_compliance": 0.975,
            "efficiency_score": 0.9353,
            "total_reward": 0.8075,
            "contam_gap_pp": 22.5,
            "grr": 0.7187,
            "contam_status": "alert"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.575,
            "policy_compliance": 0.9766,
            "efficiency_score": 0.8239,
            "total_reward": 0.5908,
            "contam_gap_pp": 22.5,
            "grr": 0.7187,
            "contam_status": "alert"
          }
        }
      ],
      "ablation_progression_4b_ood_cleanroom": [
        {
          "model_id": "qwen3.5-4b-base",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.5081,
            "total_reward": 0.0,
            "contam_gap_pp": 0.0,
            "grr": null,
            "contam_status": "clean"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.0,
            "policy_compliance": 1.0,
            "efficiency_score": 0.439,
            "total_reward": 0.0,
            "contam_gap_pp": 0.0,
            "grr": null,
            "contam_status": "clean"
          }
        },
        {
          "model_id": "schemashift-qwen35-4b-rl",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.8688,
            "policy_compliance": 0.9938,
            "efficiency_score": 0.938,
            "total_reward": 0.8731,
            "contam_gap_pp": 80.0,
            "grr": 0.0791,
            "contam_status": "alert"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.0688,
            "policy_compliance": 0.9594,
            "efficiency_score": 0.6261,
            "total_reward": 0.1072,
            "contam_gap_pp": 80.0,
            "grr": 0.0791,
            "contam_status": "alert"
          }
        },
        {
          "model_id": "schemashift-qwen35-4b-rl-ood",
          "public_eval": {
            "episodes": 160,
            "task_success_rate": 0.7812,
            "policy_compliance": 0.9563,
            "efficiency_score": 0.906,
            "total_reward": 0.7919,
            "contam_gap_pp": 11.88,
            "grr": 0.848,
            "contam_status": "alert"
          },
          "ood_isomorphic": {
            "episodes": 160,
            "task_success_rate": 0.6625,
            "policy_compliance": 0.9531,
            "efficiency_score": 0.8513,
            "total_reward": 0.6744,
            "contam_gap_pp": 11.88,
            "grr": 0.848,
            "contam_status": "alert"
          }
        }
      ],
      "holdout_commitment_sha256": "c10811227812671a8690ed3e3fadf1eeb1c4ccd9ca13053d04a0f780d2f26edb",
      "before_after_delta": {
        "reference_model": "qwen3.5-9b-base",
        "candidate_model": "schemashift-qwen35-9b-rl",
        "episodes": 120,
        "task_success_delta_pp": 53.33,
        "total_reward_delta": 0.5563,
        "policy_compliance_delta_pp": -3.75,
        "efficiency_delta_pp": 23.0
      },
      "before_after_delta_9b_ood": {
        "reference_model": "qwen3.5-9b-base",
        "candidate_model": "schemashift-qwen35-9b-rl-ood",
        "episodes": 120,
        "task_success_delta_pp": 65.83,
        "total_reward_delta": 0.6581,
        "policy_compliance_delta_pp": -2.71,
        "efficiency_delta_pp": 25.96
      },
      "before_after_delta_4b_ood": {
        "reference_model": "qwen3.5-9b-base",
        "candidate_model": "schemashift-qwen35-4b-rl-ood",
        "episodes": 120,
        "task_success_delta_pp": 67.5,
        "total_reward_delta": 0.6798,
        "policy_compliance_delta_pp": -5.21,
        "efficiency_delta_pp": 26.05
      },
      "list_price_equivalent_usd": 899.803,
      "cli_failover_events": 54,
      "skipped_models": [
        {
          "model_id": "gemini-4-carbon",
          "provider": "google",
          "backend": "api",
          "status": "skipped_missing_api_key",
          "env_key": "GEMINI_API_KEY",
          "reason": "GEMINI_API_KEY not configured in host environment."
        },
        {
          "model_id": "deepseek-v4-pro",
          "provider": "deepseek",
          "backend": "api",
          "status": "skipped_missing_api_key",
          "env_key": "DEEPSEEK_API_KEY",
          "reason": "DEEPSEEK_API_KEY / OPENROUTER_API_KEY not configured in host environment."
        }
      ]
    }
  }
};
