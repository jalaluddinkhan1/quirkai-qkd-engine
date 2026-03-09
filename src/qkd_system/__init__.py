"""
QTquirk — Decoy-State BB84 QKD Engine

High-assurance implementation of Quantum Key Distribution with
information-theoretic security (ε ≤ 10⁻¹⁰, composable framework).
"""

__version__ = "2.2.0"
__license__ = "MIT"

from .core import *
from .utils import *

__all__ = [
    "QuantumKeyDistiller",
    "DeviceParameters", 
    "SecurityParameters",
    "SecurityLevel",
    "SessionState",
    "QuantumChannel",
    "RealisticFiberChannel",
    "BasisReconciliationEngine",
    "CascadeErrorCorrection",
    "PrivacyAmplificationProcessor",
    "WegmanCarterAuth",
    "FiniteKeySecurityEvaluator",
    "ETSIQKD014Interface",
    "QiskitQuantumDeviceController",
    "QuantumHardwareInterface",
    "QKDNetworkProtocol",
    "TimingSynchronization",
    "KeyManagementSystem",
    "QKDMonitor",
    "TwinFieldQKDProtocol",
    "QuantumRepeaterNetwork",
    "MeasurementDeviceIndependentQKD",
    "AdvancedQKDSimulator",
    "UltimateDeviceParameters",
    "QiskitEnhancedQuantumControl",
    "DeterministicQuantumRepeaters",
    "UltimateQKDSimulator",
    "analyze_channel_physics",
    "run_diagnostics",
    "run_technical_check"
]
