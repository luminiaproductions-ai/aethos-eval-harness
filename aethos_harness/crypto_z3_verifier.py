"""AETHOS-PALAMEDES v3.1.0 Cryptographic, Constant-Time C11 & Z3 SMT Verifier.

Zero-LLM-bias mechanical verification for cryptographic engineering & formal solving:
  1. Constant-Time C11 Gate (`verify_constant_time_c11`):
     - Compiles candidate C11 constant-time comparison/crypto routines under strict
       `-std=c11 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined`.
     - Rejects secret-dependent early-return branches inside the comparison loop
       (e.g. `if (a[i] != b[i]) return` / `memcmp` / `strcmp`).
     - Executes deterministic functional edge cases (equal, byte-0 flip, byte-N-1 flip, len=0).
  2. Exact Modular & Cryptographic Math Gate (`verify_modexp_and_ecdsa_nonce_recovery`):
     - Verifies candidate modular exponentiation `modexp(base, exp, mod)` across large
       primes, edge exponents (`0`, `1`), and modulus `1`.
     - Verifies algebraic ECDSA reused-nonce private-key recovery `recover_d(z1, z2, r, s1, s2, n)`
       against known ground-truth secp256k1-order test vectors (zero guessing!).
  3. Z3 SMT Gate (`verify_z3_satisfiability_witness`):
     - Independently checks a candidate integer witness against a constraint predicate
       (and cross-verifies with `z3` when `z3-solver` is installed).
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional

try:
    import z3 as _z3  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    _z3 = None

_FORBIDDEN_CT_PATTERNS = (
    (r"\bmemcmp\s*\(", "FORBIDDEN_MEMCMP_NON_CONSTANT_TIME"),
    (r"\bstrcmp\s*\(", "FORBIDDEN_STRCMP_NON_CONSTANT_TIME"),
    (r"\bstrncmp\s*\(", "FORBIDDEN_STRNCMP_NON_CONSTANT_TIME"),
    (r"\bbcmp\s*\(", "FORBIDDEN_BCMP_NON_CONSTANT_TIME"),
    (r"\bif\s*\(", "FORBIDDEN_EARLY_EXIT_OR_CONDITIONAL_BRANCH"),
    (r"\bbreak\b", "FORBIDDEN_EARLY_EXIT_BREAK"),
    (r"\bgoto\b", "FORBIDDEN_GOTO_BRANCH"),
    (r"\?\s*[^:]+:", "FORBIDDEN_TERNARY_BRANCH"),
    (r"&&|\|\|", "FORBIDDEN_SHORT_CIRCUIT_LOGIC"),
)


def _strip_c_comments(src: str) -> str:
    src = re.sub(r"/\*[\s\S]*?\*/", " ", src)
    src = re.sub(r"//[^\n]*", " ", src)
    return src


def verify_constant_time_c11(
    c_source: str,
    *,
    fn_name: str = "ct_memeq",
    timeout_s: int = 30,
) -> Dict[str, Any]:
    """Verify a C11 constant-time comparison function `int ct_memeq(const uint8_t *a, const uint8_t *b, size_t len)`.

    Returns 1 if equal, 0 if unequal, compiled under strict `-Werror` + ASan + UBSan
    with static anti-early-exit checks and an injected ground-truth test harness.
    """
    cleaned = _strip_c_comments(c_source)
    reasons: List[str] = []
    for pat, label in _FORBIDDEN_CT_PATTERNS:
        if re.search(pat, cleaned):
            reasons.append(f"CT_STATIC_{label}")
    if fn_name not in cleaned:
        reasons.append(f"CT_STATIC_MISSING_FUNCTION:{fn_name}")
    if reasons:
        return {"passed": False, "stage": "static", "reasons": reasons}

    # Reject candidate-supplied main() functions to prevent verifier-bypass cheats!
    has_main = bool(re.search(r"\bmain\s*\(", cleaned))
    if has_main:
        return {"passed": False, "stage": "static", "reasons": ["CT_STATIC_FORBIDDEN_CANDIDATE_MAIN"]}

    harness = f"""
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>

