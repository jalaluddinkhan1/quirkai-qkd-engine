import numpy as np
import logging
from ..core.qkd_protocol_engine import QuantumKeyDistiller, DeviceParameters, SecurityParameters

def run_technical_check():
    scenarios = [
        {"name": "Short Distance (10km)", "dist": 10.0, "pulses": 50000},
        {"name": "Medium Distance (50km)", "dist": 50.0, "pulses": 100000},
        {"name": "High Noise (5% misalignment)", "dist": 20.0, "err": 0.05, "pulses": 100000},
        {"name": "Edge of Range (80km)", "dist": 80.0, "pulses": 200000},
    ]

    for sc in scenarios:
        print(f"Testing: {sc['name']}")
        
        dp = DeviceParameters(
            distance_km=sc["dist"],
            misalignment_error=sc.get("err", 0.01)
        )
        
        qkd = QuantumKeyDistiller(device_params=dp, security_params=SecurityParameters(), quantum_signal_count=sc["pulses"], node_id="HEALTH_CHECK")
        
        try:
            result = qkd.distill_secure_key()
            if result['success']:
                qber = result['metrics']['qber']
                ec_eff = result['metrics'].get('bits_leaked_ec', 0) / (result['metrics']['sifted_bits'] * qkd._h(qber) + 1e-9)
                print(f"  PASS: Key {result['key_length']} bits, QBER {qber:.2%}, EC Eff {ec_eff:.3f}")
            else:
                print(f"  FAIL: {result['reason']}")
                if 'metrics' in result:
                    print(f"    QBER: {result['metrics'].get('qber', 'N/A')}")
        except Exception as e:
            print(f"  ERROR: {e}")

if __name__ == "__main__":
    logging.getLogger('ProductionQKD').setLevel(logging.WARNING)
    logging.getLogger('CascadeProtocol').setLevel(logging.WARNING)
    run_technical_check()
