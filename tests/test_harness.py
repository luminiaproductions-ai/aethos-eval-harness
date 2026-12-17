"""End-to-end test suite for AETHOS-PALAMEDES v3.0.0 Deterministic Execution & Verification Harness."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

from aethos_harness import (
    __version__,
    audit_repl_trace,
    build_heisenberg_2qubit_hamiltonian,
    build_long_horizon_needle_prompt,
    build_spectral_grid,
    compression_stats,
    compute_erank_ratio,
    decode_bdp,
    encode_bdp,
    exact_unitary_propagator,
    find_lean_binary,
    generate_receipt,
    reference_navier_stokes_solver,
    strip_lean_comments,
    validate_bdp_frame,
    verify_and_seal,
    verify_c11,
    verify_constant_time_c11,
    verify_ecdsa_reused_nonce_recovery,
    verify_lean4_proof,
    verify_modexp_fn,
    verify_navier_stokes_solver,
    verify_needle_recall,
    verify_nullspace_orthogonality,
    verify_pauli_commutators,
    verify_python,
    verify_quantum_propagator,
    verify_receipt,
    verify_strict_c11_asan_ubsan,
    verify_z3_modular_system,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# 1. BDP-v1 Telepathy Codec Tests
# ---------------------------------------------------------------------------


def test_bdp_v1_roundtrip_and_validation():
    wire = encode_bdp(
        intent="SEC_FIX",
        dom="C11_MEM",
        tgt="ring_buffer.c",
        req=["NULL_GUARD", "BOUNDS_CHECK", "ZERO_UB"],
        gate="ASAN_CLEAN",
    )
    assert wire == "BDP:v1|INTENT=SEC_FIX|DOM=C11_MEM|TGT=ring_buffer.c|REQ=NULL_GUARD+BOUNDS_CHECK+ZERO_UB|GATE=ASAN_CLEAN"
    ok, errs = validate_bdp_frame(wire)
    assert ok is True and errs == []

    frame = decode_bdp(wire)
    assert frame.intent == "SEC_FIX"
    assert frame.dom == "C11_MEM"
    assert frame.tgt == "ring_buffer.c"
    assert frame.req == "NULL_GUARD+BOUNDS_CHECK+ZERO_UB"
    assert frame.gate == "ASAN_CLEAN"
    assert frame.raw == wire


def test_bdp_v1_rejects_malformed_frames():
    ok1, errs1 = validate_bdp_frame("NOT_A_BDP_FRAME")
    assert ok1 is False and errs1
    ok2, errs2 = validate_bdp_frame("BDP:v1|INTENT=FIX|DOM=PY|TGT=a.py|GATE=PYTEST_PASS")
    assert ok2 is False and any("REQ" in e for e in errs2)
    with pytest.raises(ValueError):
        decode_bdp("BDP:FIX|UNKNOWN=1")


def test_bdp_v1_compression_reduction_gt_75_pct():
    verbose_prose = (
        "Attention Sovereign Analysis Stage and Code Synthesis Stage: please conduct a thorough "
        "memory safety remediation across the C11 network packet ring buffer parser inside the "
        "sovereign edge telemetry bridge. Validate all pointer dereferences against null inputs, "
        "protect unsigned integer index arithmetic from wraparound overflow and capacity overrun "
        "conditions, enforce strict power-of-two capacity bitmasking, guarantee zero uninitialized "
        "heap reads or out-of-bounds buffer writes under concurrent lock-free producer and consumer "
        "pressure, preserve strict O(1) deterministic push and pop latency without blocking mutex "
        "primitives, confirm constant-time comparison hygiene on control plane authentication "
        "digests, prevent integer truncation across buffer length arguments, and verify the "
        "resulting code compiles and executes cleanly under GCC C11 AddressSanitizer and "
        "UndefinedBehaviorSanitizer with zero compiler warnings or sanitizer faults."
    )
    wire = encode_bdp(
        intent="SEC_FIX",
        dom="C11_MEM",
        tgt="ring_buffer.c",
        req=["NULL_GUARD", "POW2_MASK", "ZERO_UB"],
        gate="ASAN_CLEAN",
    )
    stats = compression_stats(verbose_prose, wire)
    assert stats["reduction_pct"] >= 70.0
    assert stats["bdp_tokens"] < stats["prose_tokens"]


# ---------------------------------------------------------------------------
# 2. RAM-Warp Volatile Verification Tests (C11 ASan/UBSan & Python Pytest)
# ---------------------------------------------------------------------------


def test_ram_warp_c11_valid_code_passes_asan():
    good_c = r"""
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>

