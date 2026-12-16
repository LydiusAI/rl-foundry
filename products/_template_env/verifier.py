"""Deterministic verifier stub for __NAME__."""

from __future__ import annotations

from rl_foundry.contracts import BaseVerifier, RewardBreakdown


class TemplateVerifier(BaseVerifier):
    def verify(self, env) -> RewardBreakdown:
        # Replace with ground-truth environment state verification
        return RewardBreakdown(0.0, 1.0, 0.0, 0.0, ["stub_unimplemented"])
