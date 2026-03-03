"""Detailed 50km diagnostic - capture LP/fallback behavior."""
import logging
import traceback
import numpy as np

# Enable INFO to see LP warnings
logging.basicConfig(level=logging.INFO, format='%(name)s: %(message)s')
from src.qkd_system.core.qkd_protocol_engine import *

dp = DeviceParameters(distance_km=50.0)
for i in range(3):
    print(f"\n{'='*60}")
    print(f"TRIAL {i+1}")
    print(f"{'='*60}")
    qkd = QuantumKeyDistiller(device_params=dp, security_params=SecurityParameters(), quantum_signal_count=10**6, node_id="LONG_DISTANCE_TEST")
    r = qkd.distill_secure_key()
    m = r.get('metrics', {})
    b = m.get('bounds', {})
    print(f"  Result:  {'SUCCESS' if r['success'] else 'FAIL'}")
    print(f"  Reason:  {r.get('reason', 'key_generated')}")
    print(f"  s1:      {b.get('s1_lower', 'N/A')}")
    print(f"  e1:      {b.get('phi1_upper', 'N/A')}")
    print(f"  Y1:      {b.get('Y1_lower', 'N/A')}")
    print(f"  Y0:      {b.get('y0_upper', 'N/A')}")
    print(f"  method:  {b.get('method', 'N/A')}")
    print(f"  key:     {r.get('key_length', 0)}")