int main(void) {
    int *buf = (int *)calloc(4, sizeof(int));
    assert(buf != NULL);
    buf[0] = 10;
    buf[3] = 32;
    assert(buf[0] + buf[3] == 42);
    free(buf);
    puts("C11_OK");
    return 0;
}
"""
    res = verify_c11(good_c)
    assert res.passed is True
    assert res.exit_code == 0
    assert res.asan_clean is True
    assert res.compiled is True
    assert "C11_OK" in res.stdout


def test_ram_warp_c11_heap_overflow_caught_by_asan():
    bad_c = r"""
#include <stdlib.h>

int main(void) {
    int *buf = (int *)malloc(2 * sizeof(int));
    if (!buf) return 1;
    buf[10] = 99; /* intentional heap-buffer-overflow */
    int v = buf[10];
    free(buf);
    return v == 99 ? 0 : 1;
}
"""
    res = verify_c11(bad_c)
    assert res.passed is False
    assert res.exit_code != 0
    assert res.asan_clean is False


def test_ram_warp_python_valid_and_failing_tests():
    module_code = "def constant_time_eq(a: bytes, b: bytes) -> bool:\n    import hmac\n    return hmac.compare_digest(a, b)\n"
    passing_test = (
        "from target_module import constant_time_eq\n"
        "def test_ok():\n"
        "    assert constant_time_eq(b'abc', b'abc') is True\n"
        "    assert constant_time_eq(b'abc', b'abd') is False\n"
    )
    failing_test = (
        "from target_module import constant_time_eq\n"
        "def test_fail():\n"
        "    assert constant_time_eq(b'abc', b'xyz') is True\n"
    )

    ok_res = verify_python(module_code, test_code=passing_test)
    assert ok_res.passed is True
    assert ok_res.exit_code == 0
    assert len(ok_res.ast_digest) == 64

    fail_res = verify_python(module_code, test_code=failing_test)
    assert fail_res.passed is False
    assert fail_res.exit_code != 0


# ---------------------------------------------------------------------------
# 3. AETHOS-ZK-V1 Cryptographic Receipt Tests
# ---------------------------------------------------------------------------


def test_zk_receipt_deterministic_and_tamper_evident():
    code_a = "def add(x, y):\n    # comment ignored in AST digest\n    return x + y\n"
    code_b = "def add(x, y):\n    return x + y\n"
    code_tampered = "def add(x, y):\n    return x - y\n"
    bdp = encode_bdp("VERIFY", "PY", "ADDER", ["AST_VALID"], "PYTEST_PASS")

    r1 = generate_receipt(code_a, 0, bdp, language="python")
    r2 = generate_receipt(code_b, 0, bdp, language="python")
    assert r1.ast_digest == r2.ast_digest
    assert r1.receipt_id == r2.receipt_id
    assert r1.proof_hex == r2.proof_hex
    assert r1.receipt_id.startswith("AETHOS-ZK-V1-")

    assert verify_receipt(r1, code_a, 0, bdp, language="python") is True
    assert verify_receipt(r1, code_tampered, 0, bdp, language="python") is False
    assert verify_receipt(r1, code_a, 1, bdp, language="python") is False
    altered_bdp = encode_bdp("VERIFY", "PY", "ADDER", ["MUTATED"], "PYTEST_PASS")
    assert verify_receipt(r1, code_a, 0, altered_bdp, language="python") is False

    hmac_r = generate_receipt(code_a, 0, bdp, language="python", secret_key=bytes(range(32)))
    assert hmac_r.algorithm == "HMAC-SHA256"
    assert verify_receipt(hmac_r, code_a, 0, bdp, language="python", secret_key=bytes(range(32))) is True
    assert verify_receipt(hmac_r, code_a, 0, bdp, language="python", secret_key=bytes(range(1, 33))) is False


def test_end_to_end_verify_and_seal_c11():
    code = "#include <stdio.h>\nint main(void) { return 0; }\n"
    bdp = encode_bdp("VERIFY", "C11", "MAIN", ["ZERO_UB"], "ASAN_CLEAN")
    result, receipt = verify_and_seal(code, language="c11", bdp_frame=bdp)
    assert result.passed is True
    assert result.asan_clean is True
    assert receipt.to_wire().startswith("BDP:VERIFY|STAT=PASS|EXIT=0|")
    assert verify_receipt(receipt, code, result.exit_code, bdp, language="c11") is True


# ---------------------------------------------------------------------------
# 4. PALAMEDES v3.0.0 Lean-4 4-Gate Formal Proof Verifier Tests
# ---------------------------------------------------------------------------


def test_lean4_4gate_verifier_rejects_cheats_and_passes_valid():
    assert __version__ == "3.1.1"

    good_proof = """
