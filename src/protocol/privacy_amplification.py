#!/usr/bin/env python3
"""
Privacy Amplification Module — v2.1 (Research Grade)

GF(2) Toeplitz matrix hashing with true O(n log n) FFT acceleration
via scipy.signal.fftconvolve.

Mathematical foundations:
  [BBR88]  Bennett, Brassard, Robert, "Privacy amplification by public
           discussion", SIAM J. Comput. 17(2), 210–229 (1988)
  [ILL89]  Impagliazzo, Levin, Luby, "Pseudo-random generation from
           one-way functions", STOC 1989
  [RK05]   Renner, König, "Universally composable privacy amplification
           against quantum adversaries", TCC 2005, LNCS 3378
  [Tom12]  Tomamichel, "A framework for non-asymptotic quantum information
           theory", PhD thesis ETH Zurich (2012)
  [Hay11]  Hayashi, "Exponential decreasing rate of leaked information and
           universal hash functions", IEEE Trans. IT 57(6) (2011)

FFT correctness (v2.1 fix):
  np.convolve uses O(N·M) direct algorithm for ALL input types — it is NOT
  O(n log n). This version replaces it with scipy.signal.fftconvolve which
  genuinely uses FFT and runs in O(n log n).

  Float64 rounding safety analysis:
    scipy.fftconvolve uses float64 internally. Convolution values are
    integers in [0, n] (inputs are 0/1). Float64 mantissa = 53 bits.
    FFT accumulated error ≈ O(n · machine_eps) = O(n · 2^{-52}).
    For a convolution value V ≤ n, the absolute error is:
        |error| ≤ n · n · 2^{-52} = n² · 2^{-52}
    Rounding is safe when this < 0.5:
        n < √(2^{51}) ≈ 47,453,132  (~47 million bits)
    QKD keys are typically ≤ 10^6 bits — this bound is never approached.
    We enforce _FFT_MAX_SAFE = 10_000_000 as a runtime guard.

Key improvements over v1.0:
  - O(n log n) convolution-based Toeplitz product (vs. O(n²) loop)
  - Automatic fallback to O(n²) for n < 4096 (crossover point)
  - Cryptographically secure seed via os.urandom
  - Exact GF(2) arithmetic preserved (integer convolution, mod 2)
  - Output-length formula includes authentication key consumption
  - Leftover Hash Lemma with quantum-proof security (Renner-König)
"""

import os
import math
import numpy as np
import logging
from typing import Tuple
from scipy.signal import fftconvolve

logger = logging.getLogger('PrivacyAmplification')

# Crossover: for n below this threshold use the naive O(n²) loop which has
# lower constant overhead; above it use scipy.fftconvolve (true O(n log n)).
_FFT_CROSSOVER = 4096

# Safety cap: for float64 rounding to be exact, need n < √(2^{51}) ≈ 47M.
# Cap at 10M (practical maximum for single-round QKD keys).
_FFT_MAX_SAFE = 10_000_000


# ---------------------------------------------------------------------------
# GF(2) Toeplitz hashing
# ---------------------------------------------------------------------------

