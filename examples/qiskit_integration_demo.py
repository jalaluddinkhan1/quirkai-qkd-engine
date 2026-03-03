#!/usr/bin/env python3
"""
Qiskit Quantum Device Control Demo
"""

import logging
import numpy as np
from src.qkd_system.core.qkd_protocol_engine import *

logging.basicConfig(level=logging.WARNING)

def demo_qiskit_quantum_control():
    if not QISKIT_AVAILABLE:
        print("Qiskit not available. Install with: pip install qiskit")
        return
    
    simulator_controller = QiskitQuantumDeviceController(
        backend_name='qasm_simulator',
        use_hardware=False
    )
    
    device_info = simulator_controller.get_device_info()
    print(f"Simulator: {device_info['backend_name']} ({device_info['qubits_available']} qubits)")
    
    calibration = simulator_controller.calibrate_device()
    if calibration['calibrated']:
        print(f"Calibration: Gate {calibration['gate_fidelity']:.3f}, Readout {calibration['readout_fidelity']:.3f}")
    else:
        print(f"Calibration failed: {calibration.get('error', 'Unknown')}")
    
    test_bits = np.array([0, 1, 0, 1])
    test_bases = ['Z', 'X', 'Z', 'X']
    
    for i, (bit, basis) in enumerate(zip(test_bits, test_bases)):
        circuit = simulator_controller.create_bb84_state(bit, basis)
        result = simulator_controller.execute_quantum_state(circuit, shots=1024)
        
        if result['success']:
            print(f"Test {i+1} (Bit={bit}, Basis={basis}): {result['counts']}")
        else:
            print(f"Test {i+1}: Failed - {result.get('error', 'Unknown')}")
    
    try:
        hardware_controller = QiskitQuantumDeviceController(
            backend_name='ibmq_quito',
            use_hardware=True
        )
        
        hw_device_info = hardware_controller.get_device_info()
        if hw_device_info['ibmq_connected']:
            print(f"Hardware: {hw_device_info['backend_name']} connected")
            
            hw_circuit = hardware_controller.create_bb84_state(0, 'Z')
            hw_result = hardware_controller.execute_quantum_state(hw_circuit, shots=100)
            
            if hw_result['success']:
                print(f"Hardware test: {hw_result['counts']}")
            else:
                print(f"Hardware test failed: {hw_result.get('error', 'Unknown')}")
        else:
            print("IBM Quantum connection failed")
            
    except Exception as e:
        print(f"Hardware test failed: {e}")

def demo_enhanced_qkd_with_qiskit():
    try:
        dp = DeviceParameters(distance_km=10.0)
        qkd_system = QuantumKeyDistiller(
            dp,
            quantum_signal_count=10000,
            node_id="QISKIT_NODE",
            peer_address="192.168.1.100",
            use_qiskit=True
        )
        
        status = qkd_system.get_system_status()
        hw_status = qkd_system.hardware_interface.get_system_status()
        
        print(f"QKD System: {status['node_id']}, Qiskit: {status.get('qiskit_enabled', False)}")
        
        if hw_status.get('quantum_backend'):
            print(f"Quantum backend: {hw_status['quantum_backend']} ({hw_status['quantum_type']})")
        
    except Exception as e:
        print(f"Enhanced QKD failed: {e}")

if __name__ == "__main__":
    demo_qiskit_quantum_control()
    demo_enhanced_qkd_with_qiskit()