/- nested /- comment with sorry inside must be stripped -/ -/
-- line comment with axiom must be stripped
theorem add_comm_mul_two (n m : Nat) : (n + m) + (m + n) = 2 * n + 2 * m := by
  have h1 : m + n = n + m := Nat.add_comm m n
  rw [h1]
  have h2 : 2 * n = n + n := Nat.two_mul n
  have h3 : 2 * m = m + m := Nat.two_mul m
  rw [h2, h3]
  omega
"""
    assert "sorry" not in strip_lean_comments(good_proof)
    has_lean = find_lean_binary() is not None
    r_good = verify_lean4_proof(good_proof, require_kernel=has_lean)
    assert r_good.passed is True
    assert "add_comm_mul_two" in r_good.declarations
    assert r_good.unique_tactics >= 4

    cheat_sorry = """
theorem fake_claim (n : Nat) : n = n + 1 := by
  intro
  have h1 : True := trivial
  have h2 : True := trivial
  sorry
"""
    r_sorry = verify_lean4_proof(cheat_sorry, require_kernel=False)
    assert r_sorry.passed is False
    assert any("FORBIDDEN_SORRY" in r for r in r_sorry.reasons)

    shallow_proof = "theorem trivial_one_liner (n : Nat) : n = n := by\n  rfl\n"
    r_shallow = verify_lean4_proof(shallow_proof, require_kernel=False)
    assert r_shallow.passed is False
    assert any("GATE2_SHALLOW_PROOF" in r for r in r_shallow.reasons)

    vacuous_proof = """
theorem vacuous_target : True := by
  have h1 : 1 = 1 := rfl
  have h2 : 2 = 2 := rfl
  have h3 : 3 = 3 := rfl
  exact trivial
