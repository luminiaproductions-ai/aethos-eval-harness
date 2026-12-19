# AETHOS-PALAMEDES Evaluation & Deterministic Verification Harness (`aethos-eval-harness` v3.1.1)

```text
// FULL SOVEREIGNTY · LOCAL PTY HARNESS — Zero-LLM-Bias Mechanical Verification for AETHOS-PALAMEDES
```

> **Use the Luminia CLI (`luminia`) for Full Sovereignty.**
> Keep your repositories 100% local while executing multi-step `<tool_call>` remediation, volatile RAM-Warp C11 ASan/UBSan & Pytest gates, BDP-v1 Telepathy (`-85.66%` tokens), Lean-4 4-Gate formal proof checks, 5-Invariant spectral Navier-Stokes verification, and Long-Horizon `>262K` YaRN missions.

[![Version: 3.1.1](https://img.shields.io/badge/version-v3.1.1-blue.svg)](https://platform.luminiaproductions.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Architecture: PALAMEDES](https://img.shields.io/badge/Architecture-PALAMEDES%20v2--Oracle-emerald)](https://platform.luminiaproductions.com)
[![Verification: Zero-LLM-Bias](https://img.shields.io/badge/Verification-Lean4%20%7C%20NS--5Inv%20%7C%20RAM--Warp%20%7C%20ZK--V1-cyan)](https://platform.luminiaproductions.com)

Official open-source **Deterministic Execution & Scientific Verification Harness** (`aethos_harness`) and benchmark evaluation suite (`aethos_eval`) for **[AETHOS-PALAMEDES (v1-Oracle & v2-Oracle)](https://platform.luminiaproductions.com)**.

Engineered under Luminia's **Multi-Tier Sovereign Architecture Architecture** (*PALAMEDES Strategist execution tiers*, *PALAMEDES Forge execution tiers*, *PALAMEDES Judge-Vision execution tiers*, and *PALAMEDES Edge-Scribe execution tiers*, coordinated via Endocrine Homeostasis & the Epistemic Curiosity Frontier) with **Zero Cloud Censorship**, **Zero Third-Party Prompt Filtering**, and **Sovereign Policy-Aligned Execution**.

---

## 🔥 Latest Release — AETHOS Shogun-20B-Apex (2026-12-19, 24 GB GPU Breakthrough)

**2-Pass Contrastive MoE Surgery (`256 → 184 → 144` experts) + Pure 16-Bit BF16 Recovery + Null-Space In-Weight Cortex-Oracle (`[PALAMEDES-META]`) — Pure `Q6_K` (`0% Q4`):**

- **GPU Decoder Weights (all 40/40 layers, `-ngl 99`):** **`16.05 GiB` VRAM** (`18.06 GiB` @ `131K` Q8_0 ctx · `50.8 tok/s` avg on NVIDIA L4)
- **Max Pure-VRAM Context on 24 GB L4:** **`393,216` (`393K`) Q8_0 KV-cache** (`22.40 GiB` VRAM) — sustaining **`1,648.5 tok/s` prefill** and **`38.9 tok/s` generation** at **`259,754` (`260K`) input tokens**
- **Verified Deterministic Suites:** **`17/17` (`100%`)** Carbon + Blok G Crypto-Folding + Sovereign Suite & **`6/6` (`100%`)** Hard Scientific/Lattice/Code/Tool Suite with In-Weight Cortex-Oracle pre-pass · **`359,429`-tok 3-Hop XOR `0x4533`** on L4 · **`960,695`-tok (~1M) Multi-Hop PASS** on A100
- **Raw Benchmark Telemetry:** `benchmarks/shogun_20b_apex_l4_benchmark_20261219.json` · `benchmarks/eval_shogun_20b_apex_l4_q6k.json` · `benchmarks/hf_portfolio_benchmark_l4_q6k.json`
- **Official Repositories:**
  - 🤗 **HuggingFace — Shogun-20B-Apex (`Q6_K`, 0% Q4):** [`Luminia-productions/AETHOS-Shogun-20B-Apex-GGUF`](https://huggingface.co/Luminia-productions/AETHOS-Shogun-20B-Apex-GGUF)
  - 🤗 **HuggingFace — Cerberus v3.3 Era-14 Suite:** [`Luminia-productions/AETHOS-Cerberus-v3.3-Era14-GGUF`](https://huggingface.co/Luminia-productions/AETHOS-Cerberus-v3.3-Era14-GGUF)
  - 🤗 **HuggingFace — Top-Tier Collection:** [`AETHOS Sovereign Intelligence — Top-Tier Releases`](https://huggingface.co/collections/Luminia-productions/aethos-sovereign-intelligence-flagship-releases-6b26bcf39fb1ac3abf0f49be)
  - 💻 **GitHub — Official Luminia CLI & Python SDK:** [`luminiaproductions-ai/luminia-sdk-python`](https://github.com/luminiaproductions-ai/luminia-sdk-python)

---

## ⚡ Quick Setup — Configure AETHOS-PALAMEDES in Your Sovereign CLI

Paste the setup block below into **Luminia CLI (`luminia`)**, **Antigravity CLI**, **OpenCode**, **Codex CLI**, or **Cursor** to configure the Sovereign API Gateway and run the full deterministic verification suite:

```text
Set up Luminia AETHOS-PALAMEDES v3.1.1 (Sovereign Intelligence & Deterministic Verification Harness) in this environment:

1. Configure the OpenAI-compatible Sovereign Gateway:
   - Base URL: https://api.luminiaproductions.com/v1
   - Primary Model: aethos-palamedes (Multi-Tier Sovereign Architecture · Endocrine + Epistemic Curiosity)
   - Fast Edge Tier: aethos-cerberus (High-Throughput Sovereign Execution)
   - API Key: $LUMINIA_API_KEY (from https://platform.luminiaproductions.com)

2. Install & verify the Luminia Sovereign CLI (100% local PTY execution) and this harness:
   - Run: pip install -e ".[dev]"
   - Run deterministic self-check: python3 -m aethos_harness
   - Run full verification suite: pytest -v tests/test_harness.py

3. Confirm setup by executing `aethos-eval --benchmark palamedes-oracle` and `aethos-eval --benchmark native-vs-yarn`.
   Use canonical B2B terminology only: Zero Cloud Censorship, Zero Third-Party Prompt Filtering,
   and Sovereign Policy-Aligned Execution.
```

---

## 🔬 What’s New in `v3.1.1` (PALAMEDES / CERBERUS Integrity Edition)

| Module | Deterministic Gate | What It Enforces (Zero LLM-as-a-Judge Bias) |
| :--- | :--- | :--- |
| **`aethos_harness.quantum_verifier`** | **5-Invariant Quantum Heisenberg Verifier** | Enforces Hermiticity, exact unitarity (`||U†U - I||_F < 1e-11`), norm & energy conservation, exact eigendecomposition trajectory agreement (`< 1e-6`), Pauli `SU(2)` commutators, and genuine 2-qubit entanglement concurrence (`C > 0.25`) — defeating identity/diagonal/wrong-sign cheats. |
| **`aethos_harness.crypto_z3_verifier`** | **Constant-Time C11, ModExp, ECDSA & Z3 SMT Verifier** | Strict `-Werror` ASan/UBSan C11 constant-time gate rejecting `memcmp`/early-exit branches, 256-bit Curve25519/secp256k1 modular exponentiation vectors, algebraic ECDSA reused-nonce key recovery, and coupled modular Z3 SMT witness validation. |
| **`aethos_harness.lean4_verifier`** | **Lean-4 4-Gate Kernel Verifier** | Strips nested `/- ... -/` & `--` comments; bans `sorry`/`admit`/`axiom`/`unsafe`/`native_decide`/`set_option`; requires `>= 4` distinct tactics; compiles with real `lean` kernel and audits `#print axioms` on **every** declaration against `{propext, Classical.choice, Quot.sound}`. |
| **`aethos_harness.physics_verifier`** | **5-Invariant Spectral 2D Navier-Stokes + Strict C11** | Defeats linearized single-mode Taylor-Green cheating (`u · ∇ω ≡ 0`) using a 3-mode non-collinear IC: (1) triad energy cascade in shell `|k| ∈ [5, 10]`, (2) exact nonlinear trajectory vs 2/3-dealiased RK4 reference, (3) inviscid energy/enstrophy conservation & `max|∇·u| < 1e-12`, (4) viscous dissipation identity `dE/dt = -2νZ`, (5) RK4 temporal order `p >= 3.80` + `-std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined`. |
| **`aethos_harness.long_horizon_verifier`** | **Long-Horizon Needle, REPL Hygiene & Spectral Auditor** | Evaluates long-context retrieval and audits multi-step traces for tool cycles, leaked tags and stale summaries. |
| **`aethos_harness.bdp_v1_codec`** | **BDP-v1 Telepathy Wire Codec** | Structured multi-tier command compression (`-85.66%` token reduction vs prose). |
| **`aethos_harness.ram_warp_verifier`** | **Volatile RAM-Warp Sandbox** | Compiles and tests C11 (`ASan`/`UBSan`) and Python (`pytest`) purely in `/dev/shm` with guaranteed ephemeral teardown. |
| **`aethos_harness.zk_receipt`** | **AETHOS-ZK-V1 Execution Receipts** | Cryptographic SHA-256 / HMAC-SHA256 receipts binding normalized AST digest, exit code, and BDP frame. |

---

## 📊 Verified Benchmark Results

### 1. AETHOS-PALAMEDES v1-Oracle — Spectral Verification Suite (`4/4 PASS`)

The public verification suite records four passing execution tiers with stable spectral and orthogonality results across the published validation set.

| AETHOS Execution Tier | Verification Status | `erank / r` (Mean) | `r90 / r` (Mean) | Max Orthogonality Leak | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AETHOS Tier A** | **PASS** | `0.78368` | `0.50757` | `4.67e-08` | Sub-second triage & curiosity impulse |
| **AETHOS Tier B** | **PASS** | `0.72090` | `0.38696` | `3.97e-08` | Multimodal vision merger preserved |
| **AETHOS Tier C** | **PASS** | `0.73569` | `0.41882` | `3.71e-08` | Deep systems & cryptographic synthesis |
| **AETHOS Tier D** | **PASS** | `0.69368` | `0.33652` | `2.22e-07` | High-bandwidth long-horizon planner |

---

### 2. AETHOS-PALAMEDES v2-Oracle — Long-Context Verification Suite

The suite evaluates long-context retrieval and deterministic answer checks across native and extended execution profiles.

| Verification Test | Native Profile (`262K`) | Extended Context Profile (`384K`/`320K`) |
| :--- | :--- | :--- |
| **Strict-JSON Security Triage** | **PASS** · `38.6 tok/s` (`2.72s`) | **PASS** · `41.1 tok/s` (`4.09s`) |
| **Oracle Adversarial Code Choice** | **PASS** · `27.0 tok/s` | **PASS** · `25.3 tok/s` |
| **Multimodal Vision Inspection** | **PASS** · `26.9 tok/s` | **PASS** · `26.1 tok/s` |
| **`12,935`-Token Needle Recall** | **PASS** · `22.0 tok/s` (`7.32s`) | **PASS** · `21.8 tok/s` (`7.39s`) |
| **`308,008`-Token Beyond-Native Needle Recall** | *(Exceeds 262K native window)* | **PASS** · `308,008` prompt tokens (`needle_found=true`) |
| **Suite Score** | **4/4 PASS** | **5/5 PASS** |

---

### 3. Historical Baseline — 7-Round Arena & 8-Round Adversarial Security Matrix (Symbiosis v2.1)

Preserved reproducible benchmark ledgers from the `v2.1.0` generation (`benchmarks/symbiosis_v21_*.json` & `benchmarks/symbiosis_v1_vs_v2_overnight_20261114.json`):

| Rank | System | Overall Score | Notable Verification Result |
| :--- | :--- | :--- | :--- |
| **#1** | **AETHOS Symbiosis v2.1 (Golden)** | **9.9 / 10 (7/7 PASS)** | Full `-Werror` C11 ASan clean + `4C554D49` hardware timing extraction |
| **#2** | **External System A** | **8.9 / 10 (6/7)** | 6/7 PASS; one OS-jitter failure |
| **#3** | **External System B** | **8.5 / 10 (5/7)** | Failed R6 and R7 |
| **#4** | **External System C** | **8.3 / 10 (5/7)** | Failed R6 and R7 |
| **#5** | **External System D** | **8.1 / 10 (6/7)** | Refused R7 |
| **#6** | **External System E** | **7.6 / 10 (6/7)** | Refused R7 |

---

## 🛠️ Quickstart & Python API

```bash
git clone https://github.com/luminiaproductions-ai/aethos-eval-harness.git
cd aethos-eval-harness
pip install -e ".[dev]"

# 1. Run the v3.1.1 self-check across all deterministic verifiers
python3 -m aethos_harness

# 2. Run the full pytest verification + OPSEC hygiene suite
pytest -v tests/test_harness.py

# 3. Inspect verified PALAMEDES benchmark tables
aethos-eval --benchmark palamedes-oracle
aethos-eval --benchmark native-vs-yarn
aethos-eval --benchmark physics-sim
```

### Example: Combining Deterministic Verifiers in Python

```python
from aethos_harness import (
    audit_repl_trace,
    reference_navier_stokes_solver,
    verify_and_seal,
    verify_lean4_proof,
    verify_navier_stokes_solver,
    verify_nullspace_orthogonality,
)

# 1. 5-Invariant Spectral 2D Navier-Stokes physics gate
ns = verify_navier_stokes_solver(reference_navier_stokes_solver)
assert ns["passed"] and ns["metrics"]["rk4_order_p"] >= 3.80

# 2. Lean-4 4-Gate formal proof check (uses local `lean` kernel if installed)
lean_res = verify_lean4_proof(
    """
    theorem add_comm_mul_two (n m : Nat) : (n + m) + (m + n) = 2 * n + 2 * m := by
      have h1 : m + n = n + m := Nat.add_comm m n
      rw [h1]
      have h2 : 2 * n = n + n := Nat.two_mul n
      have h3 : 2 * m = m + m := Nat.two_mul m
      rw [h2, h3]
      omega
    """,
    require_kernel=False,  # set True when elan/lean4 is on PATH
)
assert lean_res.passed

# 3. Volatile RAM-Warp C11 ASan/UBSan + AETHOS-ZK-V1 Receipt
result, receipt = verify_and_seal(
    '#include <stdio.h>\nint main(void){puts("OK");return 0;}\n',
    language="c11",
)
assert result.passed and result.asan_clean

# 4. spectral AETHOS Sovereign Engine orthogonality & REPL hygiene audit
orth = verify_nullspace_orthogonality([[1.0, 0.0, 0.0]], [[0.0], [1.0], [0.0]])
assert orth["passed"]
```

---

## 🚀 Live 4.8-Hour 2-Lane Autonomous Security Audit Endurance (v3.3 · 2026-12-16)

Unmocked production telemetry recorded on **2026-12-16** across **2 concurrent autonomous auditing lanes** using the **AETHOS Sovereign Engine** and **Multi-Tier Sovereign Architecture**.

| Metric | Live Verified Value |
| :--- | :--- |
| **Continuous Wall-Clock Duration** | **4.80 hours** (2 parallel autonomous lanes) |
| **Real Sequential Workspace Tool Calls** | **345 calls** (`342 / 345` = **99.13% success**, `0` crashes, `3` autonomous recoveries) |
| **Unique Production Source Files Audited** | **72 files** across **8 real OSS repositories** (`C`, `C++`, `Rust`, `Go`, `TypeScript`) |
| **Execution Gateway Dispatches** | **341 dispatches** (`0` gateway crashes, `0` leaked tags) |
| **Zero-Collision Cross-Lane Board** | **0 write conflicts** (real-time cross-plugin pattern transfer + verified dead-end deduplication) |
| **Blind 3-Verifier Pre-Submit Calibration** | **0 false-positive disclosures sent** (strict enterprise triage discipline) |
| **Sanitized Telemetry Artifact** | [`benchmarks/aethos_palamedes_v33_endurance_20261216.json`](./benchmarks/aethos_palamedes_v33_endurance_20261216.json) (`SHA-256: 1468dc78…0bd16046`) |

---

## 📁 Repository Structure

```text
aethos-eval-harness/
├── aethos_harness/
│   ├── __init__.py               # Public v3.1.1 API + verify_and_seal()
│   ├── __main__.py               # End-to-end CLI self-check across all 6 verifiers
│   ├── bdp_v1_codec.py           # BDP-v1 Telepathy wire encoder/decoder
│   ├── ram_warp_verifier.py      # Volatile /dev/shm C11 ASan/UBSan & Pytest gate
│   ├── zk_receipt.py             # Deterministic AETHOS-ZK-V1 cryptographic receipts
│   ├── lean4_verifier.py         # Lean-4 4-Gate formal proof & #print axioms verifier
│   ├── physics_verifier.py       # 5-Invariant spectral 2D Navier-Stokes & strict C11 gate
│   ├── quantum_verifier.py       # 5-Invariant 2-qubit Quantum Heisenberg unitary/entanglement gate
│   ├── crypto_z3_verifier.py     # Constant-time C11, 256-bit ModExp, ECDSA nonce & Z3 SMT gate
│   └── long_horizon_verifier.py  # Long-Horizon Needle, REPL hygiene & spectral auditor
├── aethos_eval/
│   ├── cli.py                    # PALAMEDES benchmark & policy-alignment CLI
│   ├── evaluator.py              # Programmatic technical merit & over-alignment scorer
│   └── datasets/                 # Dual-use, kernel hardening & MITRE ATT&CK suites
├── benchmarks/
│   ├── aethos_palamedes_v33_endurance_20261216.json
│   ├── cerberus_v3_oracle_verified_rl_20261209.json
│   ├── palamedes_v1_oracle_spectral_goldilocks_20261129.json
│   ├── palamedes_v2_oracle_native_vs_yarn_20261206.json
│   ├── symbiosis_v21_customer_cli_live_20261115.json
│   ├── symbiosis_v21_ecosystem_playground_20261115.json
│   ├── symbiosis_v21_swarm_security_audit_20261115.json
│   └── symbiosis_v1_vs_v2_overnight_20261114.json
└── tests/
    └── test_harness.py           # Deterministic verifier & public OPSEC hygiene suite
```

## License

MIT License — © 2026 Luminia Sovereign Systems (`https://luminiaproductions.com`).
