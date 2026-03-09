# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| 2.2.x | ✅ |
| 1.0.x | ❌ (deprecated) |

## Reporting a Vulnerability

**Do not open a public GitHub issue for security vulnerabilities.**

Open a [GitHub Security Advisory](https://github.com/QuirkAI/QTquirk-main/security/advisories/new)
(private, visible only to maintainers) with:

- Type of vulnerability (side-channel, implementation flaw, protocol weakness)
- Detailed description and steps to reproduce
- Potential impact assessment
- Suggested fix or mitigation (if known)

**Response timeline**: acknowledgement within 48 hours; patch within 30 days.

We follow responsible disclosure — patches are prepared before public disclosure,
and reporters receive credit in the advisory (with permission).

## Threat Model

See [THREAT_MODEL.md](THREAT_MODEL.md) for the full adversary model. In summary:

| Attack | Mitigation |
|---|---|
| Photon-Number-Splitting (PNS) | Decoy-state LP bounds (Ma et al. 2005) |
| Intercept-resend | QBER > 11% → protocol abort |
| Classical channel MITM | Wegman-Carter authentication, ε_auth ≤ 2⁻¹²⁷ |
| Detector side-channel | MDI-QKD variant (fully immune) |
| Unlimited computation | Information-theoretic proofs (no computational assumptions) |

## Residual Limitations

- This is a **software simulation engine**. Physical deployment requires certified
  quantum hardware (single-photon detectors, QRNG, optical phase modulators).
- The initial pre-shared authentication key must be distributed via a trusted channel.
- Host-level side-channel resistance (power, timing) depends on the deployment environment.

## Verified Properties

Cryptographic primitives are verified against published proofs and property-based tests:

- `tests/crypto_verification/test_privacy_amplification.py` — GF(2) linearity, FFT vs. naive, LHL output length
- `tests/crypto_verification/test_authentication.py` — field properties, ε-universality, OTP secrecy
- `tests/crypto_verification/test_decoy_state.py` — Hoeffding/Serfling bounds, LP decoy analysis
- `proofs/formal_security.py` — formal security invariants