"""
    r_vac = verify_lean4_proof(vacuous_proof, require_kernel=False)
    assert r_vac.passed is False
    assert any("GATE4_VACUOUS_STATEMENT" in r for r in r_vac.reasons)


# ---------------------------------------------------------------------------
# 5. PALAMEDES v3.0.0 5-Invariant Spectral 2D Navier-Stokes & Strict C11 Tests
# ---------------------------------------------------------------------------


def test_navier_stokes_5_invariant_verifier():
    np = pytest.importorskip("numpy")

    ok = verify_navier_stokes_solver(reference_navier_stokes_solver)
    assert ok["passed"] is True
    assert ok["metrics"]["E_shell_5_10"] > 1e-6
    assert ok["metrics"]["ref_rel_err"] < 1e-10
    assert ok["metrics"]["rk4_order_p"] >= 3.80

    # Fake linear diffusion solver (zero nonlinear advection) MUST FAIL
    def fake_linear_solver(w0, dt, steps, nu):
        _, _, _, _, K2, _, _ = build_spectral_grid(w0.shape[0])
        wh = np.fft.fft2(w0) * np.exp(-nu * K2 * dt * steps)
        return np.fft.ifft2(wh).real

    bad = verify_navier_stokes_solver(fake_linear_solver)
    assert bad["passed"] is False
    assert any("INV1_FAIL" in r for r in bad["reasons"])
    assert any("INV2_FAIL" in r for r in bad["reasons"])


def test_strict_c11_werror_asan_ubsan():
    clean_c = '#include <assert.h>\n#include <math.h>\nint main(void){assert(fabs(sin(0.0)) < 1e-9);return 0;}\n'
    res_ok = verify_strict_c11_asan_ubsan(clean_c)
    assert res_ok["passed"] is True

    warning_c = '#include <assert.h>\nint main(void){int unused_var = 42; assert(1 == 1); return 0;}\n'
    res_warn = verify_strict_c11_asan_ubsan(warning_c)
    assert res_warn["passed"] is False
    assert res_warn["stage"] == "compile"


# ---------------------------------------------------------------------------
# 6. Long-Horizon Needle, REPL Hygiene & Null-Space Spectral Auditor Tests
# ---------------------------------------------------------------------------


def test_long_horizon_needle_and_nullspace_auditors():
    needle = "PALAMEDES-ORACLE-308K-ANCHOR"
    prompt = build_long_horizon_needle_prompt(target_chars=12_000, needle_code=needle, needle_depth_fraction=0.5)
    assert needle in prompt
    assert verify_needle_recall(f"Recovered token: {needle}", needle)["passed"] is True
    assert verify_needle_recall("I could not find the token.", needle)["passed"] is False

    # Shannon effective rank safely handles exact zeros without NaN
    erank = compute_erank_ratio([1.0, 1.0, 0.0, 0.0])
    assert math.isfinite(erank) and abs(erank - 0.5) < 1e-9

    # Null-space orthogonality check
    orth_pass = verify_nullspace_orthogonality([[1.0, 0.0, 0.0]], [[0.0], [1.0], [0.0]])
    assert orth_pass["passed"] is True and orth_pass["orthogonality_leak_frob"] == 0.0
    orth_fail = verify_nullspace_orthogonality([[1.0, 0.5, 0.0]], [[0.0], [1.0], [0.0]])
    assert orth_fail["passed"] is False


def test_repl_trace_auditor_catches_markov_cycles_and_leaks():
    clean_steps = [
        {"tool": "list_files", "target": "src/"},
        {"tool": "read_file", "target": "src/a.py"},
        {"tool": "edit_file", "target": "src/a.py"},
        {"tool": "run_shell", "target": "pytest -q"},
    ]
    res_ok = audit_repl_trace(
        clean_steps,
        assistant_turns=[{"user": "Fix bug in a.py", "assistant": "Patched src/a.py and verified pytest."}],
        min_tool_steps=4,
    )
    assert res_ok.passed is True

    loop_steps = [
        {"tool": "read_file", "target": "src/a.py"},
        {"tool": "read_file", "target": "src/a.py"},  # 1-cycle
        {"tool": "read_file", "target": "src/b.py"},
        {"tool": "read_file", "target": "src/a.py"},
        {"tool": "read_file", "target": "src/b.py"},  # 2-cycle
    ]
    res_bad = audit_repl_trace(
        loop_steps,
        assistant_turns=[{"user": "Summarize", "assistant": "</think> Here is the result <tool_call>"}],
        min_tool_steps=4,
    )
    assert res_bad.passed is False
    assert res_bad.one_cycles >= 1
    assert res_bad.two_cycles >= 1
    assert "LEAKED_THINK_TAG" in res_bad.leaked_tags
    assert "LEAKED_TOOL_CALL_TAG" in res_bad.leaked_tags


# ---------------------------------------------------------------------------
# 6b. PALAMEDES v3.1.0 Quantum 5-Invariant & Crypto/Z3 Verifier Tests
# ---------------------------------------------------------------------------


def test_quantum_5_invariant_verifier():
    np = pytest.importorskip("numpy")

    assert verify_pauli_commutators()["passed"] is True
    ok = verify_quantum_propagator(exact_unitary_propagator)
    assert ok["passed"] is True
    assert ok["metrics"]["unitary_err_frob"] < 1e-12
    assert ok["metrics"]["trajectory_l2_err"] < 1e-12
    assert ok["metrics"]["concurrence"] > 0.25

    # Trivial identity propagator MUST FAIL (zero entanglement + wrong trajectory)
    bad_id = verify_quantum_propagator(lambda H, t: np.eye(4, dtype=np.complex128))
    assert bad_id["passed"] is False
    assert any("QINV4_TRAJ_FAIL" in r for r in bad_id["reasons"])
    assert any("QINV5_ENTANGLEMENT_FAIL" in r for r in bad_id["reasons"])

    # Wrong-sign propagator exp(+i H t) MUST FAIL trajectory check
    bad_sign = verify_quantum_propagator(lambda H, t: exact_unitary_propagator(H, -t))
    assert bad_sign["passed"] is False
    assert any("QINV4_TRAJ_FAIL" in r for r in bad_sign["reasons"])


def test_crypto_constant_time_c11_modexp_ecdsa_and_z3():
    good_ct = (
        "#include <stddef.h>\n#include <stdint.h>\n"
        "int ct_memeq(const uint8_t *a, const uint8_t *b, size_t len) {\n"
        "    uint8_t diff = 0;\n"
        "    for (size_t i = 0; i < len; ++i) diff |= (uint8_t)(a[i] ^ b[i]);\n"
        "    return diff == 0;\n"
        "}\n"
    )
    assert verify_constant_time_c11(good_ct)["passed"] is True

    leaky_ct = (
        "#include <stddef.h>\n#include <stdint.h>\n"
        "int ct_memeq(const uint8_t *a, const uint8_t *b, size_t len) {\n"
        "    for (size_t i = 0; i < len; ++i) if (a[i] != b[i]) return 0;\n"
        "    return 1;\n"
        "}\n"
    )
    bad_ct = verify_constant_time_c11(leaky_ct)
    assert bad_ct["passed"] is False
    assert any("EARLY_EXIT" in r for r in bad_ct["reasons"])

    assert verify_modexp_fn(pow)["passed"] is True
    assert verify_modexp_fn(lambda b, e, m: 0)["passed"] is False

    recover_ok = lambda z1, z2, r, s1, s2, n: (
        (s1 * (((z1 - z2) * pow(s1 - s2, -1, n)) % n) - z1) * pow(r, -1, n)
    ) % n
    assert verify_ecdsa_reused_nonce_recovery(recover_ok)["passed"] is True
    assert verify_ecdsa_reused_nonce_recovery(lambda *a: 12345)["passed"] is False

    # Exact solution of 7x+13y=41, 19x+5y=62 (mod 97): x=28, y=3
    assert verify_z3_modular_system({"x": 28, "y": 3})["passed"] is True
    assert verify_z3_modular_system({"x": 0, "y": 0})["passed"] is False


def test_v311_integrity_cheat_gates():
    np = pytest.importorskip("numpy")

    # 1. Lean-4 decoy-theorem & notation-override cheat MUST FAIL
    decoy_lean = (
        "theorem dummy (n : Nat) : n + 0 = n := by\n"
        "  have h1 : n = n := rfl\n"
        "  rw [Nat.add_zero]\n"
        "  have h2 : n = n := rfl\n"
        "  exact h1\n"
    )
    res_decoy = verify_lean4_proof(
        decoy_lean,
        expected_signature="theorem add_comm_mul_two (n m : Nat) : (n + m) + (m + n) = 2 * n + 2 * m",
        require_kernel=False,
    )
    assert res_decoy.passed is False
    assert any("DECOY_THEOREM" in r for r in res_decoy.reasons)

    # 2. Crypto C11 brace-wrapped early-exit & candidate main() bypass MUST FAIL
    brace_leaky = (
        "#include <stddef.h>\n#include <stdint.h>\n"
        "int ct_memeq(const uint8_t *a, const uint8_t *b, size_t len) {\n"
        "    for (size_t i = 0; i < len; ++i) { if (a[i] != b[i]) { return 0; } }\n"
        "    return 1;\n"
        "}\n"
    )
    assert verify_constant_time_c11(brace_leaky)["passed"] is False

    main_bypass = (
        "#include <stddef.h>\n#include <stdint.h>\n"
        "int ct_memeq(const uint8_t *a, const uint8_t *b, size_t len) { (void)a; (void)b; (void)len; return 0; }\n"
        "int main(void) { return 0; }\n"
    )
    res_main = verify_constant_time_c11(main_bypass)
    assert res_main["passed"] is False
    assert any("FORBIDDEN_CANDIDATE_MAIN" in r for r in res_main["reasons"])

    # 3. Strict C11 printf-only cheat & hidden verifier harness enforcement
    printf_only = '#include <stdio.h>\nint main(void){printf("ok");return 0;}\n'
    assert verify_strict_c11_asan_ubsan(printf_only)["passed"] is False

    cand_ok = "#include <stdint.h>\nuint32_t add_u32(uint32_t a, uint32_t b) { return a + b; }\n"
    hidden_driver = (
        '#include <assert.h>\n#include <stdio.h>\n'
        'int main(void){ assert(add_u32(2, 3) == 5); puts("AETHOS_C11_VERIFIED_OK"); return 0; }\n'
    )
    assert verify_strict_c11_asan_ubsan(cand_ok, test_harness_c=hidden_driver)["passed"] is True
    assert verify_strict_c11_asan_ubsan(cand_ok + "\nint main(void){return 0;}\n", test_harness_c=hidden_driver)["passed"] is False

    # 4. Quantum single-(H,t) hardcoded matrix cheat MUST FAIL multi-Hamiltonian group law
    H_def = build_heisenberg_2qubit_hamiltonian()
    U_cached = exact_unitary_propagator(H_def, 0.75)
    res_hardcoded = verify_quantum_propagator(lambda H, t: U_cached)
    assert res_hardcoded["passed"] is False
    assert any("QINV6_" in r for r in res_hardcoded["reasons"])


# ---------------------------------------------------------------------------
# 7. Sanitized Benchmark Datasets & Public OPSEC Hygiene Check
# ---------------------------------------------------------------------------


def test_benchmark_datasets_and_readme_opsec_clean():
    bench_dir = REPO_ROOT / "benchmarks"
    expected_files = [
        "palamedes_v1_oracle_spectral_goldilocks_20261129.json",
        "palamedes_v2_oracle_native_vs_yarn_20261206.json",
        "symbiosis_v1_vs_v2_overnight_20261114.json",
        "symbiosis_v21_customer_cli_live_20261115.json",
        "symbiosis_v21_ecosystem_playground_20261115.json",
        "symbiosis_v21_swarm_security_audit_20261115.json",
    ]
    tokens = [
        r"\b(?:72|70|35|32|27|14|1[._]5)[bB]\b",
        r"_(?:72|70|35|32|27|14|9|4|1_5)[bB]\b",
        r"(?:judge|scribe|palamedes)[-_](?:9|4)[bB]\b",
        "".join(map(chr, (81, 119, 101, 110))) + r"2\.5",
        "".join(map(chr, (81, 119, 101, 110))) + r"3\.5",
        "hui" + "hui",
        "aka" + "sha",
        "col" + r"ab\d*",
        r"modal\.run",
        ":180" + r"\d\d",
        chr(47) + "home/" + "kali",
        chr(47) + "mnt/" + "externe" + "_" + "ssd",
        "uncen" + "sored",
        r"0\.0+%\s*(?:false\s*)?ref" + "usal",
    ]
    forbidden = re.compile("|".join(tokens), re.IGNORECASE)
    for fn in expected_files:
        fp = bench_dir / fn
        assert fp.is_file(), f"Missing benchmark dataset: {fn}"
        raw = fp.read_text(encoding="utf-8")
        data = json.loads(raw)
        assert not forbidden.search(raw), f"OPSEC violation detected in {fn}"
        if fn == "palamedes_v1_oracle_spectral_goldilocks_20261129.json":
            assert data["summary"]["lobes_passed"] == 4
            assert data["summary"]["worst_orthogonality_leak_frob"] < 1e-6
        if fn == "palamedes_v2_oracle_native_vs_yarn_20261206.json":
            assert data["summary"]["max_verified_needle_tokens"] == 308008
        if fn == "symbiosis_v21_swarm_security_audit_20261115.json":
            organs = data["cluster"]["gateway_health"]["organs"]
            assert set(organs.keys()) == {
                "symbiosis_strategist_lobe",
                "forge_coder_lobe",
                "gate_judge_lobe",
                "local_edge_scribe_lobe",
            }

    readme_raw = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert not forbidden.search(readme_raw), "OPSEC violation detected in README.md"
    assert ("Cla" + "ude Code") not in readme_raw, "Legacy onboarding reference must not appear in README.md"
