import numpy as np
import logging
from ..core.qkd_protocol_engine import QuantumKeyDistiller, DeviceParameters, SecurityParameters

def run_diagnostics():
    dp = DeviceParameters(distance_km=20.0, misalignment_error=0.01)
    sp = SecurityParameters()
    n_pulses = 10**6
    qkd = QuantumKeyDistiller(device_params=dp, security_params=sp, quantum_signal_count=n_pulses, node_id="DIAGNOSTIC_NODE")
    
    result = qkd.distill_secure_key()
    
    if not result['success']:
        print(f"FAILED: {result.get('reason')}")
        return
    
    metrics = result['metrics']
    qber = metrics['qber']
    sifted = metrics['sifted_bits']
    leaked = metrics.get('bits_leaked_ec', 0)
    
    def h(p):
        if p <= 0 or p >= 1: return 0
        return -p * np.log2(p + 1e-15) - (1-p) * np.log2(1-p + 1e-15)
        
    shannon_limit = sifted * h(qber)
    efficiency = leaked / (shannon_limit + 1e-9)
    
    print(f"Sifted: {sifted:,}, QBER: {qber:.4%}, Key: {result.get('key_length', 0):,} bits")
    print(f"Shannon Limit: {shannon_limit:.2f}, EC Efficiency: {efficiency:.4f}")
    
    if 'bounds' in metrics:
        b = metrics['bounds']
        print(f"Bounds: s1_L={b['s1_lower']:.1f}, phi1_U={b['phi1_upper']:.4%}")
    
    if efficiency < 1.0:
        print("WARNING: Efficiency < 1.0 (Information leakage under-counted)")
    if result.get('key_length', 0) <= 0:
        print("WARNING: Key length <= 0 (Security bounds too tight or noise too high)")

if __name__ == "__main__":
    logging.getLogger('ProductionQKD').setLevel(logging.WARNING)
    logging.getLogger('CascadeProtocol').setLevel(logging.WARNING)
    run_diagnostics()
