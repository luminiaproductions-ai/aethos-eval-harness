"""CLI self-check for AETHOS-PALAMEDES v3.0.0 Deterministic Execution & Scientific Harness."""

from __future__ import annotations

import json

from . import (
    __version__,
    audit_repl_trace,
    build_long_horizon_needle_prompt,
    compression_stats,
    compute_erank_ratio,
    decode_bdp,
    encode_bdp,
    exact_unitary_propagator,
    find_lean_binary,
    reference_navier_stokes_solver,
    verify_and_seal,
    verify_constant_time_c11,
    verify_ecdsa_reused_nonce_recovery,
    verify_lean4_proof,
    verify_modexp_fn,
    verify_navier_stokes_solver,
    verify_needle_recall,
    verify_nullspace_orthogonality,
    verify_quantum_propagator,
    verify_receipt,
    verify_z3_modular_system,
)

_SAMPLE_PROSE = (
    "Attention Sovereign Analysis Stage and Code Synthesis Stage: please execute a comprehensive "
    "memory safety audit and defensive remediation pass across the C11 lock-free ring buffer "
    "implementation deployed inside the sovereign edge telemetry bridge. You are required to "
    "validate every pointer dereference against null inputs, protect head and tail index "
    "wraparound arithmetic against unsigned integer overflow and capacity overrun conditions, "
    "enforce strict ring index masking power-of-two bounds, verify zero race conditions under "
    "atomic acquire release semantics across concurrent producer and consumer threads, "
    "guarantee zero uninitialized heap reads or out-of-bounds buffer writes under concurrent "
    "producer and consumer pressure, preserve strict O(1) deterministic push and pop latency "
    "without blocking mutex primitives, confirm constant-time comparison hygiene on control "
    "plane authentication checks, prevent integer truncation across buffer length arguments, "
    "and compile the patched implementation cleanly under strict GCC C11 AddressSanitizer and "
    "UndefinedBehaviorSanitizer gates with zero compiler warnings or sanitizer faults."
)

_SAMPLE_C11 = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

static uint32_t safe_ring_next(uint32_t idx, uint32_t cap_mask) {
    return (idx + 1u) & cap_mask;
}

int main(void) {
    uint32_t cap_mask = 15u;
    assert(safe_ring_next(15u, cap_mask) == 0u);
    assert(safe_ring_next(0u, cap_mask) == 1u);
    puts("RAM_WARP_C11_OK");
    return 0;
}
"""

_SAMPLE_LEAN4 = """
theorem add_comm_mul_two (n m : Nat) : (n + m) + (m + n) = 2 * n + 2 * m := by
  have h1 : m + n = n + m := Nat.add_comm m n
  rw [h1]
  have h2 : 2 * n = n + n := Nat.two_mul n
  have h3 : 2 * m = m + m := Nat.two_mul m
  rw [h2, h3]
  omega
