"""
QKD Hardware Module

Device interface abstractions for quantum hardware.
Mockable for CI/CD testing.

Modules:
- quantum_channel: Fiber channel and detector interfaces
"""

from .quantum_channel import (
    ChannelParameters,
    DetectorParameters,
    QuantumChannel,
    SimulatedFiberChannel,
    RealHardwareChannel,
    create_quantum_channel,
    verify_channel_abstraction,
    verify_physics_simulation
)

__all__ = [
    'ChannelParameters', 'DetectorParameters', 'QuantumChannel',
    'SimulatedFiberChannel', 'RealHardwareChannel', 'create_quantum_channel',
    'verify_channel_abstraction', 'verify_physics_simulation'
]
