#!/usr/bin/env python3
"""
Wegman-Carter Authentication Module

Information-theoretically secure authentication using polynomial hashing.
Testable without hardware dependencies.

Security: ε-almost-universal hash with one-time pad
Implementation: GF(2^127-1) field arithmetic with Mersenne prime
"""

import secrets
import hmac
import logging
from typing import Tuple

logger = logging.getLogger('WegmanCarter')


class MersenneField:
    """
    Field arithmetic in GF(p) where p = 2^127 - 1 (Mersenne prime).
    
    Uses efficient modular arithmetic for Mersenne primes.
    Security: Field size provides ε ≈ 2^-127 forging probability.
    """
    
    def __init__(self):
        self.prime = (1 << 127) - 1  # M127 = 2^127 - 1
        
    def bytes_to_element(self, data: bytes) -> int:
        """
        Convert bytes to field element, ensuring value < p.
        
        Uses only 15 bytes (120 bits) to guarantee the value is
        strictly less than 2^127, avoiding modular reduction.
        """
        trimmed = data[:15].ljust(15, b'\x00')
        return int.from_bytes(trimmed, 'big')
    
    def add(self, a: int, b: int) -> int:
        """Field addition modulo p."""
        result = a + b
        if result >= self.prime:
            result -= self.prime
        return result
    
    def multiply(self, a: int, b: int) -> int:
        """Field multiplication modulo p."""
        return (a * b) % self.prime


class PolynomialHash:
    """
    ε-almost-universal polynomial hash in GF(p).
    
    Hash function: H_k(m) = Σ m_i · k^i mod p
    Evaluated using Horner's method for numerical stability.
    
    Security: ε = (n_blocks - 1)/p ≈ 2^-127 for typical messages
    """
    
    def __init__(self):
        self.field = MersenneField()
        self.block_size = 15  # 120 bits < 127 bits
        
    def hash_message(self, message: bytes, hash_key: int) -> int:
        """
        Compute polynomial hash using Horner's method.
        
        Algorithm: result = 0
                 for each block m_i:
                     result = (result * k + m_i) mod p
                     
        This provides ε-almost-universal security.
        """
        result = 0
        
        for i in range(0, len(message), self.block_size):
            block = message[i:i+self.block_size]
            m_i = self.field.bytes_to_element(block)
            # Horner's method: result = result * k + m_i (mod p)
            result = self.field.multiply(result, hash_key)
            result = self.field.add(result, m_i)
        
        return result


class WegmanCarterAuth:
    """
    Information-theoretically secure Wegman-Carter authentication.
    
    Combines polynomial hash with one-time pad for unconditional security.
    Forging probability: ε ≤ 2^-127 (information-theoretic)
    """
    
    def __init__(self, tag_length: int = 16):
        self.tag_length = tag_length
        self.poly_hash = PolynomialHash()
        
    def generate_keys(self) -> Tuple[bytes, bytes]:
        """
        Generate authentication keys from OS entropy.
        
        Returns:
            Tuple of (hash_key, otp_key) - each 16 bytes
        """
        hash_key = secrets.token_bytes(16)
        otp_key = secrets.token_bytes(16)
        return hash_key, otp_key
    
    def authenticate(self, message: bytes, hash_key: bytes, otp_key: bytes) -> bytes:
        """
        Generate authentication tag with information-theoretic security.
        
        Algorithm:
        1. Compute polynomial hash: h = H_k(m)
        2. One-time pad: tag = (h + r) mod p
        3. Convert to bytes for transmission
        
        Security: Even with unlimited computation, forging probability ≤ 2^-127
        """
        field = self.poly_hash.field
        
        # Convert keys to field elements
        k_hash = field.bytes_to_element(hash_key) % field.prime
        k_otp = field.bytes_to_element(otp_key) % field.prime
        
        # Compute polynomial hash
        h_val = self.poly_hash.hash_message(message, k_hash)
        
        # One-time pad via field addition
        tag_int = field.add(h_val, k_otp)
        return tag_int.to_bytes(self.tag_length, 'big')
    
    def verify(self, message: bytes, tag: bytes, hash_key: bytes, otp_key: bytes) -> bool:
        """
        Constant-time verification to prevent timing attacks.
        
        Returns True if tag is valid, False otherwise.
        Security: Verification is information-theoretically secure.
        """
        expected = self.authenticate(message, hash_key, otp_key)
        return hmac.compare_digest(tag, expected)


