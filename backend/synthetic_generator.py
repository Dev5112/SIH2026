"""
SportIQ-OS Synthetic Data & Historical Telemetry Generator
Generates realistic multi-week data for municipal audits,
energy consumption comparisons, and machine learning model validation.
"""

import math
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

def generate_historical_telemetry_dataset(days: int = 60) -> List[Dict[str, Any]]:
    dataset = []
    start_time = datetime.now() - timedelta(days=days)
    
    for d in range(days):
        current_date = start_time + timedelta(days=d)
        is_weekend = 1 if current_date.weekday() >= 5 else 0
        
        for h in range(6, 23): # Operational hours: 6 AM to 10 PM
            step_time = current_date.replace(hour=h, minute=0, second=0, microsecond=0)
            
            # Base diurnal curve
            morning_peak = math.exp(-((h - 7.0) ** 2) / 4.0)
            evening_peak = math.exp(-((h - 19.0) ** 2) / 5.5)
            utilization = 0.15 + (0.50 * morning_peak) + (0.78 * evening_peak)
            if is_weekend:
                utilization = min(1.0, utilization * 1.30)
                
            # Synthetic headcounts
            max_cap = 80
            headcount = int(utilization * max_cap + random.randint(-4, 4))
            headcount = max(2, min(max_cap, headcount))
            
            # Ambient weather
            temp = 24.0 + 8.0 * math.sin((h - 8) / 3.8) + random.uniform(-1.0, 1.0)
            rain_prob = 0.85 if (d % 9 == 0 and h >= 16) else (0.05 if random.random() > 0.1 else 0.4)
            is_dark = 1 if (h < 7 or h >= 18) else 0
            
            # Power draw comparison (Baseline dumb timer vs. JouleSaver AI)
            base_kw = (14.5 * is_dark) + (9.2 if temp > 30 else 5.0) + (headcount * 0.05)
            opt_kw = (base_kw * 0.68) if headcount < 25 else (base_kw * 0.84)
            
            kwh_saved = max(0.0, base_kw - opt_kw)
            
            dataset.append({
                "timestamp": step_time.isoformat(),
                "day_index": d,
                "hour": h,
                "is_weekend": is_weekend,
                "temperature_c": round(temp, 1),
                "rain_probability": round(rain_prob, 2),
                "headcount": headcount,
                "capacity_utilization_pct": round((headcount / max_cap) * 100, 1),
                "baseline_kw": round(base_kw, 2),
                "optimized_kw": round(opt_kw, 2),
                "kwh_saved": round(kwh_saved, 2),
                "co2_saved_kg": round(kwh_saved * 0.82, 2)
            })
            
    return dataset

if __name__ == "__main__":
    data = generate_historical_telemetry_dataset(7)
    print(f"Generated {len(data)} telemetry records. Sample:", data[0])
