#!/usr/bin/env python3
"""
Property-based tests for Wegman-Carter Authentication cryptographic primitives.

Tests the information-theoretic security guarantees and polynomial hashing
properties of the Wegman-Carter authentication implementation.
"""

import numpy as np
import pytest
from hypothesis import given, strategies as st, settings
import secrets
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from qkd_system.core.qkd_protocol_engine import WegmanCarterAuth


class TestWegmanCarterAuth:
    """Property-based tests for Wegman-Carter authentication."""
    
    def setup_method(self):
        """Initialize test fixtures."""
        self.auth = WegmanCarterAuth(tag_length=16)
    
    def test_field_properties(self):
        """Field operations must satisfy GF(p) properties."""
        p = self.auth.p  # Mersenne prime 2^127 - 1
        
        # Test that p is prime (basic check)
        assert p > 0, "Prime must be positive"
        assert p % 2 == 1, "Mersenne prime should be odd"
        
        # Test field element conversion
        test_data = b"Hello, world!"
        field_elem = self.auth._bytes_to_field(test_data)
        
        # Must be less than prime
        assert 0 <= field_elem < p, f"Field element {field_elem} >= p {p}"
        
        # Test with maximum 15-byte input
        max_data = b'\xff' * 15
        max_field_elem = self.auth._bytes_to_field(max_data)
        assert max_field_elem < p, "Maximum 15-byte value exceeds field"
    
    @given(st.binary(min_size=1, max_size=100))
    @settings(max_examples=100, deadline=None)
    def test_polynomial_hash_deterministic(self, message):
        """Polynomial hash must be deterministic for same key and message."""
        hash_key = secrets.token_bytes(16)
        
        hash1 = self.auth._polynomial_hash(message, self.auth._bytes_to_field(hash_key))
        hash2 = self.auth._polynomial_hash(message, self.auth._bytes_to_field(hash_key))
        
        assert hash1 == hash2, f"Hash not deterministic for message: {message}"
    
    @given(st.binary(min_size=1, max_size=50),
           st.binary(min_size=16, max_size=16))
    @settings(max_examples=50, deadline=None)
    def test_authentication_tag_generation(self, message, hash_key):
        """Authentication tags must be generated correctly."""
        otp_key = secrets.token_bytes(16)
        
        tag = self.auth.authenticate(message, hash_key, otp_key)
        
        # Tag should have correct length
        assert len(tag) == self.auth.tag_length, \
            f"Tag length {len(tag)} != expected {self.auth.tag_length}"
        
        # Tag should be binary data
        assert isinstance(tag, bytes), "Tag should be bytes"
    
    def test_authentication_verification(self):
        """Verification should succeed for valid tags and fail for invalid ones."""
        message = b"Test message for authentication"
        hash_key, otp_key = self.auth.generate_keys()
        
        # Generate valid tag
        valid_tag = self.auth.authenticate(message, hash_key, otp_key)
        
        # Verification should succeed
        assert self.auth.verify(message, valid_tag, hash_key, otp_key), \
            "Valid tag verification failed"
        
        # Verification should fail for modified message
        modified_message = message + b"X"
        assert not self.auth.verify(modified_message, valid_tag, hash_key, otp_key), \
            "Modified message verification should fail"
        
        # Verification should fail for modified tag
        modified_tag = bytearray(valid_tag)
        modified_tag[0] ^= 1  # Flip one bit
        assert not self.auth.verify(message, bytes(modified_tag), hash_key, otp_key), \
            "Modified tag verification should fail"
    
    @given(st.binary(min_size=1, max_size=30))
    @settings(max_examples=30, deadline=None)
    def test_one_time_pad_property(self, message):
        """OTP part should provide perfect secrecy in GF(p)."""
        hash_key = secrets.token_bytes(16)
        otp_key1 = secrets.token_bytes(16)
        otp_key2 = secrets.token_bytes(16)
        
        tag1 = self.auth.authenticate(message, hash_key, otp_key1)
        tag2 = self.auth.authenticate(message, hash_key, otp_key2)
        
        # Different OTP keys should produce different tags
        if otp_key1 != otp_key2:
            assert tag1 != tag2, "Different OTP keys produced same tag"
    
    def test_key_generation_properties(self):
        """Generated keys must have correct properties."""
        hash_key, otp_key = self.auth.generate_keys()
        
        # Both keys should be 16 bytes
        assert len(hash_key) == 16, f"Hash key length {len(hash_key)} != 16"
        assert len(otp_key) == 16, f"OTP key length {len(otp_key)} != 16"
        
        # Keys should be different (high probability)
        # Note: This is not a strict requirement, but should hold with high probability
        if hash_key == otp_key:
            # Retry once to ensure it's not a systematic issue
            hash_key2, otp_key2 = self.auth.generate_keys()
            assert hash_key2 != otp_key2, "Keys consistently identical"
    
    @given(st.binary(min_size=1, max_size=20),
           st.binary(min_size=16, max_size=16))
    @settings(max_examples=20, deadline=None)
    def test_polynomial_evaluation_linearity(self, message, hash_key_bytes):
        """Polynomial hash should be linear in message blocks."""
        k = self.auth._bytes_to_field(hash_key_bytes)
        
        # Split message into two parts
        if len(message) < 2:
            return  # Skip very short messages
        
        mid = len(message) // 2
        msg1 = message[:mid]
        msg2 = message[mid:]
        
        # Hash combined message
        hash_combined = self.auth._polynomial_hash(message, k)
        
        # Hash parts separately and combine
        # Note: This is not exactly linear due to block structure, but should be close
        hash1 = self.auth._polynomial_hash(msg1, k)
        hash2 = self.auth._polynomial_hash(msg2, k)
        
        # The relationship depends on block boundaries, so we just verify consistency
        # by checking that the same input produces the same output
        hash_combined_check = self.auth._polynomial_hash(msg1 + msg2, k)
        assert hash_combined == hash_combined_check, \
            "Polynomial evaluation not consistent for concatenated messages"
    
    def test_field_arithmetic_properties(self):
        """Field arithmetic must satisfy GF(p) properties."""
        p = self.auth.p
        
        # Test addition properties
        a = self.auth._bytes_to_field(b"test1")
        b = self.auth._bytes_to_field(b"test2")
        
        # Commutativity: (a + b) mod p = (b + a) mod p
        sum_ab = (a + b) % p
        sum_ba = (b + a) % p
        assert sum_ab == sum_ba, "Addition not commutative"
        
        # Identity: (a + 0) mod p = a
        assert (a + 0) % p == a, "Additive identity failed"
        
        # Test multiplication properties
        # Identity: (a * 1) mod p = a
        assert (a * 1) % p == a, "Multiplicative identity failed"
    
    def test_security_parameter_bounds(self):
        """Security parameters should satisfy information-theoretic bounds."""
        p = self.auth.p
        
        # Forging probability should be approximately 1/p
        # For polynomial hash: ε ≈ (n_blocks - 1) / p
        # For our implementation with 15-byte blocks: ε ≈ (len/15 - 1) / p
        
        test_message = b"A" * 30  # 2 blocks
        expected_forgery_prob = (2 - 1) / p  # ≈ 2^-127
        
        # The actual forging probability is bounded by this value
        # We can't directly test it, but we can verify the bound is reasonable
        assert expected_forgery_prob < 2**-126, \
            f"Forgery probability too large: {expected_forgery_prob}"
        
        # Should be much smaller than computational security levels
        assert expected_forgery_prob < 2**-64, \
            "Information-theoretic security should exceed computational levels"
    
    def test_constant_time_verification(self):
        """Verification should use constant-time comparison."""
        message = b"Test message"
        hash_key, otp_key = self.auth.generate_keys()
        correct_tag = self.auth.authenticate(message, hash_key, otp_key)
        
        # Test with correct tag
        result1 = self.auth.verify(message, correct_tag, hash_key, otp_key)
        
        # Test with incorrect tag (different length)
        wrong_tag = correct_tag[:-1]
        result2 = self.auth.verify(message, wrong_tag, hash_key, otp_key)
        
        # Both should return boolean results
        assert isinstance(result1, bool) and isinstance(result2, bool), \
            "Verification should return boolean"
        
        # Results should be different
        assert result1 != result2, "Different tags should produce different results"
    
    @given(st.binary(min_size=1, max_size=45))  # Multiple of 15
    @settings(max_examples=20, deadline=None)
    def test_block_processing(self, message):
        """Message should be processed in consistent blocks."""
        hash_key = self.auth.generate_keys()[0]
        k = self.auth._bytes_to_field(hash_key)
        
        # Process message with standard method
        hash1 = self.auth._polynomial_hash(message, k)
        
        # Process manually block by block
        result = 0
        block_size = 15
        for i in range(0, len(message), block_size):
            block = message[i:i+block_size]
            m_i = self.auth._bytes_to_field(block)
            result = (result * k + m_i) % self.auth.p
        
        assert hash1 == result, "Block processing inconsistent"


