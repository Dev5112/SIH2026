"""
SportIQ-OS Reactive Database & In-Memory State Manager
Provides realistic pre-seeded models, users, courts, slots,
and transactional state updates for the live SIH demonstration.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional

class DatabaseManager:
    def __init__(self):
        self.users: Dict[str, Dict[str, Any]] = {}
        self.facilities: Dict[str, Dict[str, Any]] = {}
        self.courts: Dict[str, Dict[str, Any]] = {}
        self.slots: Dict[str, Dict[str, Any]] = {}
        self.bookings: Dict[str, Dict[str, Any]] = {}
        self.audit_ledger: List[Dict[str, Any]] = []
        self.alerts: List[Dict[str, Any]] = []
        self.seed_initial_data()

    def seed_initial_data(self):
        # 1. Seed Personas
        seed_users = [
            {
                "id": "usr_rahul_student",
                "name": "Rahul Sharma",
                "email": "rahul.student@univ.edu.in",
                "role": "PLAYER",
                "dei_group": "STUDENT",
                "dei_verified": True,
                "reliability_score": 0.95,
                "peak_bookings_this_week": 0,
                "consecutive_days_booked": 0,
                "avatar": "👨‍🎓"
            },
            {
                "id": "usr_priya_women",
                "name": "Priya Nair",
                "email": "priya.nair@techcorp.com",
                "role": "PLAYER",
                "dei_group": "WOMEN",
                "dei_verified": True,
                "reliability_score": 1.00,
                "peak_bookings_this_week": 1,
                "consecutive_days_booked": 1,
                "avatar": "👩‍💼"
            },
            {
                "id": "usr_arjun_pwd",
                "name": "Arjun Rao (Para-Athlete)",
                "email": "arjun.para@sportsindia.org",
                "role": "PLAYER",
                "dei_group": "PWD",
                "dei_verified": True,
                "reliability_score": 1.00,
                "peak_bookings_this_week": 0,
                "consecutive_days_booked": 0,
                "avatar": "♿"
            },
            {
                "id": "usr_vikram_power",
                "name": "Vikram Bot/Hoarder",
                "email": "vikram.club@leaguemanager.in",
                "role": "PLAYER",
                "dei_group": "GENERAL",
                "dei_verified": False,
                "reliability_score": 0.65,
                "peak_bookings_this_week": 2, # Reached maximum allowed cap!
                "consecutive_days_booked": 4, # Monopolizer penalty!
                "avatar": "🤖"
            },
            {
                "id": "usr_admin_kavita",
                "name": "Kavita Deshmukh",
                "email": "kavita.admin@sportsauthority.gov.in",
                "role": "FACILITY_ADMIN",
                "dei_group": "GENERAL",
                "dei_verified": True,
                "reliability_score": 1.00,
                "peak_bookings_this_week": 0,
                "consecutive_days_booked": 0,
                "avatar": "🏛️"
            }
        ]
        for u in seed_users:
            self.users[u["id"]] = u

        # 2. Seed Facilities
        fac_id = "fac_kanteerava_hub"
        self.facilities[fac_id] = {
            "id": fac_id,
            "name": "Central Municipal Sports Arena",
            "city": "Bengaluru",
            "zone": "Central Ward 4",
            "max_safe_capacity": 80,
            "current_headcount": 28,
            "target_lux": 400,
            "is_indoor": False
        }

        # 3. Seed Courts
        courts_data = [
            {"id": "crt_badminton_1", "name": "Indoor Badminton Court #1", "sport": "BADMINTON", "surface": "Synthetic Wood", "is_indoor": True, "pwd_accessible": True, "lux_target": 450},
            {"id": "crt_badminton_2", "name": "Indoor Badminton Court #2 (DEI Safe-Zone)", "sport": "BADMINTON", "surface": "Synthetic Wood", "is_indoor": True, "pwd_accessible": True, "lux_target": 450},
            {"id": "crt_turf_football", "name": "Outdoor FIFA AstroTurf 7v7", "sport": "FOOTBALL", "surface": "Artificial Turf", "is_indoor": False, "pwd_accessible": False, "lux_target": 350},
            {"id": "crt_clay_tennis", "name": "Clay Tennis Court #1", "sport": "TENNIS", "surface": "Red Clay", "is_indoor": False, "pwd_accessible": False, "lux_target": 400},
            {"id": "crt_swimming_pool", "name": "Olympic Heated Aquatic Arena", "sport": "SWIMMING", "surface": "Tiled 50m", "is_indoor": True, "pwd_accessible": True, "lux_target": 300},
        ]
        for c in courts_data:
            c["facility_id"] = fac_id
            c["is_active"] = True
            self.courts[c["id"]] = c

        # 4. Seed Time Slots for Today
        now = datetime.now(timezone.utc)
        today_date = now.date()

        hours_schedule = [
            (6, 7, False, False, 150.0),   # 06:00 - Early Morning Off-Peak
            (7, 8, True, True, 250.0),    # 07:00 - Morning Peak (DEI Reserved)
            (11, 12, False, False, 100.0), # 11:00 - Student Mid-Day Subsidized
            (16, 17, False, False, 150.0), # 16:00 - Afternoon Open
            (18, 19, True, True, 300.0),   # 18:00 - Prime Evening Safe-Hour
            (19, 20, True, False, 350.0),  # 19:00 - Prime Evening General
            (20, 21, True, False, 350.0),  # 20:00 - Prime Evening General
        ]

        slot_idx = 1
        for court_id, court in self.courts.items():
            for start_h, end_h, is_prime, is_dei, price in hours_schedule:
                s_id = f"slt_{court_id}_{start_h}"
                start_dt = datetime(today_date.year, today_date.month, today_date.day, start_h, 0, 0, tzinfo=timezone.utc)
                end_dt = datetime(today_date.year, today_date.month, today_date.day, end_h, 0, 0, tzinfo=timezone.utc)

                self.slots[s_id] = {
                    "id": s_id,
                    "court_id": court_id,
                    "court_name": court["name"],
                    "sport": court["sport"],
                    "is_indoor": court["is_indoor"],
                    "pwd_accessible": court["pwd_accessible"],
                    "start_time": start_dt.isoformat(),
                    "end_time": end_dt.isoformat(),
                    "time_label": f"{start_h:02d}:00 - {end_h:02d}:00",
                    "is_prime_time": is_prime,
                    "is_dei_reserved": is_dei,
                    "base_price": price,
                    "status": "AVAILABLE" # AVAILABLE, BOOKED, LOCKED
                }
                slot_idx += 1

        # Seed pre-existing bookings for audit
        demo_bkg_id = "bkg_demo_priya_18"
        target_slot = self.slots.get("slt_crt_badminton_2_18")
        if target_slot:
            target_slot["status"] = "BOOKED"
            self.bookings[demo_bkg_id] = {
                "id": demo_bkg_id,
                "slot_id": target_slot["id"],
                "user_id": "usr_priya_women",
                "user_name": "Priya Nair",
                "court_name": target_slot["court_name"],
                "sport": target_slot["sport"],
                "time_label": target_slot["time_label"],
                "dei_group": "WOMEN",
                "psi_score": 0.88,
                "qr_code": "SPORTIQ-PRIYA-1800-SECURE-PASS",
                "status": "CONFIRMED",
                "booked_at": (now - timedelta(hours=2)).isoformat()
            }

        # Seed Audit Log
        self.audit_ledger.append({
            "timestamp": (now - timedelta(hours=3)).isoformat(),
            "event": "DEI_SAFE_SLOT_RESERVED",
            "details": "Allocated Court #2 (18:00) to Women's League with Psi Score 0.88.",
            "gini_impact": "+0.04 Equity Gain"
        })
        self.audit_ledger.append({
            "timestamp": (now - timedelta(hours=1)).isoformat(),
            "event": "ANTI_MONOPOLY_COOLDOWN_ENFORCED",
            "details": "Restricted user 'Vikram Bot' from booking 3rd weekend prime slot. Slot returned to open pool.",
            "gini_impact": "+0.07 Equity Gain"
        })

    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        return self.users.get(user_id)

    def get_all_slots(self) -> List[Dict[str, Any]]:
        return list(self.slots.values())

    def get_all_bookings(self) -> List[Dict[str, Any]]:
        return list(self.bookings.values())

    def create_booking(self, user_id: str, slot_id: str, psi_score: float) -> Dict[str, Any]:
        user = self.users.get(user_id)
        slot = self.slots.get(slot_id)
        if not user or not slot:
            raise ValueError("User or slot not found")

        bkg_id = f"bkg_{uuid.uuid4().hex[:8]}"
        slot["status"] = "BOOKED"
        if slot["is_prime_time"]:
            user["peak_bookings_this_week"] = user.get("peak_bookings_this_week", 0) + 1

        booking_record = {
            "id": bkg_id,
            "slot_id": slot["id"],
            "user_id": user["id"],
            "user_name": user["name"],
            "court_name": slot["court_name"],
            "sport": slot["sport"],
            "time_label": slot["time_label"],
            "dei_group": user.get("dei_group", "GENERAL"),
            "psi_score": psi_score,
            "qr_code": f"SPORTIQ-{user['name'][:4].upper()}-{slot['id'][-4:]}-{uuid.uuid4().hex[:6].upper()}",
            "status": "CONFIRMED",
            "booked_at": datetime.now(timezone.utc).isoformat()
        }
        self.bookings[bkg_id] = booking_record

        # Append to audit ledger
        self.audit_ledger.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "SLOT_ALLOCATED_CONFIRMED",
            "details": f"Allocated {slot['court_name']} ({slot['time_label']}) to {user['name']} [{user['dei_group']}]. Psi Score: {psi_score}.",
            "gini_impact": "+0.03 Equity Gain"
        })

        return booking_record

    def get_demographic_stats(self) -> Dict[str, int]:
        counts = {"STUDENT": 0, "WOMEN": 0, "PWD": 0, "SENIOR": 0, "GENERAL": 0}
        for b in self.bookings.values():
            grp = b.get("dei_group", "GENERAL")
            if grp in counts:
                counts[grp] += 1
            else:
                counts["GENERAL"] += 1
        return counts

# Global singleton database instance
db = DatabaseManager()