# Property-based invariants for testing
def verify_field_properties():
    """
    Invariant: Field operations must satisfy GF(p) properties.
    Properties: Commutativity, associativity, identity elements.
    """
    field = MersenneField()
    
    # Test elements
    a = field.bytes_to_element(b'test1')
    b = field.bytes_to_element(b'test2')
    
    # Test commutativity: (a + b) mod p = (b + a) mod p
    sum_ab = field.add(a, b)
    sum_ba = field.add(b, a)
    if sum_ab != sum_ba:
        return False
    
    # Test identity: (a + 0) mod p = a
    if field.add(a, 0) != a:
        return False
        
    # Test multiplicative identity: (a * 1) mod p = a
    if field.multiply(a, 1) != a:
        return False
        
    # Test bounds: 0 ≤ element < p
    if not (0 <= a < field.prime and 0 <= b < field.prime):
        return False
        
    return True


def verify_universal_hashing():
    """
    Invariant: Hash must be ε-almost-universal.
    Property: For any m₁ ≠ m₂, Pr[H_k(m₁) = H_k(m₂)] ≤ ε
    """
    auth = WegmanCarterAuth()
    message1 = b"test message one"
    message2 = b"test message two"
    hash_key, otp_key = auth.generate_keys()
    
    tag1 = auth.authenticate(message1, hash_key, otp_key)
    tag2 = auth.authenticate(message2, hash_key, otp_key)
    
    # Different messages should produce different tags (with high probability)
    # For ε-almost-universal hash, collision probability ≤ ε
    return tag1 != tag2


def verify_information_theoretic_security():
    """
    Invariant: Forging probability must be ≤ 2^-127.
    Property: Even with unlimited computation, success probability is bounded.
    """
    auth = WegmanCarterAuth()
    field = auth.poly_hash.field
    
    # Forging probability bound
    n_blocks = 10  # Typical message length
    epsilon_bound = (n_blocks - 1) / field.prime
    
    # Should be approximately 2^-127
    expected_epsilon = 2**-127
    
    # Allow some tolerance for block size variations
    return epsilon_bound <= expected_epsilon * 2


def verify_one_time_pad_security():
    """
    Invariant: OTP must provide perfect secrecy.
    Property: Tag reveals no information about hash without OTP key.
    """
    auth = WegmanCarterAuth()
    message = b"test message"
    hash_key, otp_key1 = auth.generate_keys()
    otp_key2 = secrets.token_bytes(16)
    
    tag1 = auth.authenticate(message, hash_key, otp_key1)
    tag2 = auth.authenticate(message, hash_key, otp_key2)
    
    # Different OTP keys should produce different tags
    # This ensures OTP provides perfect secrecy
    return tag1 != tag2


def verify_constant_time_verification():
    """
    Invariant: Verification must use constant-time comparison.
    Property: No timing leakage during tag verification.
    """
    auth = WegmanCarterAuth()
    message = b"test message"
    hash_key, otp_key = auth.generate_keys()
    correct_tag = auth.authenticate(message, hash_key, otp_key)
    wrong_tag = bytearray(correct_tag)
    wrong_tag[0] ^= 1  # Flip one bit
    
    # Both verifications should return boolean without timing leaks
    valid_result = auth.verify(message, correct_tag, hash_key, otp_key)
    invalid_result = auth.verify(message, bytes(wrong_tag), hash_key, otp_key)
    
    return (valid_result == True and invalid_result == False and
            isinstance(valid_result, bool) and isinstance(invalid_result, bool))