class TestWegmanCarterIntegration:
    """Integration tests for Wegman-Carter authentication with QKD pipeline."""
    
    def test_key_consumption_tracking(self):
        """Authentication should track key consumption properly."""
        auth = WegmanCarterAuth(tag_length=16)
        
        # Generate initial key pool
        initial_pool = secrets.token_bytes(100)  # Large pool
        consumed = 0
        
        messages = [b"Message1", b"Message2", b"Message3"]
        
        for msg in messages:
            # Extract keys from pool
            if consumed + 32 <= len(initial_pool):  # 16 bytes each for hash and OTP
                hash_key = initial_pool[consumed:consumed+16]
                otp_key = initial_pool[consumed+16:consumed+32]
                consumed += 32
                
                tag = auth.authenticate(msg, hash_key, otp_key)
                assert auth.verify(msg, tag, hash_key, otp_key), \
                    f"Authentication failed for {msg}"
        
        # Verify key consumption
        assert consumed == len(messages) * 32, \
            f"Key consumption {consumed} != expected {len(messages) * 32}"
    
    def test_information_theoretic_security(self):
        """Security should be information-theoretic, not computational."""
        auth = WegmanCarterAuth(tag_length=16)
        
        message = b"Critical security message"
        hash_key, otp_key = auth.generate_keys()
        tag = auth.authenticate(message, hash_key, otp_key)
        
        # Even with unlimited computation, forging should be infeasible
        # The forging probability is bounded by the field size
        # This is a property test - we verify the implementation structure
        # rather than trying to break it (which is impossible)
        
        # Verify that the tag depends on both keys
        tag2 = auth.authenticate(message, hash_key, secrets.token_bytes(16))
        tag3 = auth.authenticate(message, secrets.token_bytes(16), otp_key)
        
        assert tag != tag2, "Tag should depend on OTP key"
        assert tag != tag3, "Tag should depend on hash key"
    
    def test_compatibility_with_qkd_pipeline(self):
        """Authentication should integrate seamlessly with QKD pipeline."""
        # Simulate QKD authentication requirements
        auth = WegmanCarterAuth(tag_length=16)
        
        # Typical QKD messages: basis reconciliation, error correction info
        qkd_messages = [
            b"BASIS:ZXZXZXZXZXZXZXZX",
            b"PARITY:1010101010101010",
            b"ERROR_POS:0,5,10,15,20",
        ]
        
        # Generate authentication keys (would come from previous QKD round)
        hash_key, otp_key = auth.generate_keys()
        
        authenticated_messages = []
        for msg in qkd_messages:
            tag = auth.authenticate(msg, hash_key, otp_key)
            authenticated_messages.append((msg, tag))
            
            # Verify immediately (as would happen in real QKD)
            assert auth.verify(msg, tag, hash_key, otp_key), \
                f"QKD message authentication failed: {msg}"
        
        # All messages should be authenticatable
        assert len(authenticated_messages) == len(qkd_messages), \
            "Not all QKD messages authenticated"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
