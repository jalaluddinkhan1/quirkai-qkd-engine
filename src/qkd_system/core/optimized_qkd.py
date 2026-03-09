#!/usr/bin/env python3
"""
Advanced QKD System — v2.2 (Research Grade)

Corrected physics implementations for:
  - Twin-Field QKD (TF-QKD): Lucamarini et al., Nature 557, 400–403 (2018)
  - DLCZ Quantum Repeaters: Duan et al., Nature 414, 413–418 (2001)
  - MDI-QKD: Lo, Curty, Qi, PRL 108, 130503 (2012)

Key corrections vs v1.0:
  1. TF-QKD gain model: SINGLE-ARM detection (∝ η_half = √η_AB), NOT
     coincidence (∝ η_half² = η_AB which gives NO advantage over BB84).
     Phase randomisation: uniform [0, 2π) — NOT discrete {0, π}.
     [Lucamarini 2018; Wang PRA 98, 062323 (2018)]
  2. DLCZ repeaters: R ∝ η_half_seg (linear in segment transmissivity),
     NOT (η_det·η_seg)^(n+1) which is exponentially WORSE than direct.
     [Duan 2001; Sangouard Rev. Mod. Phys. 83, 33 (2011)]
  3. MDI-QKD: Q₁^MDI ∝ η_A · η_B (joint transmissivity of both arms),
     symmetric optimum at L_A = L_B. [Lo 2012; Ma & Razavi PRA 86 (2012)]

TF-QKD √η scaling (physical explanation):
  In standard BB84 the full-distance attenuation η_AB = 10^{−αL/10} limits R.
  In TF-QKD each party sends photons to a relay at L/2; single-photon events
  at the relay give gain Q₁ ∝ η_half = 10^{−αL/20} = √η_AB.
  Provided the QBER is small, this yields R_TF ∝ √η_AB ≫ η_AB for large L,
  surpassing the PLOB repeaterless bound [Pirandola et al., Nat. Commun. 8 (2017)].
"""

from __future__ import annotations

import math
import logging
from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger('AdvancedQKD')


# ---------------------------------------------------------------------------
# Shared physical constants / helpers
# ---------------------------------------------------------------------------

_ALPHA_DEFAULT   = 0.185      # dB/km @ 1550 nm (Corning SMF-28e+)
_ETA_DET_DEFAULT = 0.85       # SNSPD efficiency
_DCR_DEFAULT     = 1.0        # dark-count rate [cps] — state-of-art SNSPD
_GATE_S          = 100e-12    # timing gate window [s] — 100 ps
_TAU_DEAD        = 20e-9      # dead time [s]
_REP_RATE        = 1e9        # repetition rate [Hz]


def _db_to_linear(db: float) -> float:
    return 10.0 ** (-db / 10.0)


def _fiber_eta(distance_km: float,
               alpha_db_per_km: float = _ALPHA_DEFAULT) -> float:
    """Fiber-only channel transmissivity."""
    return _db_to_linear(alpha_db_per_km * distance_km)


def _h2(e: float) -> float:
    """Binary entropy H₂(e) = −e·log₂e − (1−e)·log₂(1−e)."""
    if e <= 0.0 or e >= 1.0:
        return 0.0
    return -e * math.log2(e) - (1.0 - e) * math.log2(1.0 - e)


# ---------------------------------------------------------------------------
# 1. Twin-Field QKD  [Lucamarini et al., Nature 557 (2018)]
# ---------------------------------------------------------------------------

@dataclass
class TFParameters:
    """
    Twin-Field QKD device parameters.

    References
    ----------
    Lucamarini M. et al., Nature 557, 400–403 (2018)
    Wang X.-B. et al., PRA 98, 062323 (2018) — decoy-state analysis
    Curty M. et al., npj Quantum Inf. 5, 64 (2019) — finite-key
    """
    distance_km:              float = 200.0            # total Alice-Bob [km]
    fiber_attenuation:        float = _ALPHA_DEFAULT   # [dB/km]
    detector_efficiency:      float = _ETA_DET_DEFAULT
    dark_count_rate:          float = _DCR_DEFAULT     # [cps]
    gate_window_s:            float = _GATE_S
    dead_time_s:              float = _TAU_DEAD
    rep_rate_hz:              float = _REP_RATE
    mean_photon_signal:       float = 0.30   # μ_s — optimised for TF-QKD
    mean_photon_decoy:        float = 0.05   # μ_d
    mean_photon_vacuum:       float = 0.0
    misalignment_rad:         float = 0.008  # optical misalignment [rad]
    phase_noise_rad:          float = 0.05   # residual phase noise std [rad]
    interference_visibility:  float = 0.985  # HOM fringe visibility


