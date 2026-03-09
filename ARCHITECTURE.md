# QTquirk — System Architecture

## Protocol Pipeline

```
Quantum Channel
    │  SimulatedFiberChannel / RealHardwareChannel (Qiskit)
    │  Physics: temperature-corrected α, splice/connector loss,
    │           dead-time corrected η_det, Raman noise (WDM)
    ▼
Basis Reconciliation & Sifting
    │  Decoy-state intensity tagging: signal (μ_s), decoy (μ_d), vacuum
    │  X/Z basis post-selection
    ▼
CASCADE Error Correction
    │  Binary search parity exchange; λ_EC = f_EC · n · H₂(QBER)
    │  f_EC = 1.05–1.16 (efficiency above Shannon limit)
    ▼
Decoy-State Parameter Estimation          [decoy_state.py]
    │  Linear programming bounds on (Y₁, e₁) — Ma et al. PRA 72 (2005)
    │  Hoeffding bounds for gain estimation (i.i.d. Bernoulli)
    │  Serfling bounds for phase error (sampling without replacement)
    ▼
Finite-Key Security Evaluation
    │  ℓ = s₁·[1−H₂(φ₁)] − λ_EC − 2·log₂(1/ε_PA)
    │        − log₂(2/ε_cor) − log₂(1/ε_sec) − c_auth − Δ₂ₙ𝒹
    │  Δ₂ₙ𝒹 = √(s₁·V(e₁)) · Φ⁻¹(1−ε)  [Hayashi-Tomamichel 2nd order]
    ▼
Privacy Amplification                     [privacy_amplification.py]
    │  GF(2) Toeplitz matrix hashing
    │  Seed: os.urandom (CSPRNG, independent of NumPy RNG)
    │  Algorithm: scipy.signal.fftconvolve — true O(n log n)
    │  Safety: |FFT rounding error| ≤ n²·2⁻⁵² < 0.5 for n ≤ 47M
    ▼
Wegman-Carter Authentication              [authentication.py]
    │  Polynomial hash in GF(2¹²⁷−1) with one-time pad
    │  Forging probability ε_auth ≤ (n_blocks−1) / (2¹²⁷−1) ≈ 2⁻¹²⁷
    │  c_auth = 2 × tag_length × 8 bits consumed per round
    ▼
Final secret key (composable ε-security)
```

## Module Map

| Module | Responsibility |
|---|---|
| `core/qkd_protocol_engine.py` | Main orchestrator: BB84 pipeline, device simulation |
| `core/optimized_qkd.py` | Advanced protocols: TF-QKD, DLCZ repeaters, MDI-QKD |
| `protocol/privacy_amplification.py` | GF(2) Toeplitz hash, O(n log n) FFT implementation |
| `protocol/decoy_state.py` | LP decoy bounds, Hoeffding/Serfling statistical analysis |
| `protocol/authentication.py` | Wegman-Carter information-theoretic authentication |
| `hardware/quantum_channel.py` | Fiber physics: PLOB bound, temperature correction, Raman noise |

## Key Design Decisions

**FFT-based Toeplitz hashing** — `scipy.signal.fftconvolve` gives genuine O(n log n).
`numpy.convolve` is always O(n²) regardless of input size; it is not used here.

**Hoeffding vs. Serfling** — gain estimation Q_μ = n_det / N_sent involves i.i.d.
Bernoulli trials → Hoeffding bound. Phase error estimation samples without replacement
from the sifted key → Serfling bound (tighter; uses the finite-population correction).

**PLOB bound separation** — the repeaterless capacity C = −log₂(1−η) uses fiber-only
η_ch (not composite η_ch × η_det) to match the Pirandola 2017 definition. Three variants
are returned: channel-only, practical (with detector), and composite.

**TF-QKD single-arm detection** — gain ∝ η_half = √η_AB, achieved by single-photon
events at the relay (not coincidence detection which would give η_half² = η_AB, identical
to BB84). Phase randomisation is continuous uniform [0, 2π); discrete {0, π} breaks the
security proof.

**DLCZ repeater rate** — R ∝ η_half_seg (linear in segment transmissivity) because
entanglement is heralded by a single photon click at the midpoint BSM station, not by
two-photon coincidence across the full distance.

## Security Parameter Budget

```
ε_total ≤ ε_cor   (error correction failure)
        + ε_EC    (parameter estimation confidence)
        + ε_PA    (privacy amplification — Leftover Hash Lemma)
        + ε_auth  (authentication forgery)

Default: each ε_i = 2.5×10⁻¹¹  →  ε_total ≤ 10⁻¹⁰
```
