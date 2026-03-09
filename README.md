# QTquirk — Quantum Key Distribution Engine

Research-grade implementation of Decoy-State BB84 Quantum Key Distribution
with information-theoretic security, finite-key analysis, and advanced protocol support
(Twin-Field QKD, DLCZ quantum repeaters, MDI-QKD).

## Security Summary

| Property | Value | Reference |
|---|---|---|
| Security parameter | ε ≤ 10⁻¹⁰ (composable) | Renner, König — TCC 2005 |
| Protocol | Decoy-state BB84 | Lo, Ma, Chen — PRA 72 (2005) |
| Finite-key formula | Scarani-Renner + Hayashi-Tomamichel 2nd-order | PRL 100 (2008); ETH thesis (2012) |
| Privacy amplification | GF(2) Toeplitz — O(n log n) via FFT | Bennett et al. (1988); Renner (2005) |
| Authentication | Wegman-Carter, GF(2¹²⁷−1), ε ≤ 2⁻¹²⁷ | Wegman, Carter (1981) |
| Statistical bounds | Hoeffding (gains) + Serfling (phase error) | Serfling, Ann. Statist. (1974) |
| PLOB comparison | TF-QKD beats repeaterless bound at L > 400 km | Pirandola et al., Nat. Commun. (2017) |

## Protocol Stack

```
Quantum channel (simulated fiber / Qiskit hardware)
    ↓  photon transmission, loss, dark counts, dead-time
Basis reconciliation & sifting
    ↓  decoy-state intensity tagging (signal / decoy / vacuum)
CASCADE error correction
    ↓  λ_EC bits of leakage tracked exactly
Decoy-state parameter estimation
    ↓  LP bounds on (Y₁, e₁) — Ma et al. 2005
Finite-key security evaluation
    ↓  s₁·[1−H₂(φ₁)] − λ_EC − 2log₂(1/ε_PA) − Δ₂ₙ𝒹
Privacy amplification — GF(2) Toeplitz hashing
    ↓  O(n log n) scipy.fftconvolve, float64 safety proven
Wegman-Carter authentication (one-time pad + polynomial hash)
    ↓
Final secret key
```

## Advanced Protocols (v2.2)

| Protocol | Key Rate Scaling | vs. Standard BB84 | Reference |
|---|---|---|---|
| Twin-Field QKD | ∝ √η_AB | Beats PLOB bound for L > ~400 km | Lucamarini et al., Nature 557 (2018) |
| DLCZ Repeaters | ∝ η_half_seg | Non-zero rate at any distance | Duan et al., Nature 414 (2001) |
| MDI-QKD | ∝ η_A · η_B | Immune to all detector attacks | Lo, Curty, Qi, PRL 108 (2012) |

## Installation

```bash
pip install -r requirements.txt
```

Core dependencies: `numpy`, `scipy` (FFT-based Toeplitz hashing), `qiskit` (optional, for hardware).

## Quick Start

```python
from src.qkd_system.core.qkd_protocol_engine import DeviceParameters, SecurityParameters

dp = DeviceParameters(distance_km=50.0, detector_efficiency=0.85)
sp = SecurityParameters(security_parameter=1e-10)
```

```python
# Advanced protocols
from src.qkd_system.core.optimized_qkd import AdvancedQKDSimulator

sim = AdvancedQKDSimulator(tf_distance_km=200.0, repeater_distance_km=1000.0)
results = sim.benchmark()
```

## Repository Layout

```
src/
├── qkd_system/
│   ├── core/
│   │   ├── qkd_protocol_engine.py    # Main BB84 engine
│   │   ├── optimized_qkd.py          # TF-QKD, DLCZ, MDI-QKD
│   │   └── secure_qkd_implementation.py
│   └── utils/
│       └── ...                        # Diagnostics, benchmarking
src/
├── protocol/
│   ├── privacy_amplification.py       # GF(2) Toeplitz, O(n log n)
│   ├── decoy_state.py                 # LP bounds, Hoeffding/Serfling
│   └── authentication.py             # Wegman-Carter GF(2¹²⁷-1)
└── hardware/
    └── quantum_channel.py             # Fiber physics, PLOB bound, Raman noise
tests/
└── crypto_verification/               # Property-based invariant tests
examples/                              # Runnable demonstrations
attacks/                               # Side-channel analysis
proofs/                                # Formal security verification
```

## Security Architecture

**Information-theoretic guarantees** — security holds against adversaries with unlimited
computational power, including quantum computers.

**Composable security** — the ε-security parameter combines linearly across protocol
stages (union bound), giving an end-to-end guarantee suitable for use in larger systems.

**Threat model**: full quantum-channel control (intercept/resend, PNS, beam splitting),
passive classical-channel eavesdropping, unlimited computation. See [THREAT_MODEL.md](THREAT_MODEL.md).

## Standards Compliance

- ETSI GS QKD 014 key management API structure
- Scarani-Renner (2008) finite-key security proof
- Composable security framework (Renner 2005)

## License

MIT — see [LICENSE](LICENSE).
