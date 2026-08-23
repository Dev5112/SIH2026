"""
SportIQ-OS Safety & Overcrowding Detection Engine
Implements Bayesian Multi-Source Sensor Fusion, Crowd Safety Index (CSI),
and the 4-Tier Automated Gate Soft-Lock Response Protocol.
"""

import math
import random
from typing import Dict, List, Any, Tuple

# Usable space and sport safety density constants (m^2 per person)
SPORT_SPATIAL_THRESHOLDS = {
    "BADMINTON": 35.0,
    "TENNIS": 60.0,
    "FOOTBALL": 25.0,
    "SWIMMING": 4.5,
    "BASKETBALL": 28.0,
    "GYM_FLOOR": 6.0
}

class SafetyEngine:
    def __init__(self):
        # Sensor confidence variances (inverse weights)
        self.VAR_QR = 0.05       # Turnstile check-in (high confidence)
        self.VAR_CCTV = 0.15     # YOLO camera detection (medium-high confidence)
        self.VAR_WIFI = 0.40     # Wi-Fi probe requests (noisy / proxy)
        
        # Historical ingress buffer for acceleration calculation
        self.ingress_history: List[int] = []

    def fuse_headcount_sensors(
        self,
        qr_count: int,
        cctv_count: int,
        wifi_count: int
    ) -> Dict[str, Any]:
        """
        Bayesian state filter combining QR turns, CCTV detections, and Wi-Fi probes.
        w_i = (1 / var_i) / sum(1 / var_j)
        """
        w_qr = 1.0 / self.VAR_QR
        w_cctv = 1.0 / self.VAR_CCTV
        w_wifi = 1.0 / self.VAR_WIFI
        total_weight = w_qr + w_cctv + w_wifi

        norm_w_qr = w_qr / total_weight
        norm_w_cctv = w_cctv / total_weight
        norm_w_wifi = w_wifi / total_weight

        fused_headcount = (norm_w_qr * qr_count) + (norm_w_cctv * cctv_count) + (norm_w_wifi * wifi_count)
        estimated_n = max(0, int(round(fused_headcount)))

        return {
            "fused_headcount": estimated_n,
            "raw_inputs": {
                "qr_turnstile": qr_count,
                "cctv_vision": cctv_count,
                "wifi_probes": wifi_count
            },
            "sensor_weights": {
                "w_qr": round(norm_w_qr, 3),
                "w_cctv": round(norm_w_cctv, 3),
                "w_wifi": round(norm_w_wifi, 3)
            }
        }

    def compute_crowd_safety_index(
        self,
        fused_headcount: int,
        max_safe_capacity: int,
        sport_type: str = "BADMINTON",
        usable_area_m2: float = 300.0,
        ingress_delta: int = 0
    ) -> Dict[str, Any]:
        """
        Calculates Crowd Safety Index (CSI) and triggers 4-tier response protocol.
        CSI = (N / Capacity) + lambda * (Delta Ingress)
        """
        # Capacity ratio
        base_capacity_ratio = fused_headcount / max(1.0, float(max_safe_capacity))
        
        # Spatial density check
        spatial_min = SPORT_SPATIAL_THRESHOLDS.get(sport_type.upper(), 30.0)
        current_m2_per_person = usable_area_m2 / max(1, fused_headcount)
        density_penalty = 0.0
        if current_m2_per_person < spatial_min:
            density_penalty = (spatial_min - current_m2_per_person) / spatial_min * 0.20

        # Ingress surge factor
        ingress_surge = max(0.0, float(ingress_delta) * 0.03)

        raw_csi = base_capacity_ratio + density_penalty + ingress_surge
        csi_index = max(0.0, min(1.0, float(raw_csi)))

        # 4-Tier Automated Response Classification
        if csi_index >= 0.92:
            tier = "TIER_4_RED"
            status_label = "CRITICAL: HARD GATE LOCK & DISPATCH"
            soft_lock_active = True
            hard_lock_active = True
            color_hex = "#EF4444"
            action_protocol = "Emergency ingress lockdown. Floodlight alert pulse activated. Rerouting incoming players."
        elif csi_index >= 0.80:
            tier = "TIER_3_ORANGE"
            status_label = "WARNING: INGRESS SOFT-LOCK"
            soft_lock_active = True
            hard_lock_active = False
            color_hex = "#F97316"
            action_protocol = "Turnstiles throttled. Spectators restricted to perimeter buffer zone."
        elif csi_index >= 0.65:
            tier = "TIER_2_YELLOW"
            status_label = "ADVISORY: ELEVATED OCCUPANCY"
            soft_lock_active = False
            hard_lock_active = False
            color_hex = "#F59E0B"
            action_protocol = "Digital signage advisory displayed. Standby queues notified of heavy volume."
        else:
            tier = "TIER_1_GREEN"
            status_label = "NORMAL: SAFE CAPACITY"
            soft_lock_active = False
            hard_lock_active = False
            color_hex = "#10B981"
            action_protocol = "Standard facility operations."

        return {
            "csi_index": round(csi_index, 3),
            "csi_percentage": round(csi_index * 100, 1),
            "tier": tier,
            "status_label": status_label,
            "color_hex": color_hex,
            "soft_lock_active": soft_lock_active,
            "hard_lock_active": hard_lock_active,
            "action_protocol": action_protocol,
            "m2_per_person": round(current_m2_per_person, 1),
            "headcount": fused_headcount,
            "max_capacity": max_safe_capacity
        }

    def generate_simulated_vision_boxes(self, headcount: int) -> List[Dict[str, Any]]:
        """
        Generates simulated YOLO bounding box coordinates for frontend video overlay.
        """
        boxes = []
        random.seed(42 + headcount)
        for i in range(min(24, headcount)):
            x = 80 + int((i % 6) * 130 + random.randint(-15, 15))
            y = 70 + int((i // 6) * 90 + random.randint(-10, 10))
            w = random.randint(35, 55)
            h = random.randint(70, 95)
            confidence = round(random.uniform(0.86, 0.98), 2)
            boxes.append({
                "id": f"person_{i+1}",
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "confidence": confidence,
                "class": "Person"
            })
        return boxes
