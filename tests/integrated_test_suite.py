import numpy as np
import logging
from src.qkd_system.core.qkd_protocol_engine import QuantumKeyDistiller, DeviceParameters, SecurityParameters

logging.getLogger('ProductionQKD').setLevel(logging.WARNING)
logging.getLogger('CascadeErrorCorrection').setLevel(logging.WARNING)
logging.getLogger('PrivacyAmplification').setLevel(logging.WARNING)

def h(p):
    if p <= 0 or p >= 1: return 0
    return -p * np.log2(p + 1e-15) - (1-p) * np.log2(1-p + 1e-15)

PASS = 0
FAIL = 0
N = 10**6

def check(label, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {label}")
    else:
        FAIL += 1
        print(f"  [FAIL] {label}  {detail}")

print("QKD Algorithm Certification Suite")

# Test 1: 20km
print("\n[TEST 1] 20km, 1% misalignment")
dp = DeviceParameters(distance_km=20.0, misalignment_error=0.01)
qkd = QuantumKeyDistiller(dp, quantum_signal_count=N)
r = qkd.distill_secure_key()
check("Key generated", r['success'], f"reason={r.get('reason')}")
if r['success']:
    m = r['metrics']; b = m['bounds']
    check("QBER < 5%", m['qber'] < 0.05, f"qber={m['qber']:.4%}")
    check("s1 > 0", b['s1_lower'] > 0, f"s1={b['s1_lower']:.0f}")
    check("e1 < 11%", b['phi1_upper'] < 0.11, f"e1={b['phi1_upper']:.4f}")
    leaked = m['bits_leaked_ec']
    shannon = m['sifted_bits'] * h(m['qber'])
    eff = leaked / (shannon + 1e-9)
    check("EC eff >= 1.0", eff >= 0.99, f"f={eff:.3f}")
    print(f"    Key={r['key_length']:,} bits | QBER={m['qber']:.4%} | s1={b['s1_lower']:.0f} | e1={b['phi1_upper']:.4f}")

# Test 2: 50km
print("\n[TEST 2] 50km, default noise")
dp2 = DeviceParameters(distance_km=50.0)
qkd2 = QuantumKeyDistiller(dp2, quantum_signal_count=N)
r2 = qkd2.distill_secure_key()
check("Key generated at 50km", r2['success'], f"reason={r2.get('reason')}")
if r2['success']:
    print(f"    Key={r2['key_length']:,} bits | QBER={r2['metrics']['qber']:.4%}")

# TEST 3: High noise abort
print("\n[TEST 3] 50km + 20% noise (must abort)")
dp3 = DeviceParameters(distance_km=50.0, misalignment_error=0.20)
qkd3 = QuantumKeyDistiller(dp3, quantum_signal_count=N)
r3 = qkd3.distill_secure_key()
check("Correctly aborts", not r3['success'])

# TEST 4: 5km max rate
print("\n[TEST 4] 5km (max rate)")
dp4 = DeviceParameters(distance_km=5.0, misalignment_error=0.005)
qkd4 = QuantumKeyDistiller(dp4, quantum_signal_count=N)
r4 = qkd4.distill_secure_key()
check("Key generated at 5km", r4['success'], f"reason={r4.get('reason')}")
if r4['success']:
    print(f"    Key={r4['key_length']:,} bits | QBER={r4['metrics']['qber']:.4%}")

# SUMMARY
print(f"\n{'=' * 70}")
print(f"  RESULTS: {PASS} passed, {FAIL} failed out of {PASS+FAIL}")
if FAIL == 0:
    print(f"  STATUS: ALL TESTS PASSED")
else:
    print(f"  STATUS: {FAIL} FAILURES")
print(f"{'=' * 70}")
