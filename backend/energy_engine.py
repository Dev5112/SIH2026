"""
SportIQ-OS JouleSaver Energy Optimization Engine
Simulates physics-based power draw across court lighting and HVAC,
schedules relay dispatch, and calculates live carbon offset metrics.
"""

import math
from typing import Dict, List, Any

# Standard power rating constants
COURT_LIGHT_RATED_KW = 4.8      # 4.8 kW floodlight bank per court
HVAC_BASELINE_KW = 8.5          # 8.5 kW per indoor arena zone
VENTILATION_FAN_KW = 1.2        # Auxiliary ventilation
CO2_KG_PER_KWH = 0.82           # Indian power grid carbon intensity factor (kg CO2 / kWh)

class EnergyEngine:
    def __init__(self):
        self.cumulative_kwh_saved = 142.5 # Initialized historical baseline for demo
        self.cumulative_co2_saved = 142.5 * CO2_KG_PER_KWH

    def calculate_court_power_draw(
        self,
        is_booked: bool,
        is_occupied: bool,
        ambient_lux: int = 150,
        target_lux: int = 400,
        outdoor_temp_c: float = 31.0,
        indoor_target_temp_c: float = 23.0,
        joulesaver_enabled: bool = True
    ) -> Dict[str, Any]:
        """
        Calculates instantaneous power draw (kW) comparing Unoptimized Baseline vs. JouleSaver AI.
        """
        # --- Baseline Calculation (Traditional Dumb Timer / Always ON) ---
        # Dumb system runs lights at 100% whenever booked (or entire night) and HVAC at max
        baseline_light_kw = COURT_LIGHT_RATED_KW if ambient_lux < target_lux else 0.0
        baseline_hvac_kw = HVAC_BASELINE_KW + (0.15 * max(0.0, outdoor_temp_c - indoor_target_temp_c))
        baseline_total_kw = baseline_light_kw + baseline_hvac_kw + VENTILATION_FAN_KW

        # --- JouleSaver AI Optimized Mode ---
        if not joulesaver_enabled:
            optimized_total_kw = baseline_total_kw
            lux_dimmer_level = 100
            relays = {
                "floodlight_main": True,
                "floodlight_aux": True,
                "hvac_compressor": True,
                "exhaust_fans": True
            }
        else:
            # 1. Lighting logic with ambient daylight harvesting & occupancy gating
            if not is_booked or not is_occupied:
                # Standby eco-lux (15% for safety pathfinding if dark)
                lux_dimmer_level = 15 if ambient_lux < target_lux else 0
                opt_light_kw = COURT_LIGHT_RATED_KW * (lux_dimmer_level / 100.0)
                relays_light_main = bool(lux_dimmer_level > 0)
                relays_light_aux = False
            else:
                # Active play: daylight harvesting
                daylight_contribution = min(1.0, float(ambient_lux) / max(1.0, float(target_lux)))
                dimmer_pct = max(0.20, 1.0 - (0.80 * daylight_contribution))
                lux_dimmer_level = int(dimmer_pct * 100)
                opt_light_kw = COURT_LIGHT_RATED_KW * dimmer_pct
                relays_light_main = True
                relays_light_aux = bool(dimmer_pct > 0.60)

            # 2. HVAC logic: dynamic thermal load modulation
            if not is_occupied:
                opt_hvac_kw = HVAC_BASELINE_KW * 0.25 # Standby ventilation only
                relays_hvac = False
            else:
                thermal_delta = max(0.0, outdoor_temp_c - indoor_target_temp_c)
                opt_hvac_kw = (HVAC_BASELINE_KW * 0.70) + (0.10 * thermal_delta)
                relays_hvac = True

            opt_aux_kw = VENTILATION_FAN_KW if is_occupied else (VENTILATION_FAN_KW * 0.3)
            optimized_total_kw = opt_light_kw + opt_hvac_kw + opt_aux_kw

            relays = {
                "floodlight_main": relays_light_main,
                "floodlight_aux": relays_light_aux,
                "hvac_compressor": relays_hvac,
                "exhaust_fans": is_occupied
            }

        power_saved_kw = max(0.0, baseline_total_kw - optimized_total_kw)
        savings_percentage = round((power_saved_kw / max(0.1, baseline_total_kw)) * 100, 1)

        return {
            "baseline_kw": round(baseline_total_kw, 2),
            "optimized_kw": round(optimized_total_kw, 2),
            "instant_power_saved_kw": round(power_saved_kw, 2),
            "savings_percentage": savings_percentage,
            "lux_dimmer_level_pct": lux_dimmer_level,
            "relays_state": relays,
            "joulesaver_active": joulesaver_enabled,
            "eco_mode": "ACTIVE_HARVESTING" if is_occupied else "STANDBY_LOW_POWER"
        }

    def update_cumulative_savings(self, delta_kwh: float):
        """
        Updates global telemetry ledger.
        """
        self.cumulative_kwh_saved += delta_kwh
        self.cumulative_co2_saved = self.cumulative_kwh_saved * CO2_KG_PER_KWH

    def get_ledger_summary(self) -> Dict[str, Any]:
        return {
            "total_kwh_saved": round(self.cumulative_kwh_saved, 2),
            "total_co2_kg_saved": round(self.cumulative_co2_saved, 2),
            "trees_equivalent": round(self.cumulative_co2_saved / 21.0, 1),
            "cost_inr_saved": round(self.cumulative_kwh_saved * 8.50, 2) # avg commercial tariff Rs 8.50/kWh
        }
