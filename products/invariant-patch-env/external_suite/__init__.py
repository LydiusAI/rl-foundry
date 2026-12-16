"""ExternalBugBench-40: Independent Clean-Room Transfer Suite (40 standalone Python bugs outside PAIGE)."""

from .suite import (
    EXTERNAL_BUGBENCH_40_SPECS,
    ExternalBugBenchEnv,
    ExternalBugBenchGenerator,
)

__all__ = [
    "EXTERNAL_BUGBENCH_40_SPECS",
    "ExternalBugBenchEnv",
    "ExternalBugBenchGenerator",
]
