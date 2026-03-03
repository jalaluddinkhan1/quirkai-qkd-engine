#!/usr/bin/env python3
"""
QKD Performance Analysis
"""

import numpy as np
import matplotlib.pyplot as plt
from ..core.qkd_protocol_engine import *

def analyze_channel_physics():
    dp = DeviceParameters(distance_km=100.0)
    
    fiber_loss_db = dp.fiber_attenuation * dp.distance_km
    fiber_loss_linear = 10 ** (-fiber_loss_db / 10)
    total_transmittance = dp.detector_efficiency * fiber_loss_linear
    
    pulse_rate = dp.pulse_repetition_rate
    mean_photons = dp.mean_photon_number_signal
    single_photon_prob = total_transmittance * mean_photons * np.exp(-mean_photons)
    detection_rate = pulse_rate * single_photon_prob
    
    print(f"100km Channel: {fiber_loss_db:.1f}dB loss, {detection_rate:.0f} Hz detection rate")
    
    return {
        'fiber_loss_db': fiber_loss_db,
        'total_transmittance': total_transmittance,
        'detection_rate': detection_rate,
        'single_photon_prob': single_photon_prob
    }

def compare_performance():
    your_results = {
        'distance_km': 100.0,
        'detection_rate': 1242,
        'qber': 0.5892,
        'key_rate': 0,
    }
    
    advanced_results = {
        'distance_km': 100.0,
        'detection_rate': 10000,
        'qber': 2.0,
        'key_rate': 1000,
    }
    
    detection_ratio = your_results['detection_rate'] / advanced_results['detection_rate']
    
    print(f"Your System: {your_results['detection_rate']:,} Hz, QBER: {your_results['qber']:.3f}%, Key: {your_results['key_rate']} bps")
    print(f"Advanced System: {advanced_results['detection_rate']:,} Hz, QBER: {advanced_results['qber']:.1f}%, Key: {advanced_results['key_rate']:,} bps")
    print(f"Detection Efficiency: {detection_ratio:.3f} ({detection_ratio*100:.1f}%)")
    
    if your_results['key_rate'] == 0:
        print("Status: FAILED - Security bounds not met")
    
    return your_results, advanced_results

def identify_improvements():
    print("\nIMPROVEMENTS NEEDED:")
    print("1. Hardware: Detector efficiency 85%->95%, dark count 1e-8->1e-9")
    print("2. Protocol: Twin-Field QKD, Measurement-Device-Independent QKD")
    print("3. Security: Relax epsilon for 100km (1e-10->1e-8), optimize decoy states")
    print("4. Error Correction: Replace CASCADE with LDPC (f_EC=1.05)")

def plot_performance_comparison():
    try:
        distances = [10, 25, 50, 100]
        your_rates = [4000, 2000, 500, 0]
        advanced_rates = [8000, 5000, 2000, 1000]
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        ax1.plot(distances, your_rates, 'b-o-', label='Your System', linewidth=2)
        ax1.plot(distances, advanced_rates, 'r-s--', label='Advanced', linewidth=2)
        ax1.set_xlabel('Distance (km)')
        ax1.set_ylabel('Key Rate (bps)')
        ax1.set_title('QKD Key Rate vs Distance')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        ax2.plot(distances, your_rates, 'b-o-', label='Your System', linewidth=2)
        ax2.plot(distances, advanced_rates, 'r-s--', label='Advanced', linewidth=2)
        ax2.set_xlabel('Distance (km)')
        ax2.set_ylabel('Detection Rate (Hz)')
        ax2.set_title('QKD Detection Rate vs Distance')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('qkd_performance_comparison.png', dpi=300, bbox_inches='tight')
        print("Performance plot saved as 'qkd_performance_comparison.png'")
        
    except ImportError:
        print("Matplotlib not available for plotting")
    except Exception as e:
        print(f"Plotting failed: {e}")

def main():
    analyze_channel_physics()
    compare_performance()
    identify_improvements()
    plot_performance_comparison()
    print("\nSUMMARY: Hardware upgrades + protocol enhancements needed for 100km")

if __name__ == "__main__":
    main()