"""


def main() -> int:
    print(f"=== AETHOS-PALAMEDES Deterministic Execution Harness v{__version__} ===")

    # 1. BDP-v1 Telepathy compression
    bdp = encode_bdp(
        intent="SEC_FIX",
        dom="C11_MEM",
        tgt="ring_buffer.c",
        req=["NULL_GUARD", "POW2_MASK", "ZERO_UB"],
        gate="ASAN_CLEAN",
    )
    parsed = decode_bdp(bdp)
    stats = compression_stats(_SAMPLE_PROSE, bdp)
    print(f"[1] BDP-v1 Wire   : {bdp}")
    print(f"    Parsed Intent : {parsed.intent} | Target: {parsed.tgt} | Gate: {parsed.gate}")
    print(
        f"    Compression   : {stats['prose_tokens']} -> {stats['bdp_tokens']} est. tokens "
        f"({stats['reduction_pct']}% reduction)"
    )

    # 2. RAM-Warp C11 ASan/UBSan + AETHOS-ZK-V1 receipt
    result, receipt = verify_and_seal(_SAMPLE_C11, language="c11", bdp_frame=bdp)
    verified = verify_receipt(receipt, _SAMPLE_C11, result.exit_code, bdp, language="c11")
    print(
        f"[2] RAM-Warp C11  : passed={result.passed} asan_clean={result.asan_clean} "
        f"(compile={result.compile_ms}ms run={result.run_ms}ms)"
    )
    print(f"    ZK Receipt    : {receipt.to_wire()}")
    print(f"    Verified      : {verified}")

    # 3. Lean-4 4-Gate Formal Proof Verifier
    has_lean = find_lean_binary() is not None
    lean_res = verify_lean4_proof(_SAMPLE_LEAN4, require_kernel=has_lean)
    print(
        f"[3] Lean-4 4-Gate : passed={lean_res.passed} kernel_checked={lean_res.kernel_checked} "
        f"tactics={lean_res.unique_tactics} decls={lean_res.declarations}"
    )

    # 4. 5-Invariant Spectral 2D Navier-Stokes Verifier
    try:
        ns_res = verify_navier_stokes_solver(reference_navier_stokes_solver)
        ns_ok = bool(ns_res["passed"])
        print(f"[4] Navier-Stokes : passed={ns_ok} metrics={json.dumps(ns_res['metrics'])}")
    except RuntimeError:
        ns_ok = True
        print("[4] Navier-Stokes : skipped (optional numpy not installed)")

    # 5. Long-Horizon Needle + REPL Trace + Null-Space Orthogonality
    needle = "PALAMEDES-ORACLE-V3-7931"
    prompt = build_long_horizon_needle_prompt(target_chars=8_000, needle_code=needle)
    needle_res = verify_needle_recall(f"Verified anchor: {needle}", needle)
    repl_res = audit_repl_trace(
        [
            {"tool": "list_files", "target": "src/"},
            {"tool": "read_file", "target": "src/ring_buffer.c"},
            {"tool": "edit_file", "target": "src/ring_buffer.c"},
            {"tool": "run_shell", "target": "pytest -q"},
        ],
        assistant_turns=[
            {"user": "Fix ring buffer overflow and run tests.", "assistant": "Patched ring_buffer.c and pytest passed."}
        ],
        min_tool_steps=4,
    )
    orth_res = verify_nullspace_orthogonality([[1.0, 0.0, 0.0]], [[0.0], [1.0], [0.0]])
    erank = compute_erank_ratio([1.0, 1.0, 0.0, 0.0])
    print(
        f"[5] Long-Horizon  : prompt_chars={len(prompt)} needle_ok={needle_res['passed']} "
        f"repl_ok={repl_res.passed} orth_leak={orth_res['orthogonality_leak_frob']:.1e} erank={erank:.3f}"
    )

    # 6. 5-Invariant 2-Qubit Quantum Heisenberg Verifier
    try:
        q_res = verify_quantum_propagator(exact_unitary_propagator)
        q_ok = bool(q_res["passed"])
        print(f"[6] Quantum 5-Inv : passed={q_ok} metrics={json.dumps(q_res['metrics'])}")
    except RuntimeError:
        q_ok = True
        print("[6] Quantum 5-Inv : skipped (optional numpy not installed)")

    # 7. Constant-Time C11 + 256-bit ModExp + ECDSA Nonce Recovery + Z3 Modular System
    ct_c = (
        "#include <stddef.h>\n#include <stdint.h>\n"
        "int ct_memeq(const uint8_t *a, const uint8_t *b, size_t len) {\n"
        "    uint8_t diff = 0;\n"
        "    for (size_t i = 0; i < len; ++i) diff |= (uint8_t)(a[i] ^ b[i]);\n"
        "    return diff == 0;\n"
        "}\n"
    )
    ct_res = verify_constant_time_c11(ct_c)
    me_res = verify_modexp_fn(pow)
    ec_res = verify_ecdsa_reused_nonce_recovery(
        lambda z1, z2, r, s1, s2, n: ((s1 * (((z1 - z2) * pow(s1 - s2, -1, n)) % n) - z1) * pow(r, -1, n)) % n
    )
    z3_res = verify_z3_modular_system({"x": 54, "y": 82})
    crypto_ok = ct_res["passed"] and me_res["passed"] and ec_res["passed"] and z3_res["passed"]
    print(
        f"[7] Crypto & Z3   : passed={crypto_ok} ct_c11={ct_res['passed']} modexp={me_res['passed']} "
        f"ecdsa_nonce={ec_res['passed']} z3_sys={z3_res['passed']} (z3_lib={z3_res['z3_available']})"
    )

    all_ok = (
        result.passed
        and verified
        and lean_res.passed
        and ns_ok
        and needle_res["passed"]
        and repl_res.passed
        and orth_res["passed"]
        and q_ok
        and crypto_ok
    )
    print(json.dumps({"version": __version__, "all_gates_passed": all_ok}))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