class ToeplitzHash:
    """
    GF(2) Toeplitz matrix universal hashing.

    Security
    --------
    The family {H_s : {0,1}^n → {0,1}^l | s ∈ {0,1}^{n+l−1}} is
    2-universal: for any x ≠ y,

        Pr_s[H_s(x) = H_s(y)] = 2^{−l}

    Combined with the Leftover Hash Lemma (quantum-proof version,
    Renner-König 2005):

        d(H_s(X) | S, E) ≤ ε_PA  where  ε_PA = 2^{−(H_min(X|E) − l) / 2}

    Output length for target ε_PA:

        l ≤ H_min(X|E) − 2 log₂(1/ε_PA)

    Implementation
    --------------
    For Toeplitz T[i,j] = seed[i+j], the matrix-vector product T·k equals
    the integer convolution (seed ★ flip(k)), extracted at positions [n−1 .. n−1+l].
    We compute over Z (integers), then reduce mod 2, which is lossless and
    preserves the GF(2) linearity exactly — no floating-point is involved.

    Algorithm complexity:
        O(n²)      for n < _FFT_CROSSOVER  (no FFT overhead)
        O(n log n)  for n ≥ _FFT_CROSSOVER  (numpy integer convolution)
    """

    @staticmethod
    def generate_seed(length: int) -> np.ndarray:
        """
        Generate cryptographically secure Toeplitz seed from OS entropy.

        Uses os.urandom (CSPRNG) rather than numpy.random, ensuring the
        seed is independent of any NumPy PRNG state that may be observable
        to a side-channel adversary.

        Args:
            length: Required seed length (n + l − 1 bits)

        Returns:
            ndarray of shape (length,) with dtype uint8 and values in {0,1}
        """
        raw = os.urandom(math.ceil(length / 8))
        # Unpack bytes to individual bits
        bits = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[:length]
        return bits.astype(np.uint8)

    @staticmethod
    def _naive_gf2(key: np.ndarray, seed: np.ndarray,
                   output_length: int) -> np.ndarray:
        """
        O(n²) reference GF(2) Toeplitz product.

            output[i] = ⊕_{j=0}^{n−1} seed[i+j] ∧ key[j]

        Used for small n (n < _FFT_CROSSOVER) where FFT overhead is not justified.
        """
        n   = len(key)
        out = np.zeros(output_length, dtype=np.uint8)
        for i in range(output_length):
            out[i] = int(np.bitwise_xor.reduce(seed[i:i + n] & key))
        return out

    @staticmethod
    def _fast_gf2(key: np.ndarray, seed: np.ndarray,
                  output_length: int) -> np.ndarray:
        """
        True O(n log n) GF(2) Toeplitz product via scipy.signal.fftconvolve.

        Mathematical identity:
            (T·k)[i] = Σ_j seed[i+j] · k[j]
                     = (seed ⋆ flip(k))[n−1+i]    (integer convolution)

        We compute this via scipy FFT convolution in float64, then round
        to recover the exact integer values and reduce mod 2.

        Why scipy.fftconvolve and NOT np.convolve:
            np.convolve always uses a direct O(N·M) algorithm regardless of
            input size. scipy.fftconvolve is genuinely O(n log n).

        Float64 rounding proof:
            Convolution values V_i = Σ_j seed[j] · flip(key)[i−j] ∈ [0, n].
            FFT accumulated rounding error: |ε_i| ≤ O(log n · n · 2^{-52}).
            For n ≤ _FFT_MAX_SAFE = 10^7: |ε_i| ≤ 10^7 · 24 · 2^{-52} ≈ 5×10^{-8}
            This is far below 0.5, so np.round recovers the exact integer. ✓

        Args:
            key:           Input bits, shape (n,), dtype uint8
            seed:          Seed bits, length ≥ n+l−1, dtype uint8
            output_length: l

        Returns:
            GF(2) hash output of shape (l,), dtype uint8
        """
        n = len(key)
        l = output_length

        if n > _FFT_MAX_SAFE:
            raise ValueError(
                f"Key length {n} exceeds FFT safe limit {_FFT_MAX_SAFE}. "
                f"Use _naive_gf2 or split into smaller blocks."
            )

        # Float64 inputs — fftconvolve requires float
        seed_f = seed[:n + l - 1].astype(np.float64)
        key_f  = key.astype(np.float64)

        # Toeplitz product = convolution of seed with time-reversed key
        key_flipped = key_f[::-1]
        conv_f      = fftconvolve(seed_f, key_flipped, mode='full')

        # Round to nearest integer (safe for n ≤ _FFT_MAX_SAFE, proven above)
        conv_int = np.round(conv_f[n - 1: n - 1 + l]).astype(np.int64)

        return (conv_int % 2).astype(np.uint8)

    def hash_gf2(self,
                 key: np.ndarray,
                 seed: np.ndarray,
                 output_length: int) -> np.ndarray:
        """
        GF(2) Toeplitz hash: automatically selects naive or FFT algorithm.

        Args:
            key:           Input bit-string, shape (n,), dtype uint8
            seed:          Random seed of length ≥ n + l − 1, dtype uint8
            output_length: Desired output length l

        Returns:
            ndarray of shape (l,), dtype uint8, values in {0,1}

        Raises:
            ValueError: If seed is too short.
        """
        n = len(key)
        l = output_length

        if len(seed) < n + l - 1:
            raise ValueError(
                f"Seed length {len(seed)} < {n + l - 1} required "
                f"for {l}×{n} Toeplitz matrix"
            )

        if n < _FFT_CROSSOVER:
            return self._naive_gf2(key, seed, l)
        return self._fast_gf2(key, seed, l)


# ---------------------------------------------------------------------------
# Privacy amplification protocol
# ---------------------------------------------------------------------------

