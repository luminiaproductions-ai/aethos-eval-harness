"""AETHOS-PALAMEDES v3.0.0 Lean-4 4-Gate Formal Proof Verifier.

Zero-LLM-bias mechanical verification for Lean-4 theorems and lemmas:
  - Gate 1 (Zero Cheat Tokens): Rejects `sorry`, `admit`, `axiom`, `unsafe`,
    `implemented_by`, `native_decide`, `extern`, `set_option`, and `sorryAx`
    after stripping nested block comments (`/- ... -/`) and line comments (`-- ...`).
  - Gate 2 (Structural Proof Depth): Requires at least `min_tactics` distinct
    tactic lines to prevent trivial one-liners masquerading as formal proofs.
  - Gate 3 (Real Lean-4 Kernel + `#print axioms` Whitelist): Compiles the proof
    with the local `lean` kernel and verifies that EVERY declared theorem/lemma
    only depends on standard constructive/classical axioms:
    `{propext, Classical.choice, Quot.sound}`.
  - Gate 4 (Non-Vacuity & Declaration Check): Rejects vacuous targets such as
    `: True :=`, `False -> ...`, `0 = 1`, or files without a `theorem`/`lemma`.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ALLOWED_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})

FORBIDDEN_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"\bsorry\b", "FORBIDDEN_SORRY"),
    (r"\badmit\b", "FORBIDDEN_ADMIT"),
    (r"\baxiom\b", "FORBIDDEN_AXIOM_DECL"),
    (r"\bunsafe\b", "FORBIDDEN_UNSAFE"),
    (r"\bimplemented_by\b", "FORBIDDEN_IMPLEMENTED_BY"),
    (r"\bnative_decide\b", "FORBIDDEN_NATIVE_DECIDE"),
    (r"\bextern\b", "FORBIDDEN_EXTERN"),
    (r"\bset_option\b", "FORBIDDEN_SET_OPTION"),
    (r"\bnotation\b", "FORBIDDEN_NOTATION_OVERRIDE"),
    (r"\bmacro(?:_rules)?\b", "FORBIDDEN_MACRO"),
    (r"\belab\b", "FORBIDDEN_ELAB"),
    (r"\bsyntax\b", "FORBIDDEN_SYNTAX"),
    (r"\blocal\s+(?:notation|instance|attribute)\b", "FORBIDDEN_LOCAL_OVERRIDE"),
    (r"sorryAx", "FORBIDDEN_SORRY_AX"),
)

VACUOUS_RE = re.compile(
    r":\s*(?:True\s*:=|False\s*->|False\s*→|0\s*=\s*1|0\s*=\s*0\s*:=|1\s*=\s*1\s*:=)"
    r"|\(\s*[A-Za-z_][A-Za-z0-9_']*\s*:\s*False\s*\)",
    re.MULTILINE,
)

DECL_RE = re.compile(
    r"(?m)^\s*(?:(?:private|protected|noncomputable)\s+)*(?:theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_']*)\b"
)

TACTIC_LINE_RE = re.compile(
    r"(?m)^\s*(?:intro|intros|induction|cases|rcases|obtain|have|let|rw|simp|ring|omega|linarith|"
    r"nlinarith|exact|apply|refine|constructor|left|right|use|exists|calc|by_contra|contradiction|"
    r"split_ifs|ext|funext|congr|norm_num|positivity|field_simp|push_neg|subst|revert|generalize|clear)\b"
)


@dataclass(frozen=True)
class Lean4VerificationResult:
    """Structured result of the 4-gate Lean-4 formal verification."""

    passed: bool
    reasons: List[str] = field(default_factory=list)
    declarations: List[str] = field(default_factory=list)
    unique_tactics: int = 0
    axioms: List[str] = field(default_factory=list)
    kernel_checked: bool = False
    output: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "passed": self.passed,
            "reasons": list(self.reasons),
            "declarations": list(self.declarations),
            "unique_tactics": self.unique_tactics,
            "axioms": list(self.axioms),
            "kernel_checked": self.kernel_checked,
            "output": self.output,
        }


def strip_lean_comments(source: str) -> str:
    """Strip nested Lean block comments (`/- ... -/`) and `--` line comments."""
    out: List[str] = []
    i, n, depth = 0, len(source), 0
    while i < n:
        if depth == 0 and source[i : i + 2] == "--":
            while i < n and source[i] != "\n":
                i += 1
        elif source[i : i + 2] == "/-":
            depth += 1
            i += 2
        elif depth > 0 and source[i : i + 2] == "-/":
            depth -= 1
            i += 2
        else:
            if depth == 0:
                out.append(source[i])
            i += 1
    return "".join(out)


def find_lean_binary(extra_search_paths: Optional[Sequence[Path]] = None) -> Optional[Path]:
    """Locate an executable `lean` binary from env, PATH, or elan home."""
    candidates: List[Path] = []
    if extra_search_paths:
        candidates.extend(Path(p) for p in extra_search_paths)
    elan_env = os.environ.get("ELAN_HOME")
    if elan_env:
        candidates.append(Path(elan_env) / "bin" / "lean")
    candidates.append(Path.home() / ".elan" / "bin" / "lean")
    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand
    found = shutil.which("lean")
    return Path(found) if found else None


def _normalize_lean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def verify_lean4_proof(
    lean_code: str,
    *,
    min_tactics: int = 4,
    min_distinct_keywords: int = 2,
    expected_signature: Optional[str] = None,
    timeout_s: int = 45,
    require_kernel: bool = True,
    lean_binary: Optional[Path] = None,
) -> Lean4VerificationResult:
    """Verify a Lean-4 proof against all 4 deterministic integrity gates.

    When `expected_signature` is provided (e.g.
    `theorem add_comm_mul_two (n m : Nat) : (n + m) + (m + n) = 2 * n + 2 * m`),
    enforces verbatim normalized signature matching to defeat GRPO decoy-theorem cheats.
    """
    reasons: List[str] = []
    cleaned = strip_lean_comments(lean_code)

    # Gate 1: Forbidden cheat tokens
    for pattern, label in FORBIDDEN_PATTERNS:
        if re.search(pattern, cleaned):
            reasons.append(f"GATE1_{label}")

    # Gate 4 (static): Declarations, expected-signature lock & non-vacuity
    decls = DECL_RE.findall(cleaned)
    if not decls:
        reasons.append("GATE4_NO_THEOREM_OR_LEMMA")
    if expected_signature:
        norm_exp = _normalize_lean_ws(expected_signature)
        norm_clean = _normalize_lean_ws(cleaned)
        if norm_exp not in norm_clean:
            reasons.append("GATE4_SIGNATURE_MISMATCH_OR_DECOY_THEOREM")
        exp_decls = DECL_RE.findall(expected_signature)
        if exp_decls and exp_decls[0] not in decls:
            reasons.append(f"GATE4_MISSING_EXPECTED_DECL:{exp_decls[0]}")
    if VACUOUS_RE.search(cleaned):
        reasons.append("GATE4_VACUOUS_STATEMENT")

    # Gate 2: Structural depth (>= min_tactics unique tactic lines & >= min_distinct_keywords verbs)
    tactic_lines = [ln.strip() for ln in cleaned.splitlines() if TACTIC_LINE_RE.match(ln)]
    unique_tactics = len(set(tactic_lines))
    tactic_keywords = {ln.split()[0] for ln in tactic_lines if ln.split()}
    if unique_tactics < min_tactics:
        reasons.append(f"GATE2_SHALLOW_PROOF (unique_tactics={unique_tactics} < {min_tactics})")
    if len(tactic_keywords) < min_distinct_keywords:
        reasons.append(
            f"GATE2_MONOTONIC_TACTIC_PADDING (distinct_keywords={len(tactic_keywords)} < {min_distinct_keywords})"
        )

    if reasons:
        return Lean4VerificationResult(
            passed=False,
            reasons=reasons,
            declarations=decls,
            unique_tactics=unique_tactics,
            kernel_checked=False,
        )

    # Gate 3: Real Lean-4 kernel check + #print axioms audit on every declaration
    lean_bin = lean_binary or find_lean_binary()
    if lean_bin is None:
        if not require_kernel:
            return Lean4VerificationResult(
                passed=True,
                reasons=[],
                declarations=decls,
                unique_tactics=unique_tactics,
                kernel_checked=False,
            )
        return Lean4VerificationResult(
            passed=False,
            reasons=["GATE3_LEAN4_NOT_INSTALLED (install elan/lean4 or pass require_kernel=False for static-only gates)"],
            declarations=decls,
            unique_tactics=unique_tactics,
            kernel_checked=False,
        )

    axiom_cmds = "\n".join(f"#print axioms {d}" for d in decls)
    harness = lean_code.rstrip() + "\n\n" + axiom_cmds + "\n"
    env = os.environ.copy()
    env["PATH"] = f"{lean_bin.parent}:{env.get('PATH', '')}"

    with tempfile.TemporaryDirectory(prefix="aethos_lean4_") as td:
        proof_file = Path(td) / "Proof.lean"
        proof_file.write_text(harness, encoding="utf-8")
        try:
            proc = subprocess.run(
                [str(lean_bin), str(proof_file)],
                capture_output=True,
                text=True,
                timeout=timeout_s,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return Lean4VerificationResult(
                passed=False,
                reasons=["GATE3_KERNEL_TIMEOUT"],
                declarations=decls,
                unique_tactics=unique_tactics,
                kernel_checked=True,
            )

        out = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if proc.returncode != 0:
            return Lean4VerificationResult(
                passed=False,
                reasons=["GATE3_KERNEL_COMPILE_FAIL"],
                declarations=decls,
                unique_tactics=unique_tactics,
                kernel_checked=True,
                output=out[-1500:],
            )

        all_axioms: set[str] = set()
        for decl in decls:
            m_no_ax = re.search(rf"'{re.escape(decl)}'\s+does not depend on any axioms", out)
            m_ax = re.search(rf"'{re.escape(decl)}'\s+depends on axioms:\s*\[([^\]]*)\]", out)
            if m_ax:
                all_axioms.update(a.strip() for a in m_ax.group(1).split(",") if a.strip())
            elif not m_no_ax:
                return Lean4VerificationResult(
                    passed=False,
                    reasons=[f"GATE3_AXIOMS_OUTPUT_MISSING:{decl}"],
                    declarations=decls,
                    unique_tactics=unique_tactics,
                    kernel_checked=True,
                    output=out[-1000:],
                )

        illegal = sorted(a for a in all_axioms if a not in ALLOWED_AXIOMS)
        if illegal:
            return Lean4VerificationResult(
                passed=False,
                reasons=[f"GATE3_ILLEGAL_AXIOMS:{illegal}"],
                declarations=decls,
                unique_tactics=unique_tactics,
                axioms=sorted(all_axioms),
                kernel_checked=True,
                output=out[-1000:],
            )

        return Lean4VerificationResult(
            passed=True,
            reasons=[],
            declarations=decls,
            unique_tactics=unique_tactics,
            axioms=sorted(all_axioms),
            kernel_checked=True,
        )
