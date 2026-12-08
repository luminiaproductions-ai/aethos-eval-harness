"""AETHOS-PALAMEDES v3.1.0 Quantum Mechanics & Linear-Algebra 5-Invariant Verifier.

Zero-LLM-bias mechanical verification for quantum dynamics & operator solvers.
Defeats trivial identity, diagonal-only, or norm-leaking fake solvers by enforcing
5 exact physical & algebraic invariants on a coupled 2-qubit Heisenberg + transverse-field
Hamiltonian H = J_x (X⊗X) + J_y (Y⊗Y) + J_z (Z⊗Z) + h_1 (Z⊗I) + h_2 (I⊗Z):
  1. Hermiticity of the Hamiltonian: ||H - H†||_F < 1e-12.
  2. Exact Unitarity of propagator U(t): ||U†U - I||_F < 1e-11 and ||UU† - I||_F < 1e-11.
  3. State Norm & Energy Conservation: | ||ψ(t)||_2 - 1 | < 1e-11 and
     | <ψ(t)|H|ψ(t)> - <ψ(0)|H|ψ(0)> | < 1e-10.
  4. Exact Spectral Reference Agreement: ||ψ_cand(t) - ψ_exact(t)||_2 < 1e-6 against
     exact eigendecomposition U_exact(t) = V diag(exp(-i λ t)) V† (catches wrong sign
     +iHt, missing factor of 1/2, or first-order Trotter drift).
  5. Genuine Non-Factorizable 2-Qubit Entanglement: verifies concurrence C(ψ(t)) > 0.25
     from product state |01> (catches diagonal-only or uncoupled 1-qubit cheats).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore[assignment]


def _req_np() -> Any:
    if np is None:
        raise RuntimeError(
            "numpy is required for quantum_verifier. Install via `pip install aethos-eval-harness[science]`."
        )
    return np


def build_heisenberg_2qubit_hamiltonian(
    jx: float = 1.1,
    jy: float = 0.85,
    jz: float = 0.6,
    h1: float = 0.45,
    h2: float = -0.3,
) -> Any:
    """Return the exact 4x4 Hermitian 2-qubit anisotropic Heisenberg + transverse-field Hamiltonian."""
    _np = _req_np()
    I2 = _np.eye(2, dtype=_np.complex128)
    X = _np.array([[0.0, 1.0], [1.0, 0.0]], dtype=_np.complex128)
    Y = _np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=_np.complex128)
    Z = _np.array([[1.0, 0.0], [0.0, -1.0]], dtype=_np.complex128)
    return (
        jx * _np.kron(X, X)
        + jy * _np.kron(Y, Y)
        + jz * _np.kron(Z, Z)
        + h1 * _np.kron(Z, I2)
        + h2 * _np.kron(I2, Z)
    )


def exact_unitary_propagator(H: Any, t: float) -> Any:
    """Compute exact unitary propagator U(t) = exp(-i H t) via Hermitian eigendecomposition."""
    _np = _req_np()
    evals, evecs = _np.linalg.eigh(H)
    phases = _np.exp(-1.0j * evals * float(t))
    return (evecs * phases) @ evecs.conj().T


def reference_quantum_evolve(H: Any, psi0: Any, t: float) -> Any:
    """Exact reference Schrödinger evolution ψ(t) = exp(-i H t) ψ(0)."""
    U = exact_unitary_propagator(H, t)
    return U @ psi0


def two_qubit_concurrence(psi: Any) -> float:
    """Wootters concurrence C(ψ) = 2 |ψ_00 ψ_11 - ψ_01 ψ_10| for a normalized 2-qubit pure state."""
    _np = _req_np()
    v = _np.asarray(psi, dtype=_np.complex128).reshape(4)
    norm = float(_np.linalg.norm(v))
    if norm <= 1e-15 or not math.isfinite(norm):
        return 0.0
    v = v / norm
    return float(2.0 * abs(v[0] * v[3] - v[1] * v[2]))


def verify_quantum_propagator(
    propagator_fn: Callable[[Any, float], Any],
    *,
    t: float = 0.75,
) -> Dict[str, Any]:
    """Verify candidate `propagator_fn(H, t) -> U` (4x4 complex unitary) across all 5 invariants."""
    _np = _req_np()
    H = build_heisenberg_2qubit_hamiltonian()
    psi0 = _np.array([0.0, 1.0, 0.0, 0.0], dtype=_np.complex128)  # product state |01>

    reasons: List[str] = []
    herm_err = float(_np.linalg.norm(H - H.conj().T, ord="fro"))
    if herm_err >= 1e-12:
        reasons.append(f"QINV1_FAIL: Hamiltonian non-Hermitian err={herm_err:.3e}")

    try:
        U = _np.asarray(propagator_fn(H.copy(), float(t)), dtype=_np.complex128)
    except Exception as exc:
        return {"passed": False, "reasons": [f"QINV0_EXCEPTION: {type(exc).__name__}: {exc}"], "metrics": {}}

    if U.shape != (4, 4) or not _np.all(_np.isfinite(U)):
        return {"passed": False, "reasons": ["QINV0_FAIL: non-finite or non-(4,4) propagator"], "metrics": {}}

    I4 = _np.eye(4, dtype=_np.complex128)
    unitary_err_l = float(_np.linalg.norm(U.conj().T @ U - I4, ord="fro"))
    unitary_err_r = float(_np.linalg.norm(U @ U.conj().T - I4, ord="fro"))
    unitary_err = max(unitary_err_l, unitary_err_r)
    if not math.isfinite(unitary_err) or unitary_err >= 1e-11:
        reasons.append(f"QINV2_FAIL: non-unitary propagator err={unitary_err:.3e} >= 1e-11")

    psi_t = U @ psi0
    norm_err = abs(float(_np.linalg.norm(psi_t)) - 1.0)
    e0 = float(_np.real(_np.vdot(psi0, H @ psi0)))
    et = float(_np.real(_np.vdot(psi_t, H @ psi_t)))
    energy_err = abs(et - e0)
    if not math.isfinite(norm_err) or norm_err >= 1e-11:
        reasons.append(f"QINV3_NORM_FAIL: |norm(psi)-1|={norm_err:.3e} >= 1e-11")
    if not math.isfinite(energy_err) or energy_err >= 1e-10:
        reasons.append(f"QINV3_ENERGY_FAIL: |E(t)-E(0)|={energy_err:.3e} >= 1e-10")

    psi_exact = reference_quantum_evolve(H, psi0, t)
    traj_err = float(_np.linalg.norm(psi_t - psi_exact))
    if not math.isfinite(traj_err) or traj_err >= 1e-6:
        reasons.append(f"QINV4_TRAJ_FAIL: ||psi - psi_exact||_2={traj_err:.3e} >= 1e-6 (wrong sign or low-order drift!)")

    concurrence = two_qubit_concurrence(psi_t)
    if not math.isfinite(concurrence) or concurrence <= 0.25:
        reasons.append(f"QINV5_ENTANGLEMENT_FAIL: concurrence={concurrence:.4f} <= 0.25")

    # Multi-Hamiltonian + Unitary Group Law U(t1+t2) == U(t1) @ U(t2) anti-hardcoding gate
    extra_specs = [
        (build_heisenberg_2qubit_hamiltonian(jx=0.7, jy=1.25, jz=-0.4, h1=-0.2, h2=0.55), 0.35, 0.55),
        (build_heisenberg_2qubit_hamiltonian(jx=-0.9, jy=0.6, jz=1.1, h1=0.8, h2=-0.75), 0.40, 0.80),
    ]
    max_group_err = 0.0
    max_extra_traj_err = 0.0
    for idx_ex, (H_ex, t1, t2) in enumerate(extra_specs):
        try:
            U1 = _np.asarray(propagator_fn(H_ex.copy(), float(t1)), dtype=_np.complex128)
            U2 = _np.asarray(propagator_fn(H_ex.copy(), float(t2)), dtype=_np.complex128)
            U12 = _np.asarray(propagator_fn(H_ex.copy(), float(t1 + t2)), dtype=_np.complex128)
        except Exception as exc:
            reasons.append(f"QINV6_EXTRA_{idx_ex}_EXCEPTION: {type(exc).__name__}: {exc}")
            continue
        if U1.shape != (4, 4) or U2.shape != (4, 4) or U12.shape != (4, 4):
            reasons.append(f"QINV6_EXTRA_{idx_ex}_SHAPE_FAIL")
            continue
        g_err = float(_np.linalg.norm(U12 - (U1 @ U2), ord="fro"))
        U12_ref = exact_unitary_propagator(H_ex, t1 + t2)
        t_err = float(_np.linalg.norm(U12 - U12_ref, ord="fro"))
        max_group_err = max(max_group_err, g_err)
        max_extra_traj_err = max(max_extra_traj_err, t_err)
        if not math.isfinite(g_err) or g_err >= 1e-10:
            reasons.append(f"QINV6_GROUP_LAW_FAIL_{idx_ex}: ||U(t1+t2)-U(t1)U(t2)||_F={g_err:.3e}")
        if not math.isfinite(t_err) or t_err >= 1e-6:
            reasons.append(f"QINV6_MULTI_H_FAIL_{idx_ex}: ||U-U_exact||_F={t_err:.3e}")

    return {
        "passed": len(reasons) == 0,
        "reasons": reasons,
        "metrics": {
            "hermitian_err": herm_err,
            "unitary_err_frob": unitary_err,
            "norm_err": norm_err,
            "energy_drift": energy_err,
            "trajectory_l2_err": traj_err,
            "concurrence": round(concurrence, 6),
            "group_law_err_frob": max_group_err,
            "extra_hamiltonian_err_frob": max_extra_traj_err,
        },
    }


def verify_pauli_commutators() -> Dict[str, Any]:
    """Verify exact SU(2) Pauli algebra [X,Y]=2iZ, [Y,Z]=2iX, [Z,X]=2iY and {σ_i, σ_j}=2δ_ij I."""
    _np = _req_np()
    I2 = _np.eye(2, dtype=_np.complex128)
    X = _np.array([[0.0, 1.0], [1.0, 0.0]], dtype=_np.complex128)
    Y = _np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=_np.complex128)
    Z = _np.array([[1.0, 0.0], [0.0, -1.0]], dtype=_np.complex128)
    errs = [
        float(_np.linalg.norm((X @ Y - Y @ X) - 2.0j * Z)),
        float(_np.linalg.norm((Y @ Z - Z @ Y) - 2.0j * X)),
        float(_np.linalg.norm((Z @ X - X @ Z) - 2.0j * Y)),
        float(_np.linalg.norm((X @ X) - I2)),
        float(_np.linalg.norm((Y @ Y) - I2)),
        float(_np.linalg.norm((Z @ Z) - I2)),
    ]
    max_err = max(errs)
    return {"passed": max_err < 1e-14, "max_algebra_err": max_err}
