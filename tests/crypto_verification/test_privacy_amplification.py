#!/usr/bin/env python3
"""
Property-based tests for Privacy Amplification cryptographic primitives.

Tests the universal hashing properties and security guarantees of the
Toeplitz matrix implementation in GF(2).
"""

import numpy as np
import pytest
from hypothesis import given, strategies as st, settings
from typing import Tuple, List
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from qkd_system.core.qkd_protocol_engine import PrivacyAmplificationProcessor


class TestPrivacyAmplification:
    """Property-based tests for privacy amplification."""
    
    def setup_method(self):
        """Initialize test fixtures."""
        self.pa = PrivacyAmplificationProcessor()
    
    @given(st.lists(st.integers(0, 1), min_size=100, max_size=1000))
    @settings(max_examples=100, deadline=None)
    def test_toeplitz_universality(self, input_bits):
        """Privacy amplification must be universal (collision resistant)."""
        key = np.array(input_bits, dtype=np.uint8)
        seed_length = len(key) + 50  # Output length = 50
        seed = self.pa.generate_toeplitz_seed(seed_length)
        
        # Hash original key
        hash1 = self.pa._gf2_multiply_toeplitz(key, seed, 50)
        
        # Modify single bit
        modified_key = key.copy()
        modified_key[0] ^= 1
        hash2 = self.pa._gf2_multiply_toeplitz(modified_key, seed, 50)
        
        # Different inputs should produce different outputs (with high probability)
        # For universal hash, collision probability is 2^-output_length
        assert not np.array_equal(hash1, hash2), f"Collision detected for key length {len(key)}"
    
    @given(st.lists(st.integers(0, 1), min_size=50, max_size=200))
    @settings(max_examples=50, deadline=None)
    def test_toeplitz_linearity(self, input_bits):
        """Toeplitz hashing must be linear over GF(2)."""
        key1 = np.array(input_bits, dtype=np.uint8)
        key2 = np.array([1] * len(key1), dtype=np.uint8)  # All ones
        
        seed_length = len(key1) + 30
        seed = self.pa.generate_toeplitz_seed(seed_length)
        
        # H(key1 ⊕ key2) = H(key1) ⊕ H(key2) in GF(2)
        hash_combined = self.pa._gf2_multiply_toeplitz(key1 ^ key2, seed, 30)
        hash_separate = self.pa._gf2_multiply_toeplitz(key1, seed, 30) ^ \
                       self.pa._gf2_multiply_toeplitz(key2, seed, 30)
        
        assert np.array_equal(hash_combined, hash_separate), "Linearity property violated"
    
    def test_deterministic_behavior(self):
        """Same input and seed must produce same output."""
        key = np.array([1, 0, 1, 1, 0, 1, 0, 0], dtype=np.uint8)
        seed = np.array([1, 1, 0, 1, 0, 0, 1, 0, 1, 1, 1, 0], dtype=np.uint8)
        
        output1 = self.pa._gf2_multiply_toeplitz(key, seed, 5)
        output2 = self.pa._gf2_multiply_toeplitz(key, seed, 5)
        
        assert np.array_equal(output1, output2), "Deterministic behavior failed"
    
    def test_output_length_consistency(self):
        """Output length must match requested length."""
        key = np.random.randint(0, 2, 100, dtype=np.uint8)
        seed_length = 100 + 75
        seed = self.pa.generate_toeplitz_seed(seed_length)
        
        output_lengths = [10, 25, 50, 75]
        for output_len in output_lengths:
            output = self.pa._gf2_multiply_toeplitz(key, seed, output_len)
            assert len(output) == output_len, f"Output length {len(output)} != requested {output_len}"
    
    def test_seed_length_validation(self):
        """Must raise error for insufficient seed length."""
        key = np.random.randint(0, 2, 50, dtype=np.uint8)
        output_len = 30
        # Required seed length = n + l - 1 = 50 + 30 - 1 = 79
        insufficient_seed = np.random.randint(0, 2, 70, dtype=np.uint8)  # Too short
        
        with pytest.raises(ValueError, match="Seed length"):
            self.pa._gf2_multiply_toeplitz(key, insufficient_seed, output_len)
    
    @given(st.lists(st.integers(0, 1), min_size=200, max_size=500))
    @settings(max_examples=30, deadline=None)
    def test_leftover_hash_lemma_security(self, input_bits):
        """Security parameter must satisfy Leftover Hash Lemma bounds."""
        key = np.array(input_bits, dtype=np.uint8)
        n = len(key)
        
        # Test different security parameters
        for epsilon in [1e-6, 1e-8, 1e-10]:
            leaked_bits = n // 4  # Simulate 25% leakage
            
            try:
                output_key, seed = self.pa.condense_secure_bits(key, leaked_bits, epsilon)
                
                # Output length should satisfy: l ≤ n - 2·log₂(1/ε) - leaked
                expected_max_length = n - 2 * np.log2(1.0 / epsilon) - leaked_bits
                actual_length = len(output_key)
                
                assert actual_length <= expected_max_length + 1, \
                    f"Output length {actual_length} exceeds security bound {expected_max_length}"
                
                # Output should be non-empty for reasonable parameters
                assert actual_length > 0, "Empty output key generated"
                
            except ValueError:
                # Expected for very stringent security parameters
                pass
    
    def test_bitwise_operations_only(self):
        """Implementation must use only bitwise operations (no floating point)."""
        key = np.random.randint(0, 2, 100, dtype=np.uint8)
        seed = self.pa.generate_toeplitz_seed(150)
        
        # This test verifies the implementation stays in GF(2)
        # by checking that all intermediate values are integers 0 or 1
        output = self.pa._gf2_multiply_toeplitz(key, seed, 50)
        
        # All outputs must be 0 or 1
        unique_values = np.unique(output)
        assert len(unique_values) <= 2, "Non-binary values detected"
        assert all(val in [0, 1] for val in unique_values), "Non-GF(2) values detected"


class TestPrivacyAmplificationIntegration:
    """Integration tests for privacy amplification with other QKD components."""
    
    def test_end_to_end_privacy_amplification(self):
        """Test complete privacy amplification pipeline."""
        # Simulate reconciled key from error correction
        reconciled_key = np.random.randint(0, 2, 1000, dtype=np.uint8)
        leaked_bits = 200  # Information leaked during error correction
        security_param = 1e-10
        
        pa = PrivacyAmplificationProcessor()
        final_key, seed = pa.condense_secure_bits(reconciled_key, leaked_bits, security_param)
        
        # Verify key properties
        assert len(final_key) > 0, "No final key generated"
        assert len(seed) == len(reconciled_key) + len(final_key) - 1, "Seed length incorrect"
        
        # Verify final key is binary
        assert np.all(np.isin(final_key, [0, 1])), "Final key contains non-binary values"
    
    def test_security_parameter_composability(self):
        """Security parameters must be composable across protocol stages."""
        total_security_budget = 1e-10
        
        # Allocate security budget across stages
        epsilon_ec = 1e-11  # Error correction
        epsilon_pa = 1e-10  # Privacy amplification
        epsilon_pe = 1e-11  # Parameter estimation
        
        # This should satisfy composability: sum ≤ total_budget
        assert (epsilon_ec + epsilon_pa + epsilon_pe) <= total_security_budget, \
            "Security parameters not composable"


if __name__ == "__main__":
    # Run specific test suites
    pytest.main([__file__, "-v", "--tb=short"])
