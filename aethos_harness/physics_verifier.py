"""AETHOS-PALAMEDES v3.0.0 5-Invariant Spectral 2D Navier-Stokes & Strict C11 Verifier.

Defeats fake/linearized PDE solutions (such as single-mode Taylor-Green vortices where
nonlinear advection `u · ∇ω ≡ 0`) by enforcing 5 deterministic physical & numerical
invariants on any candidate Python spectral solver:
  1. Multi-mode non-collinear vorticity IC exciting triad energy cascade into shell
     `|k| ∈ [5, 10]` (`E_shell > 1e-6`).
  2. Exact nonlinear trajectory agreement vs 2/3-dealiased RK4 reference (`rel_err < 1e-4`),
     catching wrong-sign advection (`+u · ∇ω`) and missing dealiasing.
  3. Inviscid (`ν = 0`) energy and enstrophy conservation (`|ΔE|/E0 < 1e-5`, `|ΔZ|/Z0 < 1e-4`)
     plus divergence-free Leray projection (`max|∇·u| < 1e-12`).
  4. Viscous dissipation identity (`ν = 1e-2`): `|dE/dt + 2νZ| / (2νZ) < 1e-4`.
  5. Fourth-order RK4 temporal convergence (`p >= 3.80`) via `dt` vs `dt/2` vs `dt/4`.

Also exposes `verify_strict_c11_asan_ubsan` compiling with `-std=c11 -O2 -Wall -Wextra
-Werror -fsanitize=address,undefined` and verifying runtime assertions.
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

try:
    import numpy as np
except ImportError:  # pragma: no cover - optional runtime dependency
    np = None  # type: ignore[assignment]


def _require_numpy() -> Any:
    if np is None:
        raise RuntimeError(
            "numpy is required for spectral Navier-Stokes verification. "
            "Install via `pip install aethos-eval-harness[science]` or `pip install numpy`."
        )
    return np


def build_spectral_grid(n: int = 32):
    """Construct periodic [0, 2π)^2 grid, wavevectors, and 2/3-rule dealiasing mask."""
    _np = _require_numpy()
    length = 2.0 * math.pi
    x = _np.linspace(0.0, length, n, endpoint=False)
    X, Y = _np.meshgrid(x, x, indexing="ij")
    kx = _np.fft.fftfreq(n, d=length / n) * 2.0 * math.pi
    ky = _np.fft.fftfreq(n, d=length / n) * 2.0 * math.pi
    KX, KY = _np.meshgrid(kx, ky, indexing="ij")
    K2 = KX**2 + KY**2
    K2_safe = _np.where(K2 == 0.0, 1.0, K2)
    kmax = n / 3.0
    dealias = (_np.abs(KX) < kmax) & (_np.abs(KY) < kmax)
    return X, Y, KX, KY, K2, K2_safe, dealias


def multimode_vorticity_ic(X: Any, Y: Any) -> Any:
    """Non-collinear 3-mode vorticity IC with strong triad cascade into |k| ∈ [5, 10]."""
    _np = _require_numpy()
    return (
        1.2 * _np.cos(X) * _np.sin(2.0 * Y)
        + 0.9 * _np.sin(2.0 * X + Y)
        + 0.7 * _np.cos(3.0 * X - 2.0 * Y)
    )


def reference_step_rk4(omega_hat: Any, dt: float, nu: float, KX: Any, KY: Any, K2: Any, K2_safe: Any, dealias: Any) -> Any:
    """Single 2/3-dealiased pseudo-spectral RK4 step for 2D incompressible Navier-Stokes."""
    _np = _require_numpy()

    def rhs(w_hat: Any) -> Any:
        psi_hat = w_hat / K2_safe
        psi_hat[0, 0] = 0.0
        u = _np.fft.ifft2(1j * KY * psi_hat).real
        v = _np.fft.ifft2(-1j * KX * psi_hat).real
        wx = _np.fft.ifft2(1j * KX * w_hat).real
        wy = _np.fft.ifft2(1j * KY * w_hat).real
        adv = u * wx + v * wy
        adv_hat = _np.fft.fft2(adv) * dealias
        return -adv_hat - nu * K2 * w_hat

    k1 = rhs(omega_hat)
    k2 = rhs(omega_hat + 0.5 * dt * k1)
    k3 = rhs(omega_hat + 0.5 * dt * k2)
    k4 = rhs(omega_hat + dt * k3)
    return (omega_hat + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)) * dealias


def reference_navier_stokes_solver(omega0: Any, dt: float, steps: int, nu: float) -> Any:
    """Reference 2/3-dealiased RK4 spectral 2D Navier-Stokes solver."""
    _np = _require_numpy()
    _, _, KX, KY, K2, K2_safe, dealias = build_spectral_grid(omega0.shape[0])
    wh = _np.fft.fft2(omega0) * dealias
    for _ in range(steps):
        wh = reference_step_rk4(wh, dt, nu, KX, KY, K2, K2_safe, dealias)
    return _np.fft.ifft2(wh).real


def spectral_diagnostics(omega_hat: Any, KX: Any, KY: Any, K2: Any, K2_safe: Any) -> Dict[str, float]:
    """Compute Parseval kinetic energy, enstrophy, divergence residual, and shell cascade energy."""
    _np = _require_numpy()
    n = omega_hat.shape[0]
    norm = 1.0 / (n**4)
    psi_hat = omega_hat / K2_safe
    psi_hat[0, 0] = 0.0
    u_hat = 1j * KY * psi_hat
    v_hat = -1j * KX * psi_hat
    div_u = _np.fft.ifft2(1j * KX * u_hat + 1j * KY * v_hat).real
    max_div = float(_np.max(_np.abs(div_u)))

    E_k = 0.5 * (_np.abs(u_hat) ** 2 + _np.abs(v_hat) ** 2) * norm
    Z_k = 0.5 * (_np.abs(omega_hat) ** 2) * norm
    E = float(_np.sum(E_k))
    Z = float(_np.sum(Z_k))
    Kmag = _np.sqrt(K2)
    shell_5_10 = float(_np.sum(E_k[(Kmag >= 5.0) & (Kmag <= 10.0)]))
    return {"E": E, "Z": Z, "max_div": max_div, "E_shell_5_10": shell_5_10}


def verify_navier_stokes_solver(solve_fn: Callable[[Any, float, int, float], Any], *, grid_size: int = 32) -> Dict[str, Any]:
    """Verify candidate `solve_fn(omega0, dt, steps, nu) -> omega` across all 5 invariants."""
    _np = _require_numpy()
    X, Y, KX, KY, K2, K2_safe, dealias = build_spectral_grid(grid_size)
    w0 = multimode_vorticity_ic(X, Y)
    w0_hat = _np.fft.fft2(w0) * dealias
    w0_clean = _np.fft.ifft2(w0_hat).real
    d0 = spectral_diagnostics(w0_hat, KX, KY, K2, K2_safe)

    reasons: List[str] = []

    # Invariants 1, 2, 3: Triad cascade, exact nonlinear trajectory, inviscid conservation
    w_inv = solve_fn(w0_clean.copy(), 0.005, 50, 0.0)
    if not isinstance(w_inv, _np.ndarray) or w_inv.shape != w0_clean.shape or not _np.all(_np.isfinite(w_inv)):
        return {"passed": False, "reasons": ["INV0_FAIL: non-finite or wrong-shape output"], "metrics": {}}
    w_inv_hat = _np.fft.fft2(w_inv)
    d_inv = spectral_diagnostics(w_inv_hat, KX, KY, K2, K2_safe)
    rel_dE = abs(d_inv["E"] - d0["E"]) / max(d0["E"], 1e-12)
    rel_dZ = abs(d_inv["Z"] - d0["Z"]) / max(d0["Z"], 1e-12)

    wh_ref = w0_hat.copy()
    for _ in range(50):
        wh_ref = reference_step_rk4(wh_ref, 0.005, 0.0, KX, KY, K2, K2_safe, dealias)
    w_ref = _np.fft.ifft2(wh_ref).real
    ref_rel_err = float(_np.linalg.norm(w_inv - w_ref) / max(float(_np.linalg.norm(w_ref)), 1e-12))

    if not math.isfinite(d_inv["E_shell_5_10"]) or d_inv["E_shell_5_10"] <= 1e-6:
        reasons.append(f"INV1_FAIL: triad cascade E_shell[5,10]={d_inv['E_shell_5_10']:.3e} <= 1e-6")
    if not math.isfinite(ref_rel_err) or ref_rel_err >= 1e-4:
        reasons.append(f"INV2_FAIL: nonlinear trajectory rel_err={ref_rel_err:.3e} >= 1e-4")
    if not math.isfinite(rel_dE) or not math.isfinite(rel_dZ) or rel_dE >= 1e-5 or rel_dZ >= 1e-4:
        reasons.append(f"INV3_FAIL: inviscid drift rel_dE={rel_dE:.3e}, rel_dZ={rel_dZ:.3e}")
    if not math.isfinite(d_inv["max_div"]) or d_inv["max_div"] >= 1e-12:
        reasons.append(f"INV3_DIV_FAIL: max|div u|={d_inv['max_div']:.3e} >= 1e-12")

    # Invariant 4: Viscous dissipation identity dE/dt = -2*nu*Z
    nu = 1e-2
    dt_v = 0.002
    w_m = solve_fn(w0_clean.copy(), dt_v, 49, nu)
    w_0 = solve_fn(w0_clean.copy(), dt_v, 50, nu)
    w_p = solve_fn(w0_clean.copy(), dt_v, 51, nu)
    if not (_np.all(_np.isfinite(w_m)) and _np.all(_np.isfinite(w_0)) and _np.all(_np.isfinite(w_p))):
        return {"passed": False, "reasons": ["INV4_FAIL: non-finite viscous output"], "metrics": {}}
    dm = spectral_diagnostics(_np.fft.fft2(w_m), KX, KY, K2, K2_safe)
    dc = spectral_diagnostics(_np.fft.fft2(w_0), KX, KY, K2, K2_safe)
    dp = spectral_diagnostics(_np.fft.fft2(w_p), KX, KY, K2, K2_safe)
    dEdt = (dp["E"] - dm["E"]) / (2.0 * dt_v)
    expected_diss = -2.0 * nu * dc["Z"]
    diss_err = abs(dEdt - expected_diss) / max(abs(expected_diss), 1e-12)
    if not math.isfinite(diss_err) or diss_err >= 1e-4:
        reasons.append(f"INV4_FAIL: viscous dissipation err={diss_err:.3e} >= 1e-4")

    # Invariant 5: RK4 temporal convergence order p >= 3.80
    w_c1 = solve_fn(w0_clean.copy(), 0.04, 4, nu)
    w_c2 = solve_fn(w0_clean.copy(), 0.02, 8, nu)
    w_c3 = solve_fn(w0_clean.copy(), 0.01, 16, nu)
    if not (_np.all(_np.isfinite(w_c1)) and _np.all(_np.isfinite(w_c2)) and _np.all(_np.isfinite(w_c3))):
        return {"passed": False, "reasons": ["INV5_FAIL: non-finite RK4 convergence output"], "metrics": {}}
    e12 = float(_np.linalg.norm(w_c1 - w_c2))
    e23 = float(_np.linalg.norm(w_c2 - w_c3))
    p_order = math.log2(max(e12, 1e-15) / max(e23, 1e-15)) if e23 > 0 else 0.0
    if not math.isfinite(p_order) or p_order < 3.80:
        reasons.append(f"INV5_FAIL: RK4 temporal order p={p_order:.3f} < 3.80")

    return {
        "passed": len(reasons) == 0,
        "reasons": reasons,
        "metrics": {
            "E_shell_5_10": d_inv["E_shell_5_10"],
            "ref_rel_err": ref_rel_err,
            "max_div": d_inv["max_div"],
            "rel_dE_inviscid": rel_dE,
            "rel_dZ_inviscid": rel_dZ,
            "viscous_diss_rel_err": diss_err,
            "rk4_order_p": round(p_order, 4),
        },
    }


def verify_strict_c11_asan_ubsan(
    c_source: str,
    *,
    test_harness_c: Optional[str] = None,
    required_marker: str = "AETHOS_C11_VERIFIED_OK",
    extra_flags: Optional[List[str]] = None,
    timeout_s: int = 30,
) -> Dict[str, Any]:
    """Compile and run a C11 source file under strict `-Werror` + ASan + UBSan.

    When `test_harness_c` is provided, rejects any candidate-supplied `main()`,
    appends the verifier-owned hidden C11 test driver, and requires `required_marker`
    on stdout (eliminating GRPO self-test / `printf("ok")` bypasses).
    """
    import re as _re

    cleaned = _re.sub(r"/\*[\s\S]*?\*/", " ", c_source)
    cleaned = _re.sub(r"//[^\n]*", " ", cleaned)
    if test_harness_c is not None:
        if _re.search(r"\bmain\s*\(", cleaned):
            return {
                "passed": False,
                "stage": "static",
                "reasons": ["C11_FORBIDDEN_CANDIDATE_MAIN"],
                "stderr": "Candidate must not define main() when verifier test_harness_c is enforced.",
            }
        full_src = c_source.rstrip() + "\n\n" + test_harness_c.strip() + "\n"
    else:
        if "assert(" not in cleaned:
            return {
                "passed": False,
                "stage": "static",
                "reasons": ["C11_MISSING_RUNTIME_ASSERT"],
                "stderr": "Missing runtime assert(...) verification",
            }
        full_src = c_source

    with tempfile.TemporaryDirectory(prefix="aethos_strict_c11_") as td:
        src = Path(td) / "cand.c"
        exe = Path(td) / "cand"
        src.write_text(full_src, encoding="utf-8")
        cmd = [
            "gcc",
            "-std=c11",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsanitize=address,undefined",
            "-fno-omit-frame-pointer",
            str(src),
            "-o",
            str(exe),
            "-lm",
        ] + (extra_flags or [])
        comp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        if comp.returncode != 0:
            return {
                "passed": False,
                "stage": "compile",
                "reasons": ["C11_COMPILE_FAIL"],
                "stderr": comp.stderr[-1500:],
            }
        run = subprocess.run([str(exe)], capture_output=True, text=True, timeout=timeout_s)
        marker_ok = True if test_harness_c is None else (required_marker in run.stdout)
        if run.returncode != 0 or not marker_ok or "runtime error:" in run.stderr or "AddressSanitizer" in run.stderr:
            return {
                "passed": False,
                "stage": "run",
                "reasons": ["C11_RUNTIME_OR_MARKER_FAIL"],
                "stdout": run.stdout[-1000:],
                "stderr": run.stderr[-1500:],
            }
        return {"passed": True, "stage": "pass", "reasons": [], "stdout": run.stdout[-1000:]}
