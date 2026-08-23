"""
SportIQ-OS Master FastAPI Server & Microservice Gateway
Unified intelligence layer for Community Sports Facility Utilization,
Safety & Overcrowding Detection, Gini Fair Allocation, and JouleSaver Energy Optimization.
"""

import asyncio
import os
import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from backend.db import db
from backend.fairness_engine import FairnessEngine
from backend.demand_forecaster import DemandForecaster
from backend.safety_engine import SafetyEngine
from backend.energy_engine import EnergyEngine
from backend.weather_engine import WeatherEngine
from backend.synthetic_generator import generate_historical_telemetry_dataset

# Initialize Engines
fairness_engine = FairnessEngine()
demand_forecaster = DemandForecaster()
safety_engine = SafetyEngine()
energy_engine = EnergyEngine()
weather_engine = WeatherEngine()

app = FastAPI(
    title="SportIQ-OS Master Gateway",
    description="Decentralized Intelligence for Equitable Play, Smart Energy & Zero-Overcrowd Sports Infra",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active WebSocket connections
active_connections: List[WebSocket] = []

# --- Pydantic Request Models ---
class BookingRequest(BaseModel):
    user_id: str
    slot_id: str

class EvaluateRequest(BaseModel):
    user_id: str
    slot_id: str

class CrowdSimulationRequest(BaseModel):
    headcount_target: int
    surge_delta: Optional[int] = 0

class StormSimulationRequest(BaseModel):
    enable_storm: bool

class EnergyToggleRequest(BaseModel):
    enable_joulesaver: bool

# --- Live Telemetry State ---
live_telemetry_state = {
    "qr_headcount": 22,
    "cctv_headcount": 26,
    "wifi_headcount": 31,
    "joulesaver_enabled": True,
    "storm_mode": False
}

def get_current_system_telemetry() -> Dict[str, Any]:
    """
    Computes a synchronized snapshot of all 4 pillars.
    """
    # 1. Safety & Sensor Fusion
    fusion = safety_engine.fuse_headcount_sensors(
        live_telemetry_state["qr_headcount"],
        live_telemetry_state["cctv_headcount"],
        live_telemetry_state["wifi_headcount"]
    )
    csi_data = safety_engine.compute_crowd_safety_index(
        fused_headcount=fusion["fused_headcount"],
        max_safe_capacity=80,
        sport_type="BADMINTON"
    )
    vision_boxes = safety_engine.generate_simulated_vision_boxes(fusion["fused_headcount"])

    # 2. Weather
    weather_data = weather_engine.current_weather
    court_safety = weather_engine.evaluate_court_safety("OUTDOOR_TURF")

    # 3. Energy Draw
    is_occupied = bool(fusion["fused_headcount"] > 2)
    power_data = energy_engine.calculate_court_power_draw(
        is_booked=True,
        is_occupied=is_occupied,
        ambient_lux=180 if live_telemetry_state["storm_mode"] else 380,
        outdoor_temp_c=weather_data["temperature_c"],
        joulesaver_enabled=live_telemetry_state["joulesaver_enabled"]
    )
    energy_ledger = energy_engine.get_ledger_summary()

    # 4. Demographic Equity
    demographics = db.get_demographic_stats()
    gini_score = fairness_engine.calculate_gini_coefficient([
        demographics["STUDENT"],
        demographics["WOMEN"],
        demographics["PWD"],
        demographics["SENIOR"],
        demographics["GENERAL"]
    ])
    equity_index = round(1.0 - gini_score, 3) # 1.0 is perfectly equitable

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "safety": {
            "fusion": fusion,
            "csi": csi_data,
            "vision_boxes": vision_boxes
        },
        "weather": {
            "current": weather_data,
            "outdoor_turf_safe": court_safety["is_safe"],
            "hazard_description": court_safety["hazard_description"]
        },
        "energy": {
            "power": power_data,
            "ledger": energy_ledger
        },
        "equity": {
            "gini_coefficient": round(gini_score, 3),
            "equity_index": equity_index,
            "demographics": demographics
        }
    }

async def broadcast_telemetry():
    if not active_connections:
        return
    payload = get_current_system_telemetry()
    msg = json.dumps(payload)
    for ws in list(active_connections):
        try:
            await ws.send_text(msg)
        except Exception:
            if ws in active_connections:
                active_connections.remove(ws)

# --- REST Endpoints ---

