"""
QKD Protocol Module

Pure mathematical implementations of QKD cryptographic primitives.
Testable without hardware dependencies.

Modules:
- privacy_amplification: GF(2) Toeplitz matrix hashing
- decoy_state: Linear programming decoy-state analysis  
- authentication: Wegman-Carter information-theoretic authentication
"""

from .privacy_amplification import (
    ToeplitzHash, 
    PrivacyAmplification,
    verify_toeplitz_universality,
    verify_gf2_linearity,
    verify_leftover_hash_lemma
)

from .decoy_state import (
    PoissonWeights,
    LinearProgrammingBounds,
    DecoyStateAnalyzer,
    verify_lp_feasibility,
    verify_poisson_normalization,
    verify_security_parameter_scaling
)

from .authentication import (
    MersenneField,
    PolynomialHash,
    WegmanCarterAuth,
    verify_field_properties,
    verify_universal_hashing,
    verify_information_theoretic_security,
    verify_one_time_pad_security,
    verify_constant_time_verification
)

__all__ = [
    'ToeplitzHash', 'PrivacyAmplification',
    'PoissonWeights', 'LinearProgrammingBounds', 'DecoyStateAnalyzer',
    'MersenneField', 'PolynomialHash', 'WegmanCarterAuth',
    'verify_toeplitz_universality', 'verify_gf2_linearity', 'verify_leftover_hash_lemma',
    'verify_lp_feasibility', 'verify_poisson_normalization', 'verify_security_parameter_scaling',
    'verify_field_properties', 'verify_universal_hashing', 'verify_information_theoretic_security',
    'verify_one_time_pad_security', 'verify_constant_time_verification'
]
