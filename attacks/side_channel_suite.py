#!/usr/bin/env python3
"""
Side-channel attack simulations and countermeasures.
Verifies hardware deployment security and architectural resilience.
"""

import numpy as np
from scipy import stats

class SideChannelAnalyzer:
    """Analyze and mitigate side-channel vulnerabilities in QKD operations."""
    
    def timing_leakage_analysis(self, measurement_times: list, basis_choices: list) -> dict:
        """
        Detect if computation timing correlates with secret basis choices.
        
        Args:
            measurement_times: Array of times taken for state preparation/measurement
            basis_choices: Corresponding basis used (0 for Z, 1 for X)
        """
        z_basis_times = [t for t, b in zip(measurement_times, basis_choices) if b == 0]
        x_basis_times = [t for t, b in zip(measurement_times, basis_choices) if b == 1]
        
        if len(z_basis_times) < 2 or len(x_basis_times) < 2:
            return {'leakage_detected': False, 'status': 'insufficient_data'}
        
        # Statistical test for difference in means (Welch's t-test)
        t_stat, p_value = stats.ttest_ind(z_basis_times, x_basis_times, equal_var=False)
        
        return {
            'leakage_detected': bool(p_value < 0.05),
            'p_value': float(p_value),
            't_stat': float(t_stat),
            'mitigation': 'Implement constant-time operations for basis selection and measurement logic'
        }
    
    def power_analysis_resistance(self, operation_traces: list[np.ndarray]) -> dict:
        """
        Simple power analysis (SPA) resistance check.
        Uses coefficient of variation to determine if operations are distinguishable.
        
        Args:
            operation_traces: List of power fluctuation traces for different operations
        """
        if not operation_traces:
             return {'vulnerable': False, 'status': 'no_traces_provided'}
             
        variances = [np.var(trace) for trace in operation_traces]
        cv = np.std(variances) / (np.mean(variances) + 1e-12)
        
        return {
            'vulnerable': bool(cv > 0.1),  # High coefficient of variation implies distinguishability
            'cv_score': float(cv),
            'mitigation': 'Add power-balancing dummy operations or noise injection at hardware level'
        }
    
    def detector_blinding_test(self, detector_response: np.ndarray, continuous_light_power_mw: float) -> dict:
        """
        Test for detector blinding vulnerability (Lydersen et al. 2010).
        Checks if continuous wave illumination forces detector out of Geiger mode.
        
        Args:
            detector_response: Array of binary detector click responses (0 or 1)
            continuous_light_power_mw: Power of continuous light source in milliwatts
        """
        # Normal quantum behavior: click probability ~ detection efficiency
        # Blinded mode (classical): click probability approaches 1 or 0 deterministically
        
        if continuous_light_power_mw > 1e-3:  # 1 microwatt threshold
            click_prob = np.mean(detector_response)
            # If behavior becomes purely deterministic due to blinding
            is_blinded = bool(abs(click_prob - 1.0) < 0.01 or abs(click_prob - 0.0) < 0.01)
            
            return {
                'blinded': is_blinded,
                'click_probability': float(click_prob),
                'mitigation': 'Monitor DC photocurrent, install optical isolators randomly measuring input power threshold'
            }
        
        return {'blinded': False, 'status': 'power_below_blinding_threshold'}

if __name__ == "__main__":
    analyzer = SideChannelAnalyzer()
    
    # Run a quick simulated test
    bases = np.random.randint(0, 2, 1000)
    # Simulate leaky timing: X basis takes slightly longer
    times = [np.random.normal(5.0, 0.1) if b == 0 else np.random.normal(5.05, 0.1) for b in bases]
    
    res = analyzer.timing_leakage_analysis(times, bases)
    print("Timing Leakage Test Result:", res)