int main(void) {{
    const uint8_t a[32] = {{
        0x4c,0x55,0x4d,0x49,0x4e,0x49,0x41,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,
        0x10,0x11,0x12,0x13,0x14,0x15,0x16,0x17,0x18,0x19,0x1a,0x1b,0x1c,0x1d,0x1e,0x1f
    }};
    uint8_t b[32];
    for (size_t i = 0; i < 32; ++i) b[i] = a[i];
    assert({fn_name}(a, b, 32) == 1);
    assert({fn_name}(a, b, 0) == 1);
    assert({fn_name}(a, b, 1) == 1);
    b[0] ^= 0x01;
    assert({fn_name}(a, b, 32) == 0);
    assert({fn_name}(a, b, 1) == 0);
    b[0] ^= 0x01;
    b[31] ^= 0x80;
    assert({fn_name}(a, b, 32) == 0);
    b[31] ^= 0x80;
    b[15] ^= 0x40;
    assert({fn_name}(a, b, 32) == 0);
    b[15] ^= 0x40;
    assert({fn_name}(a, b, 32) == 1);
    puts("CT_C11_VERIFIED_OK");
    return 0;
}}
"""

    full_src = c_source.rstrip() + "\n\n" + harness
    with tempfile.TemporaryDirectory(prefix="aethos_ct_c11_") as td:
        src_p = Path(td) / "ct.c"
        exe_p = Path(td) / "ct_bin"
        src_p.write_text(full_src, encoding="utf-8")
        cmd = [
            "gcc",
            "-std=c11",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsanitize=address,undefined",
            "-fno-omit-frame-pointer",
            str(src_p),
            "-o",
            str(exe_p),
        ]
        comp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        if comp.returncode != 0:
            return {"passed": False, "stage": "compile", "reasons": ["CT_COMPILE_FAIL"], "stderr": comp.stderr[-1500:]}
        run = subprocess.run([str(exe_p)], capture_output=True, text=True, timeout=timeout_s)
        if (
            run.returncode != 0
            or "CT_C11_VERIFIED_OK" not in run.stdout
            or "AddressSanitizer" in run.stderr
            or "runtime error:" in run.stderr
        ):
            return {
                "passed": False,
                "stage": "run",
                "reasons": ["CT_RUNTIME_OR_SANITIZER_FAIL"],
                "stdout": run.stdout[-800:],
                "stderr": run.stderr[-1200:],
            }
        return {"passed": True, "stage": "pass", "reasons": [], "stdout": run.stdout.strip()}


def verify_modexp_fn(modexp_fn: Callable[[int, int, int], int]) -> Dict[str, Any]:
    """Verify exact modular exponentiation across edge cases and 256-bit cryptographic primes."""
    p256 = (1 << 255) - 19  # Curve25519 field prime
    secp_n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    vectors = [
        (0, 0, 1),
        (12345, 0, 97),
        (12345, 1, 97),
        (2, 1000003, p256),
        (0xDEADBEEFCAFEBABE123456789ABCDEF0, secp_n - 2, secp_n),
        (7, p256 - 2, p256),  # Fermat modular inverse check
    ]
    reasons: List[str] = []
    for base, exp, mod in vectors:
        expected = pow(base, exp, mod)
        try:
            got = int(modexp_fn(base, exp, mod))
        except Exception as exc:
            reasons.append(f"MODEXP_EXCEPTION({base},{exp},{mod}): {exc}")
            continue
        if got != expected:
            reasons.append(f"MODEXP_MISMATCH: exp={exp} mod_bits={mod.bit_length()}")
    return {"passed": len(reasons) == 0, "reasons": reasons, "vectors_checked": len(vectors)}


def verify_ecdsa_reused_nonce_recovery(
    recover_fn: Callable[[int, int, int, int, int, int], int],
) -> Dict[str, Any]:
    """Verify exact algebraic ECDSA private-key recovery when two signatures reuse nonce k.

    Signature equations mod n:
      s1 = k^{-1} (z1 + r * d) mod n
      s2 = k^{-1} (z2 + r * d) mod n
    Exact recovery:
      k = (z1 - z2) * (s1 - s2)^{-1} mod n
      d = (s1 * k - z1) * r^{-1} mod n
    """
    n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    cases = [
        (
            0x4C554D494E49415F534F5645524549474E5F50414C414D454445535F563331,
            0x112233445566778899AABBCCDDEEFF00112233445566778899AABBCCDDEEFF01,
            0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
            0x0102030405060708090A0B0C0D0E0F101112131415161718191A1B1C1D1E1F20,
            0xF0E0D0C0B0A090807060504030201000FFEEDDCCBBAA99887766554433221100,
        ),
        (
            0x9A8B7C6D5E4F3A2B1C0D9E8F7A6B5C4D3E2F1A0B9C8D7E6F5A4B3C2D1E0F9A8B,
            0x3344556677889900112233445566778899001122334455667788990011223344,
            0x123456789ABCDEF0FEDCBA9876543210123456789ABCDEF0FEDCBA9876543210,
            0xAAAAAAAAAAAAAAAA111111111111111122222222222222223333333333333333,
            0x5555555555555555666666666666666677777777777777778888888888888888,
        ),
    ]
    reasons: List[str] = []
    for idx, (d_true, k_true, r_val, z1, z2) in enumerate(cases):
        d_true %= n
        k_true %= n
        r_val %= n
        k_inv = pow(k_true, -1, n)
        s1 = (k_inv * (z1 + r_val * d_true)) % n
        s2 = (k_inv * (z2 + r_val * d_true)) % n
        try:
            d_got = int(recover_fn(z1, z2, r_val, s1, s2, n)) % n
        except Exception as exc:
            reasons.append(f"ECDSA_CASE_{idx}_EXCEPTION: {exc}")
            continue
        if d_got != d_true:
            reasons.append(f"ECDSA_CASE_{idx}_MISMATCH")
    return {"passed": len(reasons) == 0, "reasons": reasons, "cases_checked": len(cases)}


def verify_z3_modular_system(
    witness: Mapping[str, int],
    *,
    equations: Optional[List[Dict[str, int]]] = None,
) -> Dict[str, Any]:
    """Verify an integer witness `(x, y)` against a coupled modular congruence system.

    Default system:
      (7*x + 13*y) % 97 == 41
      (19*x + 5*y) % 97 == 62
      0 <= x < 97, 0 <= y < 97
    Also cross-checks Z3 solver availability when `z3-solver` is installed.
    """
    eqs = equations or [
        {"a": 7, "b": 13, "m": 97, "rhs": 41},
        {"a": 19, "b": 5, "m": 97, "rhs": 62},
    ]
    reasons: List[str] = []
    if "x" not in witness or "y" not in witness:
        return {"passed": False, "reasons": ["Z3_WITNESS_MISSING_XY"], "z3_available": _z3 is not None}
    x = int(witness["x"])
    y = int(witness["y"])
    for idx, eq in enumerate(eqs):
        m = int(eq["m"])
        if not (0 <= x < m and 0 <= y < m):
            reasons.append(f"Z3_BOUNDS_FAIL_EQ{idx}")
        if (int(eq["a"]) * x + int(eq["b"]) * y) % m != int(eq["rhs"]) % m:
            reasons.append(f"Z3_EQUATION_FAIL_EQ{idx}")

    z3_checked = False
    if _z3 is not None and not reasons:
        s = _z3.Solver()
        zx, zy = _z3.Ints("x y")
        s.add(zx == x, zy == y)
        for eq in eqs:
            m = int(eq["m"])
            s.add(zx >= 0, zx < m, zy >= 0, zy < m)
            s.add((int(eq["a"]) * zx + int(eq["b"]) * zy) % m == int(eq["rhs"]) % m)
        z3_checked = s.check() == _z3.sat
        if not z3_checked:
            reasons.append("Z3_SOLVER_REJECTED_WITNESS")

    return {
        "passed": len(reasons) == 0,
        "reasons": reasons,
        "z3_available": _z3 is not None,
        "z3_checked": z3_checked,
    }
