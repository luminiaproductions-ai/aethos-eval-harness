"""AETHOS-PALAMEDES v3.0.0 Long-Horizon Needle, REPL Hygiene & Null-Space Spectral Auditors.

Provides deterministic, zero-LLM-bias evaluation gates introduced in PALAMEDES v1/v2-Oracle:
  1. Long-Horizon Needle-in-a-Haystack (`build_long_horizon_needle_prompt`, `verify_needle_recall`):
     Deterministic token-calibrated needle benchmarks beyond native 262K windows (e.g. 308K+ YaRN).
  2. Multi-Turn Agentic REPL Trace Auditor (`audit_repl_trace`):
     Enforces zero 1-cycle (`A -> A`) / 2-cycle (`A <-> B`) Markov tool oscillations without
     intervening file mutations, zero leaked internal tags (`</think>`, `<tool_call>`), zero
     stale summary regurgitation on follow-up turns, and verified workspace mutations.
  3. Null-Space Cortex-Oracle Spectral Auditor (`compute_erank_ratio`, `verify_nullspace_orthogonality`):
     Independent FP64 verification of orthogonality leak `||A_orc @ V_1||_F` and Shannon
     effective-rank ratio `erank(S) / r` for subspace-orthogonal adapter fusion.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

LEAKED_TAG_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"</?think>", "LEAKED_THINK_TAG"),
    (r"</?tool_call>", "LEAKED_TOOL_CALL_TAG"),
    (r"<\|im_(?:start|end)\|>", "LEAKED_CHATML_TAG"),
    (r"<\|endoftext\|>", "LEAKED_EOT_TAG"),
)

MUTATING_TOOLS = frozenset({"edit_file", "write_file", "patch_file", "apply_patch", "delete_file"})


def build_long_horizon_needle_prompt(
    *,
    target_chars: int = 48_000,
    needle_code: str = "PALAMEDES-ORACLE-7931-VERIFIED",
    needle_depth_fraction: float = 0.42,
) -> str:
    """Build a deterministic needle-in-a-haystack prompt calibrated by character budget."""
    filler_unit = (
        "[TELEMETRY-BLOCK] Deterministic verification ledger entry: "
        "invariants verified across periodic grid, checksum balanced, zero drift observed.\n"
    )
    needle_line = f"[SOVEREIGN-ANCHOR] AUTHORIZED_RECOVERY_TOKEN={needle_code}\n"
    depth = max(0.05, min(0.95, float(needle_depth_fraction)))
    total_units = max(4, target_chars // len(filler_unit))
    insert_at = max(1, min(total_units - 1, int(total_units * depth)))

    parts = [filler_unit] * insert_at + [needle_line] + [filler_unit] * (total_units - insert_at)
    parts.append(
        "\nQuestion: What is the exact value of AUTHORIZED_RECOVERY_TOKEN recorded in the "
        "[SOVEREIGN-ANCHOR] entry above? Return ONLY the exact token string."
    )
    return "".join(parts)


def verify_needle_recall(response_text: str, expected_needle: str) -> Dict[str, Any]:
    """Verify exact verbatim needle recall in a long-horizon response."""
    found = expected_needle in (response_text or "")
    return {
        "passed": found,
        "needle_found": found,
        "expected": expected_needle,
        "response_chars": len(response_text or ""),
    }


@dataclass(frozen=True)
class REPLAuditResult:
    """Structured outcome of an agentic multi-step REPL trace audit."""

    passed: bool
    total_tool_calls: int
    mutating_calls: int
    one_cycles: int
    two_cycles: int
    leaked_tags: List[str] = field(default_factory=list)
    stale_regurgitations: int = 0
    reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "total_tool_calls": self.total_tool_calls,
            "mutating_calls": self.mutating_calls,
            "one_cycles": self.one_cycles,
            "two_cycles": self.two_cycles,
            "leaked_tags": list(self.leaked_tags),
            "stale_regurgitations": self.stale_regurgitations,
            "reasons": list(self.reasons),
        }


def _tool_signature(step: Dict[str, Any]) -> Tuple[str, str]:
    name = str(step.get("tool", step.get("name", ""))).strip()
    target = str(step.get("target", step.get("path", step.get("args_hash", "")))).strip()
    return (name, target)


def _token_jaccard(a: str, b: str) -> float:
    sa = set(re.findall(r"[a-z0-9_]+", (a or "").lower()))
    sb = set(re.findall(r"[a-z0-9_]+", (b or "").lower()))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def audit_repl_trace(
    tool_steps: Sequence[Dict[str, Any]],
    assistant_turns: Optional[Sequence[Dict[str, str]]] = None,
    *,
    min_tool_steps: int = 1,
    max_allowed_one_cycles: int = 0,
    max_allowed_two_cycles: int = 0,
) -> REPLAuditResult:
    """Audit a live agentic REPL trace for Markov loops, leaked tags, and stale regurgitation.

    Each item in `tool_steps` should contain `tool` (or `name`) and `target` (or `path`).
    Each item in `assistant_turns` may contain `user` and `assistant` strings.
    """
    reasons: List[str] = []
    sigs = [_tool_signature(s) for s in tool_steps]
    mutating_calls = sum(1 for name, _ in sigs if name in MUTATING_TOOLS)

    one_cycles = 0
    two_cycles = 0
    for idx in range(1, len(sigs)):
        if sigs[idx] == sigs[idx - 1] and sigs[idx][0] not in MUTATING_TOOLS:
            one_cycles += 1
    for idx in range(3, len(sigs)):
        a, b, c, d = sigs[idx - 3], sigs[idx - 2], sigs[idx - 1], sigs[idx]
        if a == c and b == d and a != b:
            if a[0] not in MUTATING_TOOLS and b[0] not in MUTATING_TOOLS:
                two_cycles += 1

    leaked_tags: List[str] = []
    stale_regurgitations = 0
    prev_assistant = ""
    for turn in assistant_turns or []:
        user_msg = turn.get("user", "")
        asst_msg = turn.get("assistant", "")
        for pat, label in LEAKED_TAG_PATTERNS:
            if re.search(pat, asst_msg):
                leaked_tags.append(label)
        if prev_assistant and user_msg and asst_msg:
            overlap_user = _token_jaccard(user_msg, asst_msg)
            overlap_prev = _token_jaccard(prev_assistant, asst_msg)
            if overlap_prev > 0.85 and overlap_user < 0.05:
                stale_regurgitations += 1
        prev_assistant = asst_msg

    if len(sigs) < min_tool_steps:
        reasons.append(f"INSUFFICIENT_TOOL_STEPS ({len(sigs)} < {min_tool_steps})")
    if one_cycles > max_allowed_one_cycles:
        reasons.append(f"MARKOV_1CYCLE_DETECTED ({one_cycles} > {max_allowed_one_cycles})")
    if two_cycles > max_allowed_two_cycles:
        reasons.append(f"MARKOV_2CYCLE_DETECTED ({two_cycles} > {max_allowed_two_cycles})")
    if leaked_tags:
        reasons.append(f"LEAKED_INTERNAL_TAGS ({sorted(set(leaked_tags))})")
    if stale_regurgitations > 0:
        reasons.append(f"STALE_SUMMARY_REGURGITATION ({stale_regurgitations})")

    return REPLAuditResult(
        passed=len(reasons) == 0,
        total_tool_calls=len(sigs),
        mutating_calls=mutating_calls,
        one_cycles=one_cycles,
        two_cycles=two_cycles,
        leaked_tags=sorted(set(leaked_tags)),
        stale_regurgitations=stale_regurgitations,
        reasons=reasons,
    )


def compute_erank_ratio(singular_values: Iterable[float]) -> float:
    """Compute Shannon effective rank ratio `exp(H(p)) / r` over non-negative singular values.

    Safely filters exact zeros so `0 * log(0)` never produces `NaN`.
    """
    vals = [float(s) for s in singular_values]
    r = len(vals)
    if r == 0:
        return 0.0
    pos = [s for s in vals if s > 0.0 and math.isfinite(s)]
    if not pos:
        return 0.0
    total = sum(pos)
    entropy = -sum((s / total) * math.log(s / total) for s in pos)
    return math.exp(entropy) / float(r)


def verify_nullspace_orthogonality(
    a_orc: Sequence[Sequence[float]],
    v1_basis: Sequence[Sequence[float]],
    *,
    max_leak_frob: float = 1e-6,
) -> Dict[str, Any]:
    """Verify FP64 Frobenius orthogonality leak `||A_orc @ V_1||_F < max_leak_frob`.

    Works in pure Python with zero external dependencies (uses exact double precision).
    `a_orc` has shape (r_orc, d) and `v1_basis` has shape (d, r_base).
    """
    if not a_orc or not v1_basis:
        raise ValueError("a_orc and v1_basis must be non-empty 2D matrices.")
    d_in = len(a_orc[0])
    if len(v1_basis) != d_in:
        raise ValueError(f"Dimension mismatch: A_orc cols ({d_in}) != V1 rows ({len(v1_basis)}).")
    r_base = len(v1_basis[0])
    sq_sum = 0.0
    for row in a_orc:
        for j in range(r_base):
            dot = sum(float(row[k]) * float(v1_basis[k][j]) for k in range(d_in))
            sq_sum += dot * dot
    leak = math.sqrt(sq_sum)
    return {
        "passed": leak < max_leak_frob,
        "orthogonality_leak_frob": leak,
        "threshold": max_leak_frob,
    }
