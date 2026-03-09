# Threat Model and Security Analysis

## Adversary Capabilities
We assume the standard QKD adversary model (Eve):
1. **Full control of the quantum channel**: Eve can intercept, delay, measure, resend, and entangle any quantum states traversing the fiber.
2. **Read-only access to classical channel**: Eve can read all classical messages but cannot perfectly forge them (due to info-theoretic authentication).
3. **Unlimited computational power**: Eve is not bound by computational complexity (e.g., breaking RSA/ECC is trivial).

## Attack Vectors & Mitigations

### 1. Photon-Number-Splitting (PNS) Attack
**Threat**: The laser sometimes emits multi-photon pulses. Eve splits a photon, keeping one and sending the other to Bob.
**Mitigation**: **Decoy-State Protocol**. We implement exact Linear Programming bounds (Ma et al. 2005) to estimate the single-photon yield and securely discard multi-photon contributions.

### 2. Man-in-the-Middle (MITM) on Classical Channel
**Threat**: Eve intercepts Bob's sifting messages and replaces them, spoofing Alice and Bob to each other.
**Mitigation**: **Wegman-Carter Authentication**. The classical channel is authenticated using universal polynomial hashing over a large finite field, guaranteeing an impersonation probability bounded by `ε_Auth`.

### 3. Intercept-Resend Attack
**Threat**: Eve measures every pulse in a random basis and resends a new pulse to Bob according to her result.
**Mitigation**: **BB84 Parameter Estimation**. This attack introduces a theoretical minimum Quantum Bit Error Rate (QBER) of 25%. Our system aborts protocol execution if QBER exceeds the threshold.

### 4. Implementation/Side-Channel Attacks
**Threat**: Physical hardware leaks information through timing, power, or detector blinding.
**Mitigation**:
- The `attacks/side_channel_suite.py` module defines checks for timing leakage and SPA resistance.
- All core operations (e.g., GF(2) parity, Toeplitz hashing) avoid branching on secret data to reduce timing side channels.

## Residual Risks
- The current implementation is a software engine. True security relies on the physics of the deployed hardware (e.g., true QRNGs, actual single-photon detectors).
- If the initial pre-shared authentication key is compromised, the classical channel MITM protection fails over.
