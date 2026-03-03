#!/usr/bin/env python3
"""
Production QKD System Demonstration
"""

import logging
from src.qkd_system.core.qkd_protocol_engine import *

logging.basicConfig(level=logging.WARNING)

def demo_production_qkd():
    device_params = DeviceParameters(
        distance_km=25.0,
        detector_efficiency=0.75,
        dark_count_probability=5e-8
    )
    
    security_params = SecurityParameters(
        epsilon_security=1e-10,
        epsilon_correctness=1e-11
    )
    
    qkd_system = QuantumKeyDistiller(
        device_params=device_params,
        security_params=security_params,
        quantum_signal_count=5*10**5,
        node_id="PRODUCTION_ALICE",
        peer_address="192.168.100.50"
    )
    
    print(f"QKD System: {qkd_system.node_id} @ {device_params.distance_km}km")
    
    for i in range(3):
        result = qkd_system.distill_secure_key()
        
        if result['success']:
            m = result['metrics']
            print(f"Cycle {i+1}: {result['key_length']:,} bits, QBER: {m['qber']:.3%}, Rate: {m['key_rate_bps']:.0f} bps")
        else:
            print(f"Cycle {i+1}: Failed - {result['reason']}")
    
    final_status = qkd_system.get_system_status()
    print(f"Total: {final_status['keys_in_storage']} keys, {final_status['round_number']} rounds")

if __name__ == "__main__":
    demo_production_qkd()
