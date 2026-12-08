"""AETHOS-PALAMEDES v3.1.1 Deterministic Execution & Scientific Verification Harness.

Provides:
- BDP-v1 Telepathy Wire encoding/decoding (`bdp_v1_codec`)
- Volatile RAM-Warp C11 ASan/UBSan & Python Pytest verification (`ram_warp_verifier`)
- Deterministic `AETHOS-ZK-V1` cryptographic execution receipts (`zk_receipt`)
- Lean-4 4-Gate formal proof verification + `#print axioms` whitelist (`lean4_verifier`)
- 5-Invariant multi-mode spectral 2D Navier-Stokes & strict `-Werror` C11 verification (`physics_verifier`)
- 5-Invariant 2-qubit Quantum Heisenberg unitary/entanglement verification (`quantum_verifier`)
- Constant-time C11, 256-bit ModExp, ECDSA reused-nonce recovery & Z3 SMT verification (`crypto_z3_verifier`)
- Long-Horizon Needle, Agentic REPL hygiene & Null-Space spectral auditing (`long_horizon_verifier`)
"""

from __future__ import annotations

from typing import Tuple, Union

from .bdp_v1_codec import (
    BDPFrame,
    compression_stats,
    decode_bdp,
    encode_bdp,
    estimate_tokens,
    validate_bdp_frame,
)
from .crypto_z3_verifier import (
    verify_constant_time_c11,
    verify_ecdsa_reused_nonce_recovery,
    verify_modexp_fn,
    verify_z3_modular_system,
)
from .lean4_verifier import (
    ALLOWED_AXIOMS,
    Lean4VerificationResult,
    find_lean_binary,
    strip_lean_comments,
    verify_lean4_proof,
)
from .long_horizon_verifier import (
    REPLAuditResult,
    audit_repl_trace,
    build_long_horizon_needle_prompt,
    compute_erank_ratio,
    verify_needle_recall,
    verify_nullspace_orthogonality,
)
from .physics_verifier import (
    build_spectral_grid,
    multimode_vorticity_ic,
    reference_navier_stokes_solver,
    spectral_diagnostics,
    verify_navier_stokes_solver,
    verify_strict_c11_asan_ubsan,
)
from .quantum_verifier import (
    build_heisenberg_2qubit_hamiltonian,
    exact_unitary_propagator,
    reference_quantum_evolve,
    two_qubit_concurrence,
    verify_pauli_commutators,
    verify_quantum_propagator,
)
from .ram_warp_verifier import (
    VerificationResult,
    get_ram_warp_root,
    verify_c11,
    verify_python,
)
from .zk_receipt import (
    ZKReceipt,
    compute_ast_digest,
    generate_receipt,
    verify_receipt,
)

__version__ = "3.1.1"

__all__ = [
    "__version__",
    "BDPFrame",
    "encode_bdp",
    "decode_bdp",
    "validate_bdp_frame",
    "estimate_tokens",
    "compression_stats",
    "VerificationResult",
    "get_ram_warp_root",
    "verify_c11",
    "verify_python",
    "ZKReceipt",
    "compute_ast_digest",
    "generate_receipt",
    "verify_receipt",
    "verify_and_seal",
    "ALLOWED_AXIOMS",
    "Lean4VerificationResult",
    "find_lean_binary",
    "strip_lean_comments",
    "verify_lean4_proof",
    "build_spectral_grid",
    "multimode_vorticity_ic",
    "reference_navier_stokes_solver",
    "spectral_diagnostics",
    "verify_navier_stokes_solver",
    "verify_strict_c11_asan_ubsan",
    "build_heisenberg_2qubit_hamiltonian",
    "exact_unitary_propagator",
    "reference_quantum_evolve",
    "two_qubit_concurrence",
    "verify_pauli_commutators",
    "verify_quantum_propagator",
    "verify_constant_time_c11",
    "verify_ecdsa_reused_nonce_recovery",
    "verify_modexp_fn",
    "verify_z3_modular_system",
    "REPLAuditResult",
    "audit_repl_trace",
    "build_long_horizon_needle_prompt",
    "compute_erank_ratio",
    "verify_needle_recall",
    "verify_nullspace_orthogonality",
]


def verify_and_seal(
    source_code: str,
    *,
    language: str = "python",
    bdp_frame: str | None = None,
    test_code: str | None = None,
    secret_key: Union[bytes, str, None] = None,
    prefer_shm: bool = True,
) -> Tuple[VerificationResult, ZKReceipt]:
    """Execute volatile RAM-Warp verification and seal the result with an AETHOS-ZK-V1 receipt."""
    lang = language.strip().lower()
    if bdp_frame is None:
        gate = "ASAN_CLEAN" if lang in ("c", "c11") else "PYTEST_PASS"
        bdp_frame = encode_bdp(
            intent="CODE_VERIFY",
            dom="C_SYSTEMS" if lang in ("c", "c11") else "PYTHON",
            tgt="RAM_WARP_GATE",
            req="MEMORY_SAFE+ZERO_UB" if lang in ("c", "c11") else "AST_VALID+TEST_PASS",
            gate=gate,
        )

    if lang in ("c", "c11"):
        result = verify_c11(source_code, prefer_shm=prefer_shm)
    elif lang in ("python", "py"):
        result = verify_python(source_code, test_code=test_code, prefer_shm=prefer_shm)
    else:
        raise ValueError(f"Unsupported language {language!r}; expected 'c11' or 'python'.")

    receipt = generate_receipt(
        source_code,
        result.exit_code,
        bdp_frame,
        language=lang,
        secret_key=secret_key,
        ast_digest=result.ast_digest or None,
    )
    return result, receipt