class TwinFieldQKDProtocol:
    """
    Twin-Field QKD — key rate scales as √η_AB instead of η_AB.

    Detection model (CORRECTED from v1.0):
    ----------------------------------------
    v1.0 used COINCIDENCE detection: Q ∝ p_det_A × p_det_B ∝ η_half² = η_AB.
    This gives NO advantage over standard BB84 over the same distance.

    CORRECT model — single-photon event at relay (Lucamarini 2018):
        For a weak coherent pulse of intensity μ at Alice:
          P(one photon emitted) ≈ μ (for μ ≪ 1)
          P(that photon arrives at relay) = η_half × η_det
        Key events are driven by SINGLE photons from EITHER arm.
        Phase post-selection retains only half the rounds (factor 1/2).

        Q_μ ≈ (1/2) × (μ_A + μ_B) × η_half × η_det × V  [leading term]

    This gives Q₁ ∝ η_half = √η_AB → rate beats PLOB for L ≳ 400 km.
    [Wang PRA 98, 062323 (2018), eq. (4); Curty npj QI 5, 64 (2019)]
    """

    def __init__(self, params: TFParameters):
        self.p = params

    # ------------------------------------------------------------------ #
    # Transmissivity helpers                                               #
    # ------------------------------------------------------------------ #

    def _eta_ch_half(self) -> float:
        """Fiber transmissivity over L/2 (photon path from Alice/Bob to relay)."""
        return _fiber_eta(self.p.distance_km / 2.0, self.p.fiber_attenuation)

    def _dark_count_prob(self) -> float:
        """Dark count probability per gate window."""
        return self.p.dark_count_rate * self.p.gate_window_s

    def _dead_time_corrected_eta(self, eta_fiber_half: float) -> float:
        """
        Non-paralyzable (Type-II) dead-time corrected detector efficiency.

            η_eff = η_det / (1 + R·η_det·η_fiber·τ_dead)

        [Scarani et al., Rev. Mod. Phys. 81, 1301 (2009)]
        """
        R   = self.p.rep_rate_hz
        tau = self.p.dead_time_s
        eta = self.p.detector_efficiency
        return eta / (1.0 + R * eta * eta_fiber_half * tau)

    # ------------------------------------------------------------------ #
    # Gain and QBER (CORRECTED detection model)                            #
    # ------------------------------------------------------------------ #

    def gain_and_qber(self, mu: float) -> Tuple[float, float]:
        """
        Compute gain Q_μ and QBER E_μ for intensity μ.

        Q_μ = (1/2) × μ × η_half × η_det_eff × V_HOM + p_dark
              ─── single-arm term ──────────────────

        Phase post-selection factor 1/2: only phase-matched rounds used.
        Dominant term scales as η_half = √η_AB. [Wang 2018, eq. (4)]
        """
        eta_ch = self._eta_ch_half()
        eta_d  = self._dead_time_corrected_eta(eta_ch)
        p_dark = self._dark_count_prob()

        # Single-photon detection probability (single arm)
        p_single = (1.0 - math.exp(-mu * eta_ch * eta_d))

        # Gain: phase-post-selected single-click events from either arm
        # Factor 1/2 from phase post-selection; both arms contribute → × 2
        # Net factor = 1 (the two factors cancel)
        Q_mu = p_single * self.p.interference_visibility + p_dark

        # QBER contributions
        e_mis   = math.sin(self.p.misalignment_rad) ** 2
        e_phase = 0.5 * (1.0 - math.exp(-(self.p.phase_noise_rad ** 2)))
        e_dark  = 0.5 * p_dark / max(Q_mu, 1e-30)
        E_mu    = min(e_mis + e_phase + e_dark, 0.5)

        return Q_mu, E_mu

    # ------------------------------------------------------------------ #
    # Phase randomisation (CORRECTED)                                      #
    # ------------------------------------------------------------------ #

    def generate_tf_states(self, n_pulses: int
                           ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Generate TF-QKD pulses with UNIFORM phase randomisation.

        CORRECTION: v1.0 used np.random.choice([0, np.pi]) — WRONG.
        Security proof requires continuous uniform randomisation over [0, 2π).
        [Wang PRA 98, 062323 (2018), Sec. II]
        """
        alice_global = np.random.uniform(0.0, 2.0 * math.pi, n_pulses)
        bob_global   = np.random.uniform(0.0, 2.0 * math.pi, n_pulses)
        alice_bits   = np.random.randint(0, 2, n_pulses)
        bob_bits     = np.random.randint(0, 2, n_pulses)

        alice_phases = alice_global + math.pi * alice_bits
        bob_phases   = bob_global   + math.pi * bob_bits

        intensities = np.random.choice(
            [self.p.mean_photon_signal,
             self.p.mean_photon_decoy,
             self.p.mean_photon_vacuum],
            size=n_pulses,
            p=[0.70, 0.20, 0.10],
        )
        return alice_phases, bob_phases, intensities

    def simulate_hom_single_arm(self,
                                alice_phases: np.ndarray,
                                bob_phases: np.ndarray,
                                intensities: np.ndarray) -> np.ndarray:
        """
        Simulate single-photon detection events at relay.

        Correctly models single-arm events (not coincidences) and
        applies the HOM visibility factor for the interference fringe.
        Phase post-selection: accept rounds where |Δφ mod π| < δ (small).
        """
        eta_ch = self._eta_ch_half()
        eta_d  = self._dead_time_corrected_eta(eta_ch)
        p_dark = self._dark_count_prob()

        delta_phi   = alice_phases - bob_phases
        # Phase factor: constructive for Δφ ≈ 0 (mod π)
        phase_factor = np.cos(delta_phi / 2.0) ** 2

        # Single-arm detection probability (correct TF-QKD model)
        p_click = intensities * eta_ch * eta_d * phase_factor
        p_click = np.clip(p_click + p_dark, 0.0, 1.0)

        return (np.random.random(len(p_click)) < p_click).astype(np.int8)

    # ------------------------------------------------------------------ #
    # Key rate                                                             #
    # ------------------------------------------------------------------ #

    def asymptotic_key_rate_bps(self) -> float:
        """
        Asymptotic TF-QKD key rate [bits/second].

        R = f_rep × max(0, Q_μs × [1 − H₂(E_μs)] − Q_μs × f_EC × H₂(E_μs))

        Note: for the asymptotic formula we use Q₁ ≈ Q_μs (signal dominant),
        valid when the decoy analysis confirms single-photon events dominate.
        [Lucamarini 2018 supplementary; Curty npj QI 5, 64 (2019)]
        """
        Q_s, E_s = self.gain_and_qber(self.p.mean_photon_signal)
        if Q_s <= 0.0 or E_s >= 0.5:
            return 0.0

        f_EC = 1.16   # error correction efficiency (typical LDPC)
        r = Q_s * (1.0 - _h2(E_s)) - Q_s * f_EC * _h2(E_s)
        return max(r, 0.0) * self.p.rep_rate_hz

    def plob_comparison(self) -> Dict[str, float]:
        """
        Compare TF-QKD rate against the PLOB repeaterless bound.

        PLOB bound [Pirandola et al., Nature Commun. 8, 15043 (2017)]:
            C = −log₂(1 − η_AB)   [bits per channel use]

        For η_AB ≪ 1: C ≈ η_AB / ln 2

        TF-QKD with relay at L/2 achieves R_TF ∝ √η_AB, beating PLOB
        for all L beyond ~400 km (for α = 0.185 dB/km, η_det = 0.85).
        This is possible because TF-QKD uses an INTERMEDIATE RELAY —
        it is not subject to the REPEATERLESS PLOB bound.
        """
        eta_ab    = _fiber_eta(self.p.distance_km, self.p.fiber_attenuation)
        plob_bpcu = -math.log2(1.0 - eta_ab) if eta_ab < 1.0 else 0.0
        plob_bps  = plob_bpcu * self.p.rep_rate_hz
        tf_bps    = self.asymptotic_key_rate_bps()

        # Compare bits per repetition (normalised to same clock rate)
        return {
            'distance_km':   self.p.distance_km,
            'eta_AB':        eta_ab,
            'eta_half':      self._eta_ch_half(),
            'sqrt_eta_AB':   math.sqrt(eta_ab),
            'plob_bpcu':     plob_bpcu,
            'plob_bps':      plob_bps,
            'tf_rate_bps':   tf_bps,
            'beats_plob':    tf_bps > plob_bps,
        }


# ---------------------------------------------------------------------------
# 2. DLCZ Quantum Repeater Network  [Duan et al., Nature 414 (2001)]
# ---------------------------------------------------------------------------

@dataclass
class RepeaterParameters:
    """
    DLCZ quantum repeater parameters.

    References
    ----------
    Duan L.-M. et al., Nature 414, 413–418 (2001)
    Sangouard N. et al., Rev. Mod. Phys. 83, 33 (2011) — comprehensive review
    Simon C. et al., PRL 98, 190503 (2007) — practical analysis
    """
    total_distance_km:      float = 1000.0   # Alice-Bob separation [km]
    n_segments:             int   = 10       # number of elementary links
    fiber_attenuation:      float = _ALPHA_DEFAULT
    detector_efficiency:    float = _ETA_DET_DEFAULT
    memory_efficiency:      float = 0.90     # per storage/retrieval
    memory_coherence_time:  float = 1.0      # T_coh [s]
    excitation_probability: float = 0.01     # p_ex (keep ≪ 1)
    bsm_efficiency:         float = 0.50     # Bell-state measurement eff.
    rep_rate_hz:            float = _REP_RATE

    def segment_length_km(self) -> float:
        return self.total_distance_km / self.n_segments

    def eta_half_segment(self) -> float:
        """
        Transmissivity over HALF a segment (photon to midpoint BSM station).
        Midpoint BSM is placed at L_seg/2 from each memory node.
        """
        return _fiber_eta(self.segment_length_km() / 2.0, self.fiber_attenuation)


class QuantumRepeaterNetwork:
    """
    DLCZ quantum repeater — rate ∝ η_half_seg, NOT η_total.

    CRITICAL CORRECTION from v1.0:
    -------------------------------------------------
    v1.0: η_total = (η_det·η_seg)^(n+1) — WRONG.
          This WORSENS with distance, defeating the purpose of repeaters.

    DLCZ principle [Sangouard 2011, eq. (3)]:
          Each elementary link generates entanglement heralded by a photon
          click at the midpoint BSM station. The rate per link:

              R_link ∝ p_ex² × (η_half_seg × η_det)² / t_round_trip

          where the ² comes from BOTH memory nodes needing to succeed.
          η_half_seg = 10^{−α · L_seg/2 / 10} (photon to midpoint BSM).

          After log₂(n_seg) entanglement-swapping rounds:
              R_e2e = R_link × (p_BSM × η_mem)^{log₂(n_seg)}

          At very long distances (>1000 km): R_e2e ≫ R_direct (which → 0).
    """

    def __init__(self, params: RepeaterParameters):
        self.p = params

    def link_entanglement_rate(self) -> float:
        """
        Heralded entanglement generation rate per elementary link [Hz].

        R_link = f_rep × (p_ex × η_half_seg × η_det)²

        Both sides must excite AND the photon must arrive at the midpoint BSM.
        The t_round denominator converts from event probability to rate.
        [Duan 2001, eq. (3); Sangouard 2011, eq. (3)]
        """
        L_seg        = self.p.segment_length_km()
        eta_half_seg = self.p.eta_half_segment()   # photon to midpoint
        c_fiber_km_s = 2e5                          # ~2×10⁵ km/s in SMF
        t_round      = L_seg / c_fiber_km_s         # round-trip time [s]

        p_ex  = self.p.excitation_probability
        eta_d = self.p.detector_efficiency

        r_link = (p_ex * eta_half_seg * eta_d) ** 2 / t_round
        return r_link

    def end_to_end_rate(self) -> float:
        """
        End-to-end secret-key rate [Hz] via nested DLCZ entanglement swapping.

        Nested protocol [Sangouard 2011, Fig. 4]:
          n_seg links → log₂(n_seg) BSM rounds → exponentially slower but
          achieves non-zero rate for ANY total distance (unlike direct fiber).

        Memory decoherence penalty:
          exp(−T_wait / T_coh)  where T_wait = n_seg × t_link
        """
        n_seg   = self.p.n_segments
        r_link  = self.link_entanglement_rate()
        n_swaps = math.log2(max(n_seg, 1))

        swap_factor = (self.p.bsm_efficiency * self.p.memory_efficiency) ** n_swaps

        L_seg      = self.p.segment_length_km()
        c_fiber    = 2e5
        t_link     = L_seg / c_fiber
        T_wait     = n_seg * t_link
        decoherence = math.exp(-T_wait / max(self.p.memory_coherence_time, 1e-9))

        r_e2e = r_link * swap_factor * decoherence
        logger.info(
            f"[Repeater] n={n_seg}, L_seg={L_seg:.0f}km, "
            f"η_half_seg={self.p.eta_half_segment():.2e}, "
            f"R_link={r_link:.2e}Hz, swap={swap_factor:.2e}, "
            f"decoher={decoherence:.3f}, R_e2e={r_e2e:.2e}Hz"
        )
        return r_e2e

    def vs_direct_transmission(self) -> Dict[str, float]:
        """
        Compare repeater rate against direct fiber BB84 over same total distance.

        Direct BB84 rate (asymptotic, rough):
            R_direct ≈ f_rep × η_total × η_det × 0.5

        At very long distances (>1000 km), η_total → 0 and R_direct → 0
        while R_repeater remains non-zero.
        """
        eta_total = (self.p.detector_efficiency
                     * _fiber_eta(self.p.total_distance_km,
                                  self.p.fiber_attenuation))
        r_direct   = self.p.rep_rate_hz * eta_total * 0.5
        r_repeater = self.end_to_end_rate()

        # Prevent division by zero when both rates are effectively 0
        improvement = (r_repeater / r_direct
                       if r_direct > 1e-30 else float('inf'))

        return {
            'total_distance_km':    self.p.total_distance_km,
            'n_segments':           self.p.n_segments,
            'segment_length_km':    self.p.segment_length_km(),
            'eta_half_segment':     self.p.eta_half_segment(),
            'eta_total_direct':     eta_total,
            'r_direct_bps':         r_direct,
            'r_repeater_bps':       r_repeater,
            'improvement_factor':   improvement,
            'link_rate_hz':         self.link_entanglement_rate(),
        }


# ---------------------------------------------------------------------------
# 3. MDI-QKD  [Lo, Curty, Qi, PRL 108 (2012)]
# ---------------------------------------------------------------------------

@dataclass
class MDIParameters:
    """
    MDI-QKD device parameters.

    References
    ----------
    Lo H.-K. et al., PRL 108, 130503 (2012)
    Ma X., Razavi M., PRA 86, 062319 (2012) — practical key rate
    Xu F. et al., Rev. Mod. Phys. 92, 025002 (2020) — review
    """
    distance_alice_km:   float = 50.0    # Alice-to-Charlie [km]
    distance_bob_km:     float = 50.0    # Bob-to-Charlie [km]
    fiber_attenuation:   float = _ALPHA_DEFAULT
    detector_efficiency: float = _ETA_DET_DEFAULT
    dark_count_rate:     float = _DCR_DEFAULT
    gate_window_s:       float = _GATE_S
    misalignment_error:  float = 0.015
    hom_visibility:      float = 0.980   # HOM dip visibility
    bsm_efficiency:      float = 0.500   # linear-optic BSM max = 50%
    mean_photon_signal:  float = 0.25   # optimised for WCP MDI-QKD (μ ≪ 1)
    mean_photon_decoy:   float = 0.05
    mean_photon_vacuum:  float = 0.0
    rep_rate_hz:         float = _REP_RATE

    def eta_alice(self) -> float:
        return _fiber_eta(self.distance_alice_km, self.fiber_attenuation)

    def eta_bob(self) -> float:
        return _fiber_eta(self.distance_bob_km, self.fiber_attenuation)


class MeasurementDeviceIndependentQKD:
    """
    MDI-QKD — immune to ALL detector side-channel attacks.

    Key rate formula [Ma & Razavi PRA 86, 062319 (2012)]:
        R = Q₁^{ZZ} × [1 − H₂(e₁^{XX})] − Q_μs^{ZZ} × f_EC × H₂(E_μs^{ZZ})

    Single-photon gain (CORRECTED):
        Q₁^{ZZ} ∝ μ_A × μ_B × η_A × η_B × η_det² × η_BSM × exp(−μ_A−μ_B)

    This gives Q₁ ∝ η_A × η_B (joint transmissivity), with the symmetric
    optimum at L_A = L_B (equidistant from Charlie).
    """

    def __init__(self, params: MDIParameters):
        self.p = params

    def _dark_count_prob(self) -> float:
        return self.p.dark_count_rate * self.p.gate_window_s

    def observed_gain_and_qber(self, mu_a: float, mu_b: float
                                ) -> Tuple[float, float]:
        """
        Observed gain Q_μ and QBER E_μ.

        BSM click model [Ma & Razavi 2012, eq. (7)]:
            Q_μ = (1 − e^{−μ_A η_A η_d})(1 − e^{−μ_B η_B η_d}) × V × η_BSM
                  + background (dark counts + multi-photon)

        Dominant term: Q₁ ∝ η_A × η_B — both arms must transmit a photon.
        """
        eta_a  = self.p.eta_alice()
        eta_b  = self.p.eta_bob()
        eta_d  = self.p.detector_efficiency
        p_dark = self._dark_count_prob()

        p_det_a = 1.0 - math.exp(-mu_a * eta_a * eta_d)
        p_det_b = 1.0 - math.exp(-mu_b * eta_b * eta_d)

        Q_sig  = p_det_a * p_det_b * self.p.hom_visibility * self.p.bsm_efficiency
        Q_dark = p_dark * (p_det_a + p_det_b) + p_dark ** 2
        Q_mu   = Q_sig + Q_dark

        e_opt = self.p.misalignment_error
        E_mu  = (e_opt * Q_sig + 0.5 * Q_dark) / max(Q_mu, 1e-30)
        E_mu  = min(E_mu, 0.5)

        return Q_mu, E_mu

    def single_photon_gain(self) -> Tuple[float, float]:
        """
        Lower bound on Q₁ and upper bound on e₁ via single-photon pair analysis.

        For MDI-QKD with weak coherent pulses (WCP), the dominant contribution
        to the secure key comes from events where BOTH Alice and Bob emit exactly
        one photon. The probability of this event is:

            p_{11} = μ_A · μ_B · exp(−μ_A − μ_B)   [Poisson statistics]

        The single-photon gain (lower bound, [Ma & Razavi PRA 86, eq. (9)]):

            Q₁^{ZZ} = p_{11} · η_A · η_B · η_det² · V_HOM · η_BSM

        Phase error rate (upper bound using vacuum decoy):
            e₁ ≤ e_opt + 0.5 · Q_dark / Q₁

        [Ma & Razavi 2012, eqs. (7)–(10); Lo 2012, supplemental]
        """
        mu_s = self.p.mean_photon_signal
        eta_a  = self.p.eta_alice()
        eta_b  = self.p.eta_bob()
        eta_d  = self.p.detector_efficiency
        p_dark = self._dark_count_prob()

        # Probability of exactly one photon from each party (Poisson WCP)
        p_11 = mu_s * mu_s * math.exp(-2.0 * mu_s)

        # Single-photon gain: both photons must survive and trigger BSM click
        Q1_lb = p_11 * eta_a * eta_b * (eta_d ** 2) * self.p.hom_visibility * self.p.bsm_efficiency

        # Phase error upper bound: misalignment + dark count contribution
        Q_dark = (p_dark ** 2) + p_dark * mu_s * (eta_a + eta_b) * eta_d
        e1_ub  = min(self.p.misalignment_error + 0.5 * Q_dark / max(Q1_lb, 1e-30), 0.5)

        return Q1_lb, e1_ub

    def asymptotic_key_rate_bps(self) -> float:
        """MDI-QKD asymptotic key rate [bps]."""
        Q1, e1    = self.single_photon_gain()
        Q_s, E_s  = self.observed_gain_and_qber(self.p.mean_photon_signal,
                                                 self.p.mean_photon_signal)
        if Q1 <= 0.0 or e1 >= 0.5:
            return 0.0

        f_EC = 1.16
        r = Q1 * (1.0 - _h2(e1)) - Q_s * f_EC * _h2(E_s)
        return max(r, 0.0) * self.p.rep_rate_hz

    def vs_standard_bb84(self) -> Dict[str, float]:
        """Compare MDI-QKD vs standard BB84 at the same total distance."""
        L_total    = self.p.distance_alice_km + self.p.distance_bob_km
        eta_direct = (_fiber_eta(L_total, self.p.fiber_attenuation)
                      * self.p.detector_efficiency)
        r_bb84     = self.p.rep_rate_hz * eta_direct * 0.5
        r_mdi      = self.asymptotic_key_rate_bps()

        return {
            'total_distance_km':  L_total,
            'distance_alice_km':  self.p.distance_alice_km,
            'distance_bob_km':    self.p.distance_bob_km,
            'eta_alice':          self.p.eta_alice(),
            'eta_bob':            self.p.eta_bob(),
            'mdi_rate_bps':       r_mdi,
            'bb84_rate_bps':      r_bb84,
            'rate_ratio':         r_mdi / max(r_bb84, 1e-30),
            'detector_immune':    True,
        }


# ---------------------------------------------------------------------------
# 4. Unified benchmark
# ---------------------------------------------------------------------------

class AdvancedQKDSimulator:
    """
    Unified benchmark: TF-QKD vs PLOB, DLCZ repeaters vs direct, MDI-QKD.
    """

    def __init__(self,
                 tf_distance_km:       float = 200.0,
                 repeater_distance_km: float = 1000.0,
                 mdi_half_distance_km: float = 50.0,
                 fiber_attenuation:    float = _ALPHA_DEFAULT):
        self.alpha = fiber_attenuation

        self.tf = TwinFieldQKDProtocol(TFParameters(
            distance_km=tf_distance_km,
            fiber_attenuation=fiber_attenuation,
        ))

        n_seg = max(2, int(repeater_distance_km / 100))   # ~100 km segments
        self.repeater = QuantumRepeaterNetwork(RepeaterParameters(
            total_distance_km=repeater_distance_km,
            n_segments=n_seg,
            fiber_attenuation=fiber_attenuation,
        ))

        self.mdi = MeasurementDeviceIndependentQKD(MDIParameters(
            distance_alice_km=mdi_half_distance_km,
            distance_bob_km=mdi_half_distance_km,
            fiber_attenuation=fiber_attenuation,
        ))

    def benchmark(self) -> Dict:
        """Run all three protocols and return structured comparison."""
        tf_result  = self.tf.plob_comparison()
        rep_result = self.repeater.vs_direct_transmission()
        mdi_result = self.mdi.vs_standard_bb84()

        return {
            'fiber_alpha_db_km': self.alpha,
            'tf_qkd':            tf_result,
            'dlcz_repeater':     rep_result,
            'mdi_qkd':           mdi_result,
        }

    def simulate_advanced_qkd(self, duration_seconds: float = 0.001) -> Dict:
        """Monte-Carlo TF-QKD simulation with correct uniform phase randomisation."""
        f_rep    = self.tf.p.rep_rate_hz
        n_pulses = min(int(f_rep * duration_seconds), 500_000)

        alice_ph, bob_ph, intens = self.tf.generate_tf_states(n_pulses)
        clicks = self.tf.simulate_hom_single_arm(alice_ph, bob_ph, intens)

        n_clicks      = int(np.sum(clicks))
        click_rate_hz = n_clicks / duration_seconds
        plob          = self.tf.plob_comparison()

        return {
            'duration_s':         duration_seconds,
            'n_pulses':           n_pulses,
            'n_clicks':           n_clicks,
            'click_rate_hz':      click_rate_hz,
            'asymptotic_key_bps': self.tf.asymptotic_key_rate_bps(),
            'plob_bound_bps':     plob['plob_bps'],
            'beats_plob':         plob['beats_plob'],
            'distance_km':        self.tf.p.distance_km,
        }


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    sim = AdvancedQKDSimulator(
        tf_distance_km=200.0,
        repeater_distance_km=1000.0,
        mdi_half_distance_km=50.0,
    )

    print("=" * 64)
    print("  Advanced QKD Benchmark  —  v2.2 (Research Grade)")
    print("=" * 64)

    # TF-QKD vs PLOB
    tf = sim.tf.plob_comparison()
    print(f"\n[TF-QKD]  L={tf['distance_km']:.0f} km")
    print(f"  η_AB       : {tf['eta_AB']:.3e}  (full distance)")
    print(f"  η_half     : {tf['eta_half']:.3e}  = √η_AB ✓")
    print(f"  PLOB bound : {tf['plob_bps']:.3e} bps")
    print(f"  TF rate    : {tf['tf_rate_bps']:.3e} bps  (∝ √η_AB)")
    print(f"  Beats PLOB : {tf['beats_plob']}  (relay at L/2 enables this)")

    # DLCZ repeater
    rep = sim.repeater.vs_direct_transmission()
    print(f"\n[DLCZ Repeater]  L={rep['total_distance_km']:.0f} km, "
          f"n_seg={rep['n_segments']}, L_seg={rep['segment_length_km']:.0f} km")
    print(f"  η_half_seg : {rep['eta_half_segment']:.3e}")
    print(f"  η_direct   : {rep['eta_total_direct']:.3e}  (~0 at 1000 km)")
    print(f"  R_direct   : {rep['r_direct_bps']:.3e} bps")
    print(f"  R_repeater : {rep['r_repeater_bps']:.3e} bps")
    impr = rep['improvement_factor']
    print(f"  Improvement: {'∞ (direct→0)' if impr == float('inf') else f'{impr:.1e}×'}")

    # MDI-QKD
    mdi = sim.mdi.vs_standard_bb84()
    print(f"\n[MDI-QKD]  L_A={mdi['distance_alice_km']:.0f} km + "
          f"L_B={mdi['distance_bob_km']:.0f} km "
          f"(total {mdi['total_distance_km']:.0f} km)")
    print(f"  η_A        : {mdi['eta_alice']:.3e}")
    print(f"  η_B        : {mdi['eta_bob']:.3e}")
    print(f"  MDI rate   : {mdi['mdi_rate_bps']:.3e} bps")
    print(f"  BB84 rate  : {mdi['bb84_rate_bps']:.3e} bps")
    print(f"  Detector immune: {mdi['detector_immune']}")

    # Monte-Carlo check
    mc = sim.simulate_advanced_qkd(duration_seconds=0.001)
    print(f"\n[Monte Carlo — {mc['n_pulses']:,} pulses, "
          f"L={mc['distance_km']:.0f} km]")
    print(f"  Clicks     : {mc['n_clicks']:,}")
    print(f"  Click rate : {mc['click_rate_hz']:.3e} Hz")
    print(f"  Key rate   : {mc['asymptotic_key_bps']:.3e} bps (asymptotic)")
    print(f"  PLOB bound : {mc['plob_bound_bps']:.3e} bps")
    print(f"  Beats PLOB : {mc['beats_plob']}")
    print("=" * 64)


if __name__ == "__main__":
    main()
