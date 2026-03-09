#!/usr/bin/env python3
"""
Statistically rigorous benchmarking for QKD systems with confidence intervals.
Evaluates key generation rate, classical processing throughput, and scaling limits.
"""

import time
import math
import statistics
import logging
from dataclasses import dataclass
from typing import List, Tuple, Dict
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

try:
    from qkd_system.core.qkd_protocol_engine import QuantumKeyDistiller, DeviceParameters
except ImportError:
    pass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('Benchmarking')

@dataclass(frozen=True)
class BenchmarkResult:
    mean: float
    std: float
    ci_95: Tuple[float, float]
    n_samples: int
    unit: str

class QKDBenchmark:
    """Production-grade rigorous statistical benchmarking."""
    
    def __init__(self):
        from scipy import stats
        self.stats = stats

    def benchmark_key_generation(self, distance_km: float, n_trials: int = 10, pulses_per_trial: int = 10**5) -> BenchmarkResult:
        """
        Benchmark key generation rate over a specified distance.
        Uses Scipy for t-distribution 95% confidence intervals.
        """
        logger.info(f"Benchmarking Key Rate at {distance_km}km ({n_trials} trials)")
        rates = []
        
        for i in range(n_trials):
            dp = DeviceParameters(distance_km=distance_km)
            distiller = QuantumKeyDistiller(device_params=dp, quantum_signal_count=pulses_per_trial)
            
            start = time.perf_counter_ns()
            result = distiller.distill_secure_key()
            elapsed_ns = time.perf_counter_ns() - start
            
            if result['success']:
                key_rate = result['key_length'] / (elapsed_ns / 1e9)  # bits per second
                rates.append(key_rate)
            else:
                 logger.warning(f"Trial {i} failed: {result.get('reason')}")
        
        if not rates:
            return BenchmarkResult(0.0, 0.0, (0.0, 0.0), n_trials, "bits/sec")

        mean = statistics.mean(rates)
        std = statistics.stdev(rates) if len(rates) > 1 else 0.0
        
        # 95% CI using t-distribution
        if len(rates) > 1:
            sem = std / math.sqrt(len(rates))
            ci = self.stats.t.interval(0.95, len(rates)-1, loc=mean, scale=sem)
        else:
            ci = (mean, mean)
            
        return BenchmarkResult(mean, std, ci, len(rates), "bits/sec")
    
    def theoretical_max_key_rate(self, distance_km: float) -> float:
        """
        Calculate theoretical maximum asymptotic key rate (PLOB bound equivalent).
        R_max = -log2(1 - 10^(-alpha * L / 10)) * f_rep
        """
        alpha = 0.2  # dB/km loss
        f_rep = 1e9  # 1 GHz generic rep rate in DeviceParameters
        transmittance = 10 ** (-alpha * distance_km / 10)
        
        if transmittance >= 1.0:
            return float('inf')
            
        return -math.log2(1 - transmittance) * f_rep
        
    def identify_bottleneck(self, efficiency: float) -> str:
        """Identify primary limiting factor based on efficiency ratios."""
        if efficiency < 1e-4:
            return "Detector dark counts / Fiber Attenuation limit hit"
        elif efficiency < 1e-2:
            return "Information Reconciliation (CASCADE) throughput limits"
        else:
            return "Optimal performance bound region"

    def scalability_report(self) -> Dict:
        """Generate comprehensive scalability analysis report."""
        distances = [10, 25, 50]  # Avoid 100km purely to save benchmark execution time
        results = {}
        
        for d in distances:
            bench = self.benchmark_key_generation(d, n_trials=5, pulses_per_trial=5*10**4)
            theoretical = self.theoretical_max_key_rate(d)
            
            eff = bench.mean / theoretical if theoretical > 0 else 0
            
            results[d] = {
                'achieved_mean': bench.mean,
                'ci_95': bench.ci_95,
                'theoretical_max': theoretical,
                'efficiency': eff,
                'bottleneck': self.identify_bottleneck(eff)
            }
            logger.info(f"Distance {d}km: {bench.mean:.1f} bps (Limit: {theoretical:.1e})")
            
        return results

if __name__ == "__main__":
    benchmark = QKDBenchmark()
    print("="*60)
    print("QKD PERFORMANCE SCALABILITY REPORT")
    print("="*60)
    report = benchmark.scalability_report()
    
    for dist, data in report.items():
        print(f"\\nDistance {dist} km:")
        print(f"  Achieved Rate : {data['achieved_mean']:,.0f} bits/sec (95% CI: [{data['ci_95'][0]:,.0f}, {data['ci_95'][1]:,.0f}])")
        print(f"  Theory Maximum: {data['theoretical_max']:.2e} bits/sec")
        print(f"  Efficiency    : {data['efficiency']:.4%}")
        print(f"  Bottleneck    : {data['bottleneck']}")