@app.get("/api/status")
def get_system_status():
    return {
        "system_name": "SportIQ-OS",
        "status": "OPERATIONAL",
        "version": "2.0.0-PROD",
        "active_engines": ["FairnessEngine", "DemandForecaster", "SafetyEngine", "EnergyEngine", "WeatherEngine"],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/api/users")
def get_users():
    return list(db.users.values())

@app.get("/api/slots")
def get_slots():
    return db.get_all_slots()

@app.get("/api/bookings")
def get_bookings():
    return db.get_all_bookings()

@app.post("/api/slots/evaluate")
def evaluate_slot(req: EvaluateRequest):
    user = db.get_user(req.user_id)
    slot = db.slots.get(req.slot_id)
    if not user or not slot:
        raise HTTPException(status_code=404, detail="User or slot not found")

    consecutive = user.get("consecutive_days_booked", 0)
    evaluation = fairness_engine.evaluate_booking_request(user, slot, consecutive)
    return evaluation

@app.post("/api/slots/book")
async def book_slot(req: BookingRequest):
    user = db.get_user(req.user_id)
    slot = db.slots.get(req.slot_id)
    if not user or not slot:
        raise HTTPException(status_code=404, detail="User or slot not found")

    if slot.get("status") == "BOOKED":
        raise HTTPException(status_code=400, detail="Slot is already booked. Try another slot or join waitlist.")

    consecutive = user.get("consecutive_days_booked", 0)
    eval_res = fairness_engine.evaluate_booking_request(user, slot, consecutive)
    
    if not eval_res["allowed"]:
        return JSONResponse(status_code=403, content=eval_res)

    psi_score = eval_res["psi_score"]
    booking = db.create_booking(user["id"], slot["id"], psi_score)

    # Dynamic updates
    live_telemetry_state["qr_headcount"] += 2
    live_telemetry_state["cctv_headcount"] += 2
    energy_engine.update_cumulative_savings(2.4)

    await broadcast_telemetry()
    return {"status": "SUCCESS", "booking": booking, "evaluation": eval_res}

@app.get("/api/forecast")
def get_forecast():
    forecast = demand_forecaster.predict_7_day_forecast()
    return {"forecast": forecast}

@app.get("/api/telemetry/snapshot")
def get_snapshot():
    return get_current_system_telemetry()

@app.post("/api/safety/simulate_crowd")
async def simulate_crowd(req: CrowdSimulationRequest):
    live_telemetry_state["qr_headcount"] = int(req.headcount_target * 0.85)
    live_telemetry_state["cctv_headcount"] = req.headcount_target
    live_telemetry_state["wifi_headcount"] = int(req.headcount_target * 1.25)
    await broadcast_telemetry()
    return {"status": "UPDATED", "target_headcount": req.headcount_target}

@app.post("/api/weather/simulate_storm")
async def simulate_storm(req: StormSimulationRequest):
    live_telemetry_state["storm_mode"] = req.enable_storm
    weather_engine.update_weather_state(storm_mode=req.enable_storm)
    await broadcast_telemetry()
    return {"status": "UPDATED", "storm_mode": req.enable_storm}

@app.post("/api/energy/toggle")
async def toggle_energy(req: EnergyToggleRequest):
    live_telemetry_state["joulesaver_enabled"] = req.enable_joulesaver
    await broadcast_telemetry()
    return {"status": "UPDATED", "joulesaver_enabled": req.enable_joulesaver}

@app.post("/api/weather/reroute")
async def execute_reroute(booking_id: str):
    bkg = db.bookings.get(booking_id)
    if not bkg:
        # Pick any confirmed booking for demo
        all_b = db.get_all_bookings()
        if all_b:
            bkg = all_b[0]
        else:
            raise HTTPException(status_code=404, detail="No active booking found to reroute")

    # Find open indoor slot
    indoor_slots = [s for s in db.get_all_slots() if s["is_indoor"] and s["status"] == "AVAILABLE"]
    proposal = weather_engine.generate_indoor_migration_proposal(bkg, indoor_slots)
    
    if proposal["migration_possible"]:
        # Execute migration
        target_slot = db.slots.get(proposal["proposed_slot_id"])
        if target_slot:
            target_slot["status"] = "BOOKED"
            bkg["court_name"] = target_slot["court_name"]
            bkg["status"] = "REROUTED_INDOOR"
            db.audit_ledger.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "AUTONOMOUS_WEATHER_REROUTE",
                "details": f"Migrated match {bkg['id']} from Outdoor Turf to {target_slot['court_name']} due to thunderstorm alert.",
                "gini_impact": "Zero Player Disruption"
            })
            await broadcast_telemetry()
            return {"status": "SUCCESS", "proposal": proposal, "updated_booking": bkg}

    return proposal

@app.get("/api/audit/ledger")
def get_audit_ledger():
    demographics = db.get_demographic_stats()
    gini = fairness_engine.calculate_gini_coefficient(list(demographics.values()))
    
    # Generate 5-point Lorenz Curve for chart
    raw_vals = sorted(list(demographics.values()))
    tot = sum(raw_vals) or 1
    cum = 0
    lorenz_curve = [{"population_pct": 0, "allocation_pct": 0, "equality_line": 0}]
    for i, v in enumerate(raw_vals):
        cum += v
        pop_p = int(((i + 1) / len(raw_vals)) * 100)
        alloc_p = int((cum / tot) * 100)
        lorenz_curve.append({
            "population_pct": pop_p,
            "allocation_pct": alloc_p,
            "equality_line": pop_p
        })

    return {
        "gini_coefficient": round(gini, 3),
        "equity_score": round((1.0 - gini) * 100, 1),
        "demographics": demographics,
        "lorenz_curve": lorenz_curve,
        "audit_ledger": db.audit_ledger
    }

@app.get("/api/history/telemetry")
def get_history_telemetry():
    return generate_historical_telemetry_dataset(days=14)

# --- WebSocket for Real-Time Streaming ---
@app.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        # Send initial snapshot
        init_payload = get_current_system_telemetry()
        await websocket.send_text(json.dumps(init_payload))
        while True:
            # Heartbeat listener
            data = await websocket.receive_text()
            # If client sends command via WS
            try:
                cmd = json.loads(data)
                if cmd.get("action") == "REFRESH":
                    await websocket.send_text(json.dumps(get_current_system_telemetry()))
            except Exception:
                pass
    except WebSocketDisconnect:
        if websocket in active_connections:
            active_connections.remove(websocket)
    except Exception:
        if websocket in active_connections:
            active_connections.remove(websocket)

# Serve Static Files
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    def serve_frontend_root():
        return FileResponse(os.path.join(static_dir, "index.html"))
