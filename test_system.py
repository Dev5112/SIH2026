"""
SportIQ-OS Automated Test Suite & Mathematical Verification
Validates Gini Equity, 4-Tier Safety State Transitions, JouleSaver Power Draw,
and Weather Ingress Reallocation.
"""

import sys
import io

# Ensure UTF-8 output on Windows consoles
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from datetime import datetime
from backend.fairness_engine import FairnessEngine
from backend.demand_forecaster import DemandForecaster
from backend.safety_engine import SafetyEngine
from backend.energy_engine import EnergyEngine
from backend.weather_engine import WeatherEngine
from backend.db import db

def run_all_tests():
    print("\n[+] Running SportIQ-OS Automated Verification Suite...\n")
    tests_passed = 0
    total_tests = 5

    # 1. Test Gini Fairness Scoring & Anti-Monopoly
    print("[1/5] Testing Gini Fairness & Anti-Monopoly Rules...")
    fe = FairnessEngine()
    
    # Test PwD Priority
    pwd_user = db.get_user("usr_arjun_pwd")
    slot = db.slots["slt_crt_badminton_1_18"]
    res_pwd = fe.evaluate_booking_request(pwd_user, slot)
    assert res_pwd["allowed"] is True
    assert res_pwd["psi_score"] > 0.70, f"Expected high Psi for PwD, got {res_pwd['psi_score']}"

    # Test Monopolizer Cooldown
    power_user = db.get_user("usr_vikram_power") # 2 peak bookings already this week
    res_power = fe.evaluate_booking_request(power_user, slot)
    assert res_power["allowed"] is False
    assert res_power["status"] == "REJECTED_COOLDOWN"
    print("  [PASS] Gini Fairness & Anti-Monopoly Cooldown Verified!")
    tests_passed += 1

    # 2. Test Demand Forecaster
    print("[2/5] Testing LightGBM Demand Forecaster...")
    df = DemandForecaster()
    forecast = df.predict_hourly_demand(datetime(2026, 8, 23, 19, 0))
    assert forecast["is_prime_time"] is True
    assert forecast["demand_percentage"] > 70.0
    
    no_show = df.predict_no_show_risk(user_reliability_score=0.4, lead_time_hours=48, rain_probability=0.8, is_prime_time=True, deposit_paid=False)
    assert no_show["no_show_percentage"] > 50.0
    print("  [PASS] Demand & No-Show Models Verified!")
    tests_passed += 1

    # 3. Test 4-Tier Safety State Transitions
    print("[3/5] Testing 4-Tier Crowd Safety Index (CSI)...")
    se = SafetyEngine()
    fusion_low = se.fuse_headcount_sensors(15, 18, 22)
    csi_low = se.compute_crowd_safety_index(fusion_low["fused_headcount"], max_safe_capacity=80)
    assert csi_low["tier"] == "TIER_1_GREEN"
    assert csi_low["soft_lock_active"] is False

    fusion_high = se.fuse_headcount_sensors(75, 78, 85)
    csi_high = se.compute_crowd_safety_index(fusion_high["fused_headcount"], max_safe_capacity=80)
    assert csi_high["tier"] in ["TIER_3_ORANGE", "TIER_4_RED"]
    assert csi_high["soft_lock_active"] is True
    print("  [PASS] Bayesian Sensor Fusion & 4-Tier CSI Transitions Verified!")
    tests_passed += 1

    # 4. Test JouleSaver Energy Curtailment
    print("[4/5] Testing JouleSaver Power Physics & Dimmer Logic...")
    ee = EnergyEngine()
    draw_active = ee.calculate_court_power_draw(is_booked=True, is_occupied=True, ambient_lux=100)
    draw_empty = ee.calculate_court_power_draw(is_booked=True, is_occupied=False, ambient_lux=100)
    
    assert draw_empty["optimized_kw"] < draw_active["optimized_kw"]
    assert draw_empty["lux_dimmer_level_pct"] == 15 # 15% Standby Lux
    assert draw_empty["savings_percentage"] > 30.0
    print("  [PASS] JouleSaver Micro-Zone Dimmer & Relay Logic Verified!")
    tests_passed += 1

    # 5. Test Weather Radar Ingress & Reallocation
    print("[5/5] Testing Weather Hazard & Auto-Reroute Engine...")
    we = WeatherEngine()
    safe_eval = we.evaluate_court_safety("OUTDOOR_TURF")
    assert safe_eval["is_safe"] is True

    # Simulate Storm
    we.update_weather_state(storm_mode=True)
    storm_eval = we.evaluate_court_safety("OUTDOOR_TURF")
    assert storm_eval["is_safe"] is False
    assert storm_eval["reroute_required"] is True
    print("  [PASS] Weather Doppler Radar & Auto-Reroute Verified!")
    tests_passed += 1

    print("\n" + "=" * 60)
    print(f"  ALL {tests_passed}/{total_tests} CORE SYSTEM TESTS PASSED SUCCESSFULLY!")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    run_all_tests()
