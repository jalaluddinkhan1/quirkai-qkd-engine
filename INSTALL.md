# QuirkAI QKD Distillation Engine

## Installation

### From PyPI (Recommended)
```bash
pip install quirkai-qkd
```

### From Source
```bash
git clone https://github.com/QuirkAI/QTquirk-main
cd QTquirk-main
pip install -e .
```

### Development Installation
```bash
git clone https://github.com/QuirkAI/QTquirk-main
cd QTquirk-main
pip install -e ".[dev,quantum,docs]"
```

## Quick Start

```python
from quirkai_qkd import ProductionQKDSystem, DeviceParameters, SecurityParameters

# Initialize QKD system
device_params = DeviceParameters(distance_km=50.0)
security_params = SecurityParameters()
qkd_system = ProductionQKDSystem(device_params, security_params, n_pulses=10**6)

# Generate secure key
result = qkd_system.run_round()
print(f"Generated {result['final_key_length']} bits of secure key")
```

## Command Line Tools

```bash
# Run QKD engine
qkd-engine

# Run demonstration
qkd-demo

# Run test suite
qkd-test
```

## Development

```bash
# Run tests
pytest

# Code formatting
black .

# Type checking
mypy .

# Security scan
bandit -r .
```
