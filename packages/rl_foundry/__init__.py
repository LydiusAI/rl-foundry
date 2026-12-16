"""Lydius (`rl_foundry`) pure-Python SDK for deterministic RL environments & benchmarks."""

from .contracts import (
    CANARY_STRING,
    BaseRLEnv,
    BaseTaskGenerator,
    BaseVerifier,
    BudgetTracker,
    RewardBreakdown,
    StepResult,
    TaskSpec,
    holdout_commitment_hash,
)
from .audit import AuditCheckResult, AuditReport, audit_environment
from .adapters import (
    GymEnvAdapter,
    VerifiersEnvAdapter,
    build_verifiers_environment,
    make_trl_reward_fn,
    to_openai_tools,
)
from .storage import StorageManager, resolve_github_token, resolve_hf_token
from .atlas import (
    atlas_status_summary,
    build_atlas,
    build_stage_context,
    harvest_sources,
    save_atlas_entry,
    search_atlas,
    triage_atlas_entry,
)

__all__ = [
    "CANARY_STRING",
    "AuditCheckResult",
    "AuditReport",
    "BaseRLEnv",
    "BaseTaskGenerator",
    "BaseVerifier",
    "BudgetTracker",
    "GymEnvAdapter",
    "RewardBreakdown",
    "StepResult",
    "StorageManager",
    "TaskSpec",
    "VerifiersEnvAdapter",
    "atlas_status_summary",
    "audit_environment",
    "build_atlas",
    "build_stage_context",
    "build_verifiers_environment",
    "harvest_sources",
    "holdout_commitment_hash",
    "make_trl_reward_fn",
    "resolve_github_token",
    "resolve_hf_token",
    "save_atlas_entry",
    "search_atlas",
    "to_openai_tools",
    "triage_atlas_entry",
]
