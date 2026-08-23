"""
SportIQ-OS Weather Intelligence & Autonomous Re-Allocation Engine
Monitors meteorological hazard parameters, evaluates court surface safety,
and orchestrates automated 1-click indoor facility swaps during weather shocks.
"""

from typing import Dict, List, Any, Optional

SPORT_WEATHER_LIMITS = {
    "OUTDOOR_TURF": {"max_rain_mm": 3.0, "max_temp_c": 40.0, "hazard": "Heavy Precipitation / Waterlogging"},
    "CLAY_TENNIS": {"max_rain_mm": 0.8, "max_temp_c": 38.0, "hazard": "Surface Mudding & Line Slippage"},
    "OUTDOOR_BASKETBALL": {"max_rain_mm": 1.5, "max_temp_c": 39.0, "hazard": "Surface Friction Hazard"},
    "INDOOR_BADMINTON": {"max_rain_mm": 999.0, "max_temp_c": 45.0, "hazard": "None (All-Weather Indoor)"},
    "INDOOR_SQUASH": {"max_rain_mm": 999.0, "max_temp_c": 45.0, "hazard": "None (All-Weather Indoor)"}
}

class WeatherEngine:
    def __init__(self):
        # Current weather state
        self.current_weather = {
            "temperature_c": 28.5,
            "humidity_pct": 62,
            "rain_probability": 0.10,
            "precipitation_rate_mm": 0.0,
            "wind_speed_kmh": 12.0,
            "aqi": 58,
            "condition": "Partly Cloudy",
            "storm_mode_simulated": False
        }

    def update_weather_state(
        self,
        temperature_c: Optional[float] = None,
        rain_probability: Optional[float] = None,
        precipitation_rate_mm: Optional[float] = None,
        condition: Optional[str] = None,
        storm_mode: Optional[bool] = None
    ) -> Dict[str, Any]:
        """
        Updates current weather telemetry (from live API or demo trigger).
        """
        if temperature_c is not None:
            self.current_weather["temperature_c"] = temperature_c
        if rain_probability is not None:
            self.current_weather["rain_probability"] = rain_probability
        if precipitation_rate_mm is not None:
            self.current_weather["precipitation_rate_mm"] = precipitation_rate_mm
        if condition is not None:
            self.current_weather["condition"] = condition
        if storm_mode is not None:
            self.current_weather["storm_mode_simulated"] = storm_mode
            if storm_mode:
                self.current_weather["rain_probability"] = 0.88
                self.current_weather["precipitation_rate_mm"] = 6.4
                self.current_weather["condition"] = "Monsoon Downpour & Storm Surge"
            else:
                self.current_weather["rain_probability"] = 0.10
                self.current_weather["precipitation_rate_mm"] = 0.0
                self.current_weather["condition"] = "Clear & Mild"

        return self.current_weather

    def evaluate_court_safety(self, court_type: str) -> Dict[str, Any]:
        """
        Evaluates whether an outdoor court is playable under current weather conditions.
        """
        limits = SPORT_WEATHER_LIMITS.get(court_type.upper(), SPORT_WEATHER_LIMITS["OUTDOOR_TURF"])
        current_rain = self.current_weather["precipitation_rate_mm"]
        current_temp = self.current_weather["temperature_c"]
        rain_prob = self.current_weather["rain_probability"]

        is_unsafe = bool(current_rain > limits["max_rain_mm"] or rain_prob >= 0.70 or current_temp > limits["max_temp_c"])

        return {
            "court_type": court_type,
            "is_safe": not is_unsafe,
            "hazard_detected": is_unsafe,
            "hazard_description": limits["hazard"] if is_unsafe else "Optimal Play Conditions",
            "current_rain_mm": current_rain,
            "rain_probability": round(rain_prob * 100, 1),
            "reroute_required": is_unsafe
        }

    def generate_indoor_migration_proposal(
        self,
        original_booking: Dict[str, Any],
        available_indoor_slots: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generates 1-click alternative court migration proposal when an outdoor court is compromised.
        """
        if not available_indoor_slots:
            return {
                "migration_possible": False,
                "action": "AUTO_REFUND_CREDIT",
                "message": "No indoor courts currently vacant. 100% wallet credit refund issued automatically with priority next-day booking."
            }

        target_slot = available_indoor_slots[0]
        return {
            "migration_possible": True,
            "action": "AUTO_REROUTE_PROPOSAL",
            "original_court": original_booking.get("court_name", "Outdoor Turf Field A"),
            "proposed_court": target_slot.get("court_name", "Indoor Multi-Hall Court #2"),
            "proposed_slot_id": target_slot.get("id"),
            "reason": "Severe rain probability (88%) detected via Doppler Radar. Surface safety compromised.",
            "one_tap_token": f"REROUTE_TOKEN_{original_booking.get('id', 'BKG101')[:6]}"
        }