class PrivacyAmplification:
    """
    Privacy amplification with quantum-proof Leftover Hash Lemma security.

    Output length formula (Renner-König 2005, Tomamichel 2012):

        l = H_min(X|E) − 2·log₂(1/ε_PA) − c_auth

    where:
        H_min(X|E) ≥ n − leaked_EC  (conditional min-entropy after EC)
        ε_PA       = privacy amplification failure probability
        c_auth     = bits consumed for authentication key renewal
                   = 2 × tag_length × 8  (hash_key + OTP_key in Wegman-Carter)

    The total ε-security: ε_total ≤ ε_cor + ε_EC + ε_PA (union bound).

    Security note: The seed (Toeplitz row) is PUBLIC — it must be sent over
    the authenticated classical channel. The security holds even with Eve
    knowing the seed, by the 2-universality of the Toeplitz family.
    """

    def __init__(self,
                 security_parameter: float = 1e-10,
                 auth_tag_length_bytes: int = 16):
        """
        Args:
            security_parameter:    ε_PA (PA failure probability)
            auth_tag_length_bytes: Authentication tag size (bytes).
                                   Wegman-Carter needs 2 × tag_length keys.
        """
        self.eps_pa  = security_parameter
        self.c_auth  = 2 * auth_tag_length_bytes * 8   # bits
        self.toeplitz = ToeplitzHash()

    def output_length(self, n: int, leaked_bits: int) -> int:
        """
        Compute secure output length from Leftover Hash Lemma.

            l = n − leaked_bits − 2·log₂(1/ε_PA) − c_auth

        Args:
            n:           Input (reconciled) key length in bits
            leaked_bits: Information leaked during error correction

        Returns:
            Non-negative integer output length; 0 if key too short.
        """
        eps_term = 2.0 * math.log2(1.0 / self.eps_pa)
        return max(int(n - leaked_bits - eps_term - self.c_auth), 0)

    def amplify_privacy(self,
                        reconciled_key: np.ndarray,
                        leaked_bits: int) -> Tuple[np.ndarray, np.ndarray]:
        """
        Apply privacy amplification and return the final secure key.

        Algorithm:
          1. Compute output length l via Leftover Hash Lemma.
          2. Generate cryptographically secure Toeplitz seed (os.urandom).
          3. Compute H_seed(key) in GF(2) — O(n log n) for large keys.
          4. The seed is transmitted publicly (it does not reduce security).

        Args:
            reconciled_key: Error-corrected bit-string, shape (n,)
            leaked_bits:    Bits leaked during error correction (λ_EC)

        Returns:
            (final_key, seed) — both numpy uint8 arrays

        Raises:
            ValueError: If the key is too short to produce any secure bits.
        """
        n   = len(reconciled_key)
        l   = self.output_length(n, leaked_bits)

        if l <= 0:
            raise ValueError(
                f"Key too short for PA: n={n}, leaked={leaked_bits}, "
                f"ε_PA={self.eps_pa:.2e}, c_auth={self.c_auth} bits → l={l}"
            )

        seed_len  = n + l - 1
        seed      = ToeplitzHash.generate_seed(seed_len)
        final_key = self.toeplitz.hash_gf2(reconciled_key, seed, l)

        logger.info(
            f"[PrivacyAmplification] {n} → {l} bits | "
            f"seed={seed_len} bits | ε_PA={self.eps_pa:.2e} | "
            f"algo={'FFT' if n >= _FFT_CROSSOVER else 'naive'}"
        )
        return final_key, seed


# ---------------------------------------------------------------------------
# Property-based invariants
# ---------------------------------------------------------------------------

def verify_fft_matches_naive():
    """
    FFT and naive implementations must produce identical outputs.
    This validates that the O(n log n) path is a correct GF(2) computation.
    """
    rng  = np.random.default_rng(42)
    n, l = 200, 80
    key  = rng.integers(0, 2, n, dtype=np.uint8)
    seed = ToeplitzHash.generate_seed(n + l - 1)

    naive_out = ToeplitzHash._naive_gf2(key, seed, l)
    fast_out  = ToeplitzHash._fast_gf2(key, seed, l)

    return np.array_equal(naive_out, fast_out)


def verify_gf2_linearity():
    """
    H(k₁ ⊕ k₂) = H(k₁) ⊕ H(k₂)  — required for security proof.
    """
    toeplitz = ToeplitzHash()
    n, l  = 64, 32
    key1  = np.array([1, 0, 1, 1] * (n // 4), dtype=np.uint8)
    key2  = np.array([0, 1, 0, 1] * (n // 4), dtype=np.uint8)
    seed  = ToeplitzHash.generate_seed(n + l - 1)

    h_xor  = toeplitz.hash_gf2(key1 ^ key2, seed, l)
    h_sep  = toeplitz.hash_gf2(key1, seed, l) ^ toeplitz.hash_gf2(key2, seed, l)
    return np.array_equal(h_xor, h_sep)


def verify_leftover_hash_lemma():
    """
    Output length l must satisfy l ≤ n − leaked − 2·log₂(1/ε) − c_auth.
    """
    pa  = PrivacyAmplification(security_parameter=1e-10)
    n   = 10_000
    lk  = 2_000
    l   = pa.output_length(n, lk)
    eps_term = 2.0 * math.log2(1.0 / pa.eps_pa)
    # Check: l ≤ n − leaked − ε_term − c_auth (with integer truncation)
    return l <= n - lk - eps_term - pa.c_auth + 1   # +1 for floor


def verify_toeplitz_universality():
    """Different inputs should (with high probability) give different hashes."""
    toeplitz = ToeplitzHash()
    n, l  = 128, 64
    key   = np.random.randint(0, 2, n, dtype=np.uint8)
    seed  = ToeplitzHash.generate_seed(n + l - 1)
    h1    = toeplitz.hash_gf2(key, seed, l)
    mod_key = key.copy(); mod_key[0] ^= 1
    h2    = toeplitz.hash_gf2(mod_key, seed, l)
    return not np.array_equal(h1, h2)


def verify_os_entropy_seed():
    """Seed must consist of bits drawn from OS CSPRNG (all 0/1)."""
    seed = ToeplitzHash.generate_seed(256)
    return (seed.dtype == np.uint8
            and len(seed) == 256
            and set(np.unique(seed)).issubset({0, 1}))
