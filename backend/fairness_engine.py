"""
SportIQ-OS Fairness & Inclusive Allocation Engine
Implements Gini-Fair Dynamic Allocation, Anti-Monopoly Cooldowns,
and Affirmative DEI Ring-Fencing for Community Sports Facilities.
"""

import math
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

# Demographic Equity Weights (DEI Formulation)
DEI_WEIGHTS = {
    "PWD": 1.60,        # Persons with Disabilities / Para-Athletes
    "WOMEN": 1.45,      # Safe-Hour Women Priority Access
    "STUDENT": 1.35,    # Subsidized Student Off-Peak & Youth Access
    "SENIOR": 1.30,     # Senior Citizens Health & Wellness Access
    "GENERAL": 1.00     # General Community Citizens
}

class FairnessEngine:
    def __init__(self):
        # Peak slot weekly cap
        self.MAX_PEAK_SLOTS_PER_WEEK = 2
        # Shadow-Slot auto-release buffer in seconds (2 hours)
        self.SHADOW_RELEASE_BUFFER_SECS = 7200

    def calculate_gini_coefficient(self, allocations: List[int]) -> float:
        """
        Computes the Lorenz Gini Coefficient for demographic slot distribution.
        Gini = 0 (perfect equity), Gini = 1 (complete monopoly).
        Returns equity index normalized where 1.0 is perfectly fair.
        """
        if not allocations or sum(allocations) == 0:
            return 0.0
        
        sorted_alloc = sorted(allocations)
        n = len(sorted_alloc)
        cumsum = 0
        total_sum = sum(sorted_alloc)
        
        cumulative_scores = []
        for val in sorted_alloc:
            cumsum += val
            cumulative_scores.append(cumsum)
            
        # Standard Gini formula
        gini_numerator = 2 * sum((i + 1) * val for i, val in enumerate(sorted_alloc))
        gini_denominator = n * total_sum
        gini = (gini_numerator / gini_denominator) - ((n + 1) / n)
        return max(0.0, min(1.0, float(gini)))

    def calculate_priority_score(
        self,
        user: Dict[str, Any],
        slot: Dict[str, Any],
        consecutive_bookings: int = 0
    ) -> Dict[str, Any]:
        """
        Calculates Dynamic Priority Score Psi(u, t, f)
        Psi = alpha * W_dei + beta * (1 - PeakRatio) + gamma * Reliability - delta * MonopolyPenalty
        """
        dei_group = user.get("dei_group", "GENERAL").upper()
        w_dei = DEI_WEIGHTS.get(dei_group, 1.00)

        # Peak slot utilization ratio in the last 7 days
        peak_used = user.get("peak_bookings_this_week", 0)
        peak_ratio = min(1.0, peak_used / float(self.MAX_PEAK_SLOTS_PER_WEEK))
        peak_availability_factor = max(0.0, 1.0 - peak_ratio)

        # Reliability score (check-in consistency)
        reliability = user.get("reliability_score", 1.0)

        # Exponential Anti-Monopoly Penalty for consecutive daily bookings
        monopoly_penalty = math.exp(0.85 * min(4, consecutive_bookings)) - 1.0 if consecutive_bookings > 0 else 0.0

        # Calibrated weights: alpha=0.40, beta=0.30, gamma=0.15, delta=0.15
        alpha, beta, gamma, delta = 0.40, 0.30, 0.15, 0.15
        
        raw_score = (
            (alpha * w_dei) +
            (beta * peak_availability_factor) +
            (gamma * reliability) -
            (delta * monopoly_penalty)
        )
        normalized_score = max(0.05, min(1.0, raw_score / 1.15))

        return {
            "psi_score": round(normalized_score, 3),
            "breakdown": {
                "dei_weight": w_dei,
                "dei_group": dei_group,
                "peak_availability_factor": round(peak_availability_factor, 2),
                "reliability_factor": round(reliability, 2),
                "monopoly_penalty": round(monopoly_penalty, 3)
            }
        }

    def evaluate_booking_request(
        self,
        user: Dict[str, Any],
        slot: Dict[str, Any],
        consecutive_bookings: int = 0
    ) -> Dict[str, Any]:
        """
        Evaluates a real-time booking attempt against anti-monopoly hard rules,
        DEI ring-fencing, and dynamic scoring.
        """
        dei_group = user.get("dei_group", "GENERAL").upper()
        is_prime = slot.get("is_prime_time", False)
        is_dei_reserved = slot.get("is_dei_reserved", False)
        peak_used = user.get("peak_bookings_this_week", 0)

        # 1. Hard Rule: Peak slot weekly limit for prime time
        if is_prime and peak_used >= self.MAX_PEAK_SLOTS_PER_WEEK:
            return {
                "status": "REJECTED_COOLDOWN",
                "allowed": False,
                "reason": f"Weekly prime-time quota ({self.MAX_PEAK_SLOTS_PER_WEEK} slots) reached. Cooldown active to ensure fair community rotation.",
                "psi_score": 0.1,
                "suggested_off_peak": True
            }

        # 2. Hard Rule: DEI Safe-Hour Ring-Fencing
        if is_dei_reserved and dei_group == "GENERAL":
            # Check time delta to slot start
            slot_start_str = slot.get("start_time")
            is_ring_fenced = True
            if slot_start_str:
                try:
                    slot_start = datetime.fromisoformat(slot_start_str.replace("Z", "+00:00"))
                    now = datetime.now(timezone.utc)
                    time_remaining = (slot_start - now).total_seconds()
                    # If within 2 hours, auto-release to public
                    if time_remaining <= self.SHADOW_RELEASE_BUFFER_SECS:
                        is_ring_fenced = False
                except Exception:
                    pass

            if is_ring_fenced:
                return {
                    "status": "RESERVED_DEI_RINGFENCE",
                    "allowed": False,
                    "reason": "This slot is currently ring-fenced for Women, PwD, and Student priority access. Auto-releases to general public 2 hours prior to start.",
                    "psi_score": 0.2,
                    "auto_release_time": "2 hours before start"
                }

        # 3. Compute dynamic priority score
        scoring = self.calculate_priority_score(user, slot, consecutive_bookings)
        
        return {
            "status": "APPROVED",
            "allowed": True,
            "reason": "Request verified under community equity and anti-monopoly validation.",
            "psi_score": scoring["psi_score"],
            "scoring_breakdown": scoring["breakdown"]
        }
