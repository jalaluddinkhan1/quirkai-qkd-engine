# QuirkAI QKD Distillation Engine

**Formal Technical Specification and Audit Manual**
*Version 1.0.0 — Information-Theoretic Security with ε ≤ 10⁻¹⁰*

---

## Executive Summary

The QuirkAI QKD Distillation Engine is a high-assurance implementation of the **Decoy-State BB84** Quantum Key Distribution protocol. It provides information-theoretic security — meaning its security follows from the laws of quantum mechanics, not computational hardness assumptions.

This documentation suite is the authoritative technical reference for:

- System architects evaluating the security model
- Cryptographers auditing the distillation stack
- Engineers integrating the engine into production infrastructure
- Researchers extending the protocol with new hardware

---

## Core Capabilities

| Capability | Detail |
|---|---|
| **Protocol** | Decoy-State BB84 with Weak Coherent Pulses (WCP) |
| **Security Proof** | Scarani-Renner (2008) composable finite-key bounds |
| **Privacy Amplification** | GF(2) Toeplitz matrix hashing |
| **Error Correction** | CASCADE with rigorous Shannon leakage accounting |
| **Authentication** | Wegman-Carter polynomial hashing in GF(2¹²⁷−1) |
| **Decoy Analysis** | Exact linear programming bounds (Ma et al. 2005) |
| **Standard** | ETSI GS QKD 014 compliant API |
| **Security Parameter** | ε ≤ 10⁻¹⁰ (target) |

---

## System Architecture Overview

The engine is structured as a layered distillation stack:

```
┌─────────────────────────────────┐
│      Quantum Channel (HAL)      │  Physical photon transmission
├─────────────────────────────────┤
│     Basis Reconciliation        │  Sifting & decoy categorisation
├─────────────────────────────────┤
│   CASCADE Error Correction      │  Interactive parity reconciliation
├─────────────────────────────────┤
│    Decoy-State LP Analysis      │  Single-photon yield & phase error
├─────────────────────────────────┤
│   Privacy Amplification (PA)    │  Toeplitz compression to secret key
├─────────────────────────────────┤
│  Wegman-Carter Authentication   │  IT-secure classical channel MAC
├─────────────────────────────────┤
│     Key Management (KMS)        │  ETSI QKD 014 key lifecycle
└─────────────────────────────────┘
```

---

## Quick Start

### Installation

```bash
git clone https://github.com/QuirkAI/QTquirk-main
cd QTquirk-main
pip install -r requirements.txt
```

### Basic Usage

```python
from qkd_system.core.qkd_protocol_engine import (
    QuantumKeyDistiller, DeviceParameters, SecurityParameters
)

device = DeviceParameters(distance_km=50.0)
security = SecurityParameters()
distiller = QuantumKeyDistiller(device, security, n_pulses=10**6)

result = distiller.run_round()
print(f"Secure key bits: {result['final_key_length']}")
print(f"Security parameter ε: {result['security_parameter']:.2e}")
```

### Run the Full Test Suite

```bash
pytest tests/ -v
```

### Build This Documentation

```bash
pip install mkdocs-material
mkdocs serve
```

---

## Documentation Map

| Page | Contents |
|---|---|
| [Physical Layer](physics.md) | Bosonic channel model, WCP photon statistics, fiber attenuation |
| [Cryptography & Security](cryptography.md) | Finite-key proofs, decoy LP bounds, Toeplitz hashing, Wegman-Carter |
| [Engineering Architecture](engineering.md) | Module design, distillation pipeline, performance optimisations |
| [Standards & Compliance](standards.md) | ETSI GS QKD 014 alignment, key management, certification notes |

---

## Security Statement

!!! warning "Simulation vs. Physical Hardware"
    The current implementation uses a **software simulation** of the quantum channel. The ε ≤ 10⁻¹⁰ target requires physical single-photon detectors (SNSPDs), a calibrated quantum random number generator, and side-channel-bounded hardware. See [SECURITY.md](../SECURITY.md) for residual limitations.

The cryptographic post-processing pipeline (privacy amplification, error correction, authentication) is **production-grade** and provides information-theoretic security given correct quantum measurement inputs.

---

*QTquirk v2.2 — MIT License. See [LICENSE](../LICENSE).*
