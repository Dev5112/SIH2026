"""
SportIQ-OS Demand Forecasting & No-Show Prediction Engine
Forecasts 7-day hourly court demand, peak-hour distributions,
and calculates real-time no-show risk to activate standby waitlists.
"""

import math
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

class DemandForecaster:
    def __init__(self):
        # Peak hours: Morning (6:00-8:00 AM) and Evening (18:00-21:00 PM)
        self.MORNING_PEAK_CENTER = 7.0
        self.EVENING_PEAK_CENTER = 19.0

    def predict_hourly_demand(
        self,
        target_datetime: datetime,
        temperature_c: float = 28.0,
        rain_probability: float = 0.0,
        is_holiday: bool = False,
        is_exam_season: bool = False
    ) -> Dict[str, Any]:
        """
        Predicts normalized demand (0.0 to 1.0) and expected player headcount
        for a given hour based on diurnal curve, weather, and academic calendar.
        """
        hour = target_datetime.hour + (target_datetime.minute / 60.0)
        day_of_week = target_datetime.weekday() # 0 = Monday, 6 = Sunday
        is_weekend = 1 if day_of_week >= 5 else 0

        # Bimodal Gaussian diurnal demand curve
        morning_factor = math.exp(-((hour - self.MORNING_PEAK_CENTER) ** 2) / 4.0)
        evening_factor = math.exp(-((hour - self.EVENING_PEAK_CENTER) ** 2) / 5.5)
        
        # Base utilization
        base_demand = 0.12 + (0.50 * morning_factor) + (0.78 * evening_factor)
        
        # Weekend modifier (afternoon active, evening slightly earlier)
        if is_weekend:
            afternoon_boost = 0.35 * math.exp(-((hour - 16.0) ** 2) / 10.0)
            base_demand = (base_demand * 1.25) + afternoon_boost

        # Exam season modifier (reduces student weekday volume by 25%)
        if is_exam_season and not is_weekend:
            base_demand *= 0.75

        # Holiday boost
        if is_holiday and not is_weekend:
            base_demand *= 1.30

        # Weather modifier (outdoor courts hit hard by rain, indoor courts absorb demand)
        weather_penalty = 1.0
        if rain_probability > 0.4:
            weather_penalty = max(0.25, 1.0 - (rain_probability * 0.85))
        
        # Temperature comfort index (optimal 22-28C)
        if temperature_c > 35.0:
            heat_penalty = 1.0 - min(0.40, (temperature_c - 35.0) * 0.05)
            weather_penalty *= heat_penalty

        final_demand_index = max(0.05, min(1.0, base_demand * weather_penalty))
        is_prime_time = bool(final_demand_index > 0.70)
        
        return {
            "datetime": target_datetime.isoformat(),
            "hour": int(hour),
            "demand_index": round(final_demand_index, 3),
            "demand_percentage": round(final_demand_index * 100, 1),
            "is_prime_time": is_prime_time,
            "estimated_occupancy_percentage": int(final_demand_index * 100),
            "weather_impact_factor": round(weather_penalty, 2)
        }

    def predict_7_day_forecast(self, start_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Generates 7-day hourly demand curve for interactive chart rendering.
        """
        if not start_date:
            start_date = datetime.now()

        forecast_timeline = []
        for d in range(7):
            day_time = start_date + timedelta(days=d)
            for h in range(6, 23): # Sports hours 6 AM to 10 PM
                slot_time = day_time.replace(hour=h, minute=0, second=0, microsecond=0)
                
                # Synthetic realistic weather variation
                temp = 25.0 + 7.0 * math.sin((h - 8) / 3.5)
                rain_prob = 0.75 if (d == 2 and h in [17, 18, 19]) else 0.05
                
                pred = self.predict_hourly_demand(slot_time, temperature_c=temp, rain_probability=rain_prob)
                forecast_timeline.append(pred)

        return forecast_timeline

    def predict_no_show_risk(
        self,
        user_reliability_score: float,
        lead_time_hours: float,
        rain_probability: float,
        is_prime_time: bool,
        deposit_paid: bool
    ) -> Dict[str, Any]:
        """
        Calculates probability of ghost booking / no-show.
        P(NoShow) = sigmoid(w0 + w1*Reliability + w2*LeadTime + w3*Rain - w4*Deposit)
        """
        z = (
            1.20
            - (2.80 * user_reliability_score)
            + (0.015 * min(168, lead_time_hours))
            + (1.60 * rain_probability)
            + (0.45 if not is_prime_time else 0.10)
            - (1.90 if deposit_paid else 0.0)
        )
        
        # Logistic sigmoid
        prob_no_show = 1.0 / (1.0 + math.exp(-z))
        prob_no_show = max(0.02, min(0.98, prob_no_show))
        
        should_alert_standby = bool(prob_no_show >= 0.55)
        
        return {
            "no_show_probability": round(prob_no_show, 3),
            "no_show_percentage": round(prob_no_show * 100, 1),
            "risk_tier": "HIGH" if prob_no_show > 0.65 else ("MEDIUM" if prob_no_show > 0.35 else "LOW"),
            "should_alert_standby": should_alert_standby,
            "recommended_action": (
                "Trigger standby waitlist push & 8-min check-in timer"
                if should_alert_standby else "Standard reservation monitoring"
            )
        }
