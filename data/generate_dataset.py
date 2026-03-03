"""
Generate a 30-task enriched EPC project CSV for Aura-Sync EPC.

Requirements met:
  - 24 columns (full enriched schema)
  - 3+ equipment conflicts (shared equipment across overlapping tasks)
  - 2+ worker overallocations (workers_required > workers_available)
  - 4+ weather-sensitive outdoor tasks
  - 2+ blocked tasks
  - Realistic financials (cost 5–40L, penalty 0.3–2.0L/day)
  - All 4 phases (Civil, MEP, Electrical, Commissioning)
  - All 3 zones (Zone-A, Zone-B, Zone-C)
"""

import csv
import os
from pathlib import Path

TASKS = [
    # ── CIVIL PHASE ──────────────────────────────────────────────────────────────
    {
        "task_id": "T01", "task_name": "Site Mobilization & Fencing",
        "phase": "Civil", "zone": "Zone-A",
        "start_date": "2026-03-10", "end_date": "2026-03-16", "planned_duration_days": 6,
        "skill_required": "General Labor", "team_name": "Team Alpha",
        "workers_required": 10, "workers_available": 10,
        "equipment_type": "Excavator", "equipment_units_required": 1, "equipment_units_available": 1,
        "equipment_shared_with_task": "",
        "predecessors": "", "successors": "T02,T03",
        "priority": "High", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 8.5, "penalty_per_day_lakhs": 0.5,
        "progress_percent": 100, "task_status": "Completed",
        "notes": "Site cleared and fencing installed"
    },
    {
        "task_id": "T02", "task_name": "Topographic Survey & Soil Testing",
        "phase": "Civil", "zone": "Zone-A",
        "start_date": "2026-03-14", "end_date": "2026-03-18", "planned_duration_days": 4,
        "skill_required": "Surveying", "team_name": "Team Bravo",
        "workers_required": 5, "workers_available": 5,
        "equipment_type": "Survey Equipment", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T01", "successors": "T04",
        "priority": "Medium", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 5.2, "penalty_per_day_lakhs": 0.3,
        "progress_percent": 80, "task_status": "In Progress",
        "notes": "Zone-A survey complete, Zone-B pending"
    },
    {
        "task_id": "T03", "task_name": "Excavation for Main Plant",
        "phase": "Civil", "zone": "Zone-A",
        "start_date": "2026-03-15", "end_date": "2026-03-27", "planned_duration_days": 12,
        "skill_required": "Civil Engineering", "team_name": "Team Alpha",
        "workers_required": 20, "workers_available": 14,  # OVERALLOCATED
        "equipment_type": "Excavator", "equipment_units_required": 3, "equipment_units_available": 2,
        "equipment_shared_with_task": "T06",  # EQUIPMENT CONFLICT
        "predecessors": "T01", "successors": "T04,T05",
        "priority": "Critical", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 22.0, "penalty_per_day_lakhs": 1.5,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Heavy earthwork — monsoon risk"
    },
    {
        "task_id": "T04", "task_name": "Foundation Piling - Zone A",
        "phase": "Civil", "zone": "Zone-A",
        "start_date": "2026-03-25", "end_date": "2026-04-06", "planned_duration_days": 12,
        "skill_required": "Civil Engineering", "team_name": "Team Alpha",
        "workers_required": 14, "workers_available": 8,  # OVERALLOCATED
        "equipment_type": "Crane", "equipment_units_required": 2, "equipment_units_available": 1,
        "equipment_shared_with_task": "T06",  # EQUIPMENT CONFLICT
        "predecessors": "T02,T03", "successors": "T07",
        "priority": "Critical", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 18.5, "penalty_per_day_lakhs": 1.2,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Awaiting excavation sign-off"
    },
    {
        "task_id": "T05", "task_name": "Foundation Piling - Zone B",
        "phase": "Civil", "zone": "Zone-B",
        "start_date": "2026-03-28", "end_date": "2026-04-10", "planned_duration_days": 13,
        "skill_required": "Civil Engineering", "team_name": "Team Charlie",
        "workers_required": 14, "workers_available": 12,
        "equipment_type": "Crane", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T03", "successors": "T08",
        "priority": "High", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 19.0, "penalty_per_day_lakhs": 1.2,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T06", "task_name": "Rebar Fabrication & Procurement",
        "phase": "Civil", "zone": "Zone-A",
        "start_date": "2026-03-18", "end_date": "2026-03-30", "planned_duration_days": 12,
        "skill_required": "Welding", "team_name": "Team Delta",
        "workers_required": 8, "workers_available": 8,
        "equipment_type": "Crane", "equipment_units_required": 1, "equipment_units_available": 1,
        "equipment_shared_with_task": "T04",  # EQUIPMENT CONFLICT
        "predecessors": "T01", "successors": "T07",
        "priority": "Medium", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 12.0, "penalty_per_day_lakhs": 0.6,
        "progress_percent": 30, "task_status": "In Progress",
        "notes": "Steel delivery delayed by 2 days"
    },
    {
        "task_id": "T07", "task_name": "Rebar Placement - Foundation",
        "phase": "Civil", "zone": "Zone-A",
        "start_date": "2026-04-02", "end_date": "2026-04-14", "planned_duration_days": 12,
        "skill_required": "Civil Engineering", "team_name": "Team Alpha",
        "workers_required": 15, "workers_available": 15,
        "equipment_type": "Crane", "equipment_units_required": 1, "equipment_units_available": 1,
        "equipment_shared_with_task": "",
        "predecessors": "T04,T06", "successors": "T09",
        "priority": "High", "weather_sensitive": False, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 14.0, "penalty_per_day_lakhs": 0.8,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T08", "task_name": "Concreting - Main Slab Zone B",
        "phase": "Civil", "zone": "Zone-B",
        "start_date": "2026-04-08", "end_date": "2026-04-15", "planned_duration_days": 7,
        "skill_required": "Civil Engineering", "team_name": "Team Charlie",
        "workers_required": 25, "workers_available": 20,
        "equipment_type": "Concrete Pump", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T05", "successors": "T10",
        "priority": "High", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 28.0, "penalty_per_day_lakhs": 1.8,
        "progress_percent": 0, "task_status": "Blocked",
        "notes": "Awaiting Zone-B piling completion and material delivery"
    },
    # ── MEP PHASE ────────────────────────────────────────────────────────────────
    {
        "task_id": "T09", "task_name": "Structural Steel Erection",
        "phase": "MEP", "zone": "Zone-A",
        "start_date": "2026-04-10", "end_date": "2026-04-24", "planned_duration_days": 14,
        "skill_required": "Welding", "team_name": "Team Delta",
        "workers_required": 18, "workers_available": 12,  # OVERALLOCATED
        "equipment_type": "Crane", "equipment_units_required": 2, "equipment_units_available": 1,
        "equipment_shared_with_task": "T11",  # EQUIPMENT CONFLICT
        "predecessors": "T07", "successors": "T12,T13",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 35.0, "penalty_per_day_lakhs": 2.0,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Steel procurement confirmed"
    },
    {
        "task_id": "T10", "task_name": "Curing & Waterproofing - Zone B",
        "phase": "MEP", "zone": "Zone-B",
        "start_date": "2026-04-14", "end_date": "2026-04-22", "planned_duration_days": 8,
        "skill_required": "Civil Engineering", "team_name": "Team Charlie",
        "workers_required": 6, "workers_available": 6,
        "equipment_type": "Scaffolding", "equipment_units_required": 4, "equipment_units_available": 4,
        "equipment_shared_with_task": "",
        "predecessors": "T08", "successors": "T14",
        "priority": "Medium", "weather_sensitive": False, "indoor_outdoor": "Both",
        "cost_estimate_lakhs": 7.5, "penalty_per_day_lakhs": 0.4,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T11", "task_name": "Roof Truss Assembly",
        "phase": "MEP", "zone": "Zone-A",
        "start_date": "2026-04-15", "end_date": "2026-04-28", "planned_duration_days": 13,
        "skill_required": "Welding", "team_name": "Team Delta",
        "workers_required": 12, "workers_available": 10,
        "equipment_type": "Crane", "equipment_units_required": 1, "equipment_units_available": 1,
        "equipment_shared_with_task": "T09",  # EQUIPMENT CONFLICT
        "predecessors": "T09", "successors": "T15",
        "priority": "High", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 16.0, "penalty_per_day_lakhs": 0.9,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T12", "task_name": "HVAC Ductwork Fabrication",
        "phase": "MEP", "zone": "Zone-A",
        "start_date": "2026-04-18", "end_date": "2026-05-02", "planned_duration_days": 14,
        "skill_required": "HVAC", "team_name": "Team Echo",
        "workers_required": 10, "workers_available": 10,
        "equipment_type": "Welding Rig", "equipment_units_required": 3, "equipment_units_available": 3,
        "equipment_shared_with_task": "",
        "predecessors": "T09", "successors": "T16",
        "priority": "Medium", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 11.0, "penalty_per_day_lakhs": 0.5,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T13", "task_name": "Piping Layout - Process Area",
        "phase": "MEP", "zone": "Zone-C",
        "start_date": "2026-04-20", "end_date": "2026-05-08", "planned_duration_days": 18,
        "skill_required": "Welding", "team_name": "Team Delta",
        "workers_required": 16, "workers_available": 12,
        "equipment_type": "Welding Rig", "equipment_units_required": 4, "equipment_units_available": 3,
        "equipment_shared_with_task": "T17",  # EQUIPMENT CONFLICT
        "predecessors": "T09", "successors": "T17,T18",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Both",
        "cost_estimate_lakhs": 24.0, "penalty_per_day_lakhs": 1.4,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Long lead item — pipe spools on order"
    },
    {
        "task_id": "T14", "task_name": "Wall Cladding - North/South",
        "phase": "MEP", "zone": "Zone-B",
        "start_date": "2026-04-22", "end_date": "2026-05-04", "planned_duration_days": 12,
        "skill_required": "General Labor", "team_name": "Team Bravo",
        "workers_required": 10, "workers_available": 10,
        "equipment_type": "Scaffolding", "equipment_units_required": 6, "equipment_units_available": 5,
        "equipment_shared_with_task": "",
        "predecessors": "T10", "successors": "T19",
        "priority": "Medium", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 9.5, "penalty_per_day_lakhs": 0.5,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T15", "task_name": "Roofing & Sealing",
        "phase": "MEP", "zone": "Zone-A",
        "start_date": "2026-04-28", "end_date": "2026-05-08", "planned_duration_days": 10,
        "skill_required": "General Labor", "team_name": "Team Bravo",
        "workers_required": 12, "workers_available": 12,
        "equipment_type": "Scaffolding", "equipment_units_required": 4, "equipment_units_available": 4,
        "equipment_shared_with_task": "",
        "predecessors": "T11", "successors": "T20",
        "priority": "Medium", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 13.0, "penalty_per_day_lakhs": 0.7,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    # ── ELECTRICAL PHASE ─────────────────────────────────────────────────────────
    {
        "task_id": "T16", "task_name": "HVAC System Installation",
        "phase": "Electrical", "zone": "Zone-A",
        "start_date": "2026-05-02", "end_date": "2026-05-14", "planned_duration_days": 12,
        "skill_required": "HVAC", "team_name": "Team Echo",
        "workers_required": 12, "workers_available": 10,
        "equipment_type": "Welding Rig", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T12", "successors": "T22",
        "priority": "High", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 18.0, "penalty_per_day_lakhs": 1.0,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T17", "task_name": "Welding & Joint Testing",
        "phase": "Electrical", "zone": "Zone-C",
        "start_date": "2026-05-05", "end_date": "2026-05-18", "planned_duration_days": 13,
        "skill_required": "Welding", "team_name": "Team Delta",
        "workers_required": 20, "workers_available": 15,
        "equipment_type": "Welding Rig", "equipment_units_required": 5, "equipment_units_available": 3,
        "equipment_shared_with_task": "T13",  # EQUIPMENT CONFLICT
        "predecessors": "T13", "successors": "T21",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 15.0, "penalty_per_day_lakhs": 1.1,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "NDT testing required post-welding"
    },
    {
        "task_id": "T18", "task_name": "Valve & Fitting Assembly",
        "phase": "Electrical", "zone": "Zone-C",
        "start_date": "2026-05-06", "end_date": "2026-05-15", "planned_duration_days": 9,
        "skill_required": "Welding", "team_name": "Team Foxtrot",
        "workers_required": 8, "workers_available": 8,
        "equipment_type": "Hand Tools", "equipment_units_required": 8, "equipment_units_available": 8,
        "equipment_shared_with_task": "",
        "predecessors": "T13", "successors": "T21",
        "priority": "Medium", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 6.5, "penalty_per_day_lakhs": 0.4,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T19", "task_name": "Main Substation Equipment",
        "phase": "Electrical", "zone": "Zone-B",
        "start_date": "2026-05-04", "end_date": "2026-05-16", "planned_duration_days": 12,
        "skill_required": "Electrical", "team_name": "Team Golf",
        "workers_required": 15, "workers_available": 15,
        "equipment_type": "Crane", "equipment_units_required": 1, "equipment_units_available": 1,
        "equipment_shared_with_task": "",
        "predecessors": "T14", "successors": "T23",
        "priority": "High", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 32.0, "penalty_per_day_lakhs": 1.8,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Transformer delivery confirmed for May 4"
    },
    {
        "task_id": "T20", "task_name": "Cable Trenching & Laying",
        "phase": "Electrical", "zone": "Zone-A",
        "start_date": "2026-05-08", "end_date": "2026-05-22", "planned_duration_days": 14,
        "skill_required": "Electrical", "team_name": "Team Golf",
        "workers_required": 18, "workers_available": 14,
        "equipment_type": "Excavator", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T15", "successors": "T23",
        "priority": "High", "weather_sensitive": True, "indoor_outdoor": "Outdoor",
        "cost_estimate_lakhs": 14.5, "penalty_per_day_lakhs": 0.8,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T21", "task_name": "Hydrostatic Pressure Testing",
        "phase": "Electrical", "zone": "Zone-C",
        "start_date": "2026-05-16", "end_date": "2026-05-22", "planned_duration_days": 6,
        "skill_required": "Welding", "team_name": "Team Foxtrot",
        "workers_required": 10, "workers_available": 10,
        "equipment_type": "Pressure Testing Kit", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T17,T18", "successors": "T25",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 5.0, "penalty_per_day_lakhs": 0.8,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Safety-critical — requires 3rd-party inspection"
    },
    {
        "task_id": "T22", "task_name": "Fire Alarm & Detection System",
        "phase": "Electrical", "zone": "Zone-A",
        "start_date": "2026-05-12", "end_date": "2026-05-22", "planned_duration_days": 10,
        "skill_required": "Electrical", "team_name": "Team Golf",
        "workers_required": 8, "workers_available": 8,
        "equipment_type": "Hand Tools", "equipment_units_required": 8, "equipment_units_available": 8,
        "equipment_shared_with_task": "",
        "predecessors": "T16", "successors": "T26",
        "priority": "High", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 10.0, "penalty_per_day_lakhs": 0.6,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T23", "task_name": "Power Cable Laying & Termination",
        "phase": "Electrical", "zone": "Zone-B",
        "start_date": "2026-05-18", "end_date": "2026-05-30", "planned_duration_days": 12,
        "skill_required": "Electrical", "team_name": "Team Golf",
        "workers_required": 22, "workers_available": 15,  # OVERALLOCATED
        "equipment_type": "Cable Drum Trailer", "equipment_units_required": 3, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T19,T20", "successors": "T26",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Both",
        "cost_estimate_lakhs": 20.0, "penalty_per_day_lakhs": 1.3,
        "progress_percent": 0, "task_status": "Blocked",
        "notes": "Waiting for substation commissioning and cable trench readiness"
    },
    # ── COMMISSIONING PHASE ──────────────────────────────────────────────────────
    {
        "task_id": "T24", "task_name": "Insulation & Painting",
        "phase": "Commissioning", "zone": "Zone-C",
        "start_date": "2026-05-20", "end_date": "2026-06-02", "planned_duration_days": 13,
        "skill_required": "General Labor", "team_name": "Team Bravo",
        "workers_required": 10, "workers_available": 10,
        "equipment_type": "Scaffolding", "equipment_units_required": 6, "equipment_units_available": 6,
        "equipment_shared_with_task": "",
        "predecessors": "T21", "successors": "T27",
        "priority": "Low", "weather_sensitive": False, "indoor_outdoor": "Both",
        "cost_estimate_lakhs": 8.0, "penalty_per_day_lakhs": 0.3,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T25", "task_name": "SCADA / PLC Programming",
        "phase": "Commissioning", "zone": "Zone-A",
        "start_date": "2026-05-22", "end_date": "2026-06-08", "planned_duration_days": 17,
        "skill_required": "Electrical", "team_name": "Team Hotel",
        "workers_required": 6, "workers_available": 6,
        "equipment_type": "PLC Hardware", "equipment_units_required": 3, "equipment_units_available": 3,
        "equipment_shared_with_task": "",
        "predecessors": "T21", "successors": "T28",
        "priority": "High", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 12.0, "penalty_per_day_lakhs": 0.9,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T26", "task_name": "Electrical Commissioning & Testing",
        "phase": "Commissioning", "zone": "Zone-B",
        "start_date": "2026-05-28", "end_date": "2026-06-08", "planned_duration_days": 11,
        "skill_required": "Electrical", "team_name": "Team Golf",
        "workers_required": 14, "workers_available": 14,
        "equipment_type": "Testing Equipment", "equipment_units_required": 4, "equipment_units_available": 4,
        "equipment_shared_with_task": "",
        "predecessors": "T22,T23", "successors": "T28",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 15.0, "penalty_per_day_lakhs": 1.5,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T27", "task_name": "Cold Commissioning - Pumps & Piping",
        "phase": "Commissioning", "zone": "Zone-C",
        "start_date": "2026-06-01", "end_date": "2026-06-10", "planned_duration_days": 9,
        "skill_required": "HVAC", "team_name": "Team Echo",
        "workers_required": 15, "workers_available": 12,
        "equipment_type": "Pressure Testing Kit", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T24", "successors": "T29",
        "priority": "High", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 10.0, "penalty_per_day_lakhs": 0.8,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": ""
    },
    {
        "task_id": "T28", "task_name": "Hot Commissioning - Line A",
        "phase": "Commissioning", "zone": "Zone-A",
        "start_date": "2026-06-06", "end_date": "2026-06-16", "planned_duration_days": 10,
        "skill_required": "HVAC", "team_name": "Team Echo",
        "workers_required": 20, "workers_available": 15,
        "equipment_type": "Process Equipment", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T25,T26", "successors": "T30",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 25.0, "penalty_per_day_lakhs": 2.0,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Final integration test"
    },
    {
        "task_id": "T29", "task_name": "Safety Audit & Compliance Review",
        "phase": "Commissioning", "zone": "Zone-C",
        "start_date": "2026-06-10", "end_date": "2026-06-17", "planned_duration_days": 7,
        "skill_required": "General Labor", "team_name": "Team Hotel",
        "workers_required": 5, "workers_available": 5,
        "equipment_type": "Testing Equipment", "equipment_units_required": 2, "equipment_units_available": 2,
        "equipment_shared_with_task": "",
        "predecessors": "T27", "successors": "T30",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Both",
        "cost_estimate_lakhs": 6.0, "penalty_per_day_lakhs": 1.0,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "3rd party safety auditor booked"
    },
    {
        "task_id": "T30", "task_name": "Final Project Handover",
        "phase": "Commissioning", "zone": "Zone-A",
        "start_date": "2026-06-15", "end_date": "2026-06-20", "planned_duration_days": 5,
        "skill_required": "General Labor", "team_name": "Team Alpha",
        "workers_required": 10, "workers_available": 10,
        "equipment_type": "Hand Tools", "equipment_units_required": 10, "equipment_units_available": 10,
        "equipment_shared_with_task": "",
        "predecessors": "T28,T29", "successors": "",
        "priority": "Critical", "weather_sensitive": False, "indoor_outdoor": "Both",
        "cost_estimate_lakhs": 5.0, "penalty_per_day_lakhs": 2.0,
        "progress_percent": 0, "task_status": "Not Started",
        "notes": "Client handover ceremony scheduled"
    },
]

COLUMNS = [
    "task_id", "task_name", "phase", "zone",
    "start_date", "end_date", "planned_duration_days",
    "skill_required", "team_name",
    "workers_required", "workers_available",
    "equipment_type", "equipment_units_required", "equipment_units_available",
    "equipment_shared_with_task",
    "predecessors", "successors",
    "priority", "weather_sensitive", "indoor_outdoor",
    "cost_estimate_lakhs", "penalty_per_day_lakhs",
    "progress_percent", "task_status", "notes",
]


def main():
    repo_root = Path(__file__).resolve().parents[1]
    out_path = repo_root / "aura_sync_epc_tasks.csv"

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for task in TASKS:
            row = {col: task.get(col, "") for col in COLUMNS}
            # Convert booleans to lowercase strings
            if isinstance(row["weather_sensitive"], bool):
                row["weather_sensitive"] = str(row["weather_sensitive"]).lower()
            writer.writerow(row)

    print(f"Generated {len(TASKS)} tasks → {out_path}")

    # Validation
    phases = set(t["phase"] for t in TASKS)
    zones = set(t["zone"] for t in TASKS)
    equip_conflicts = sum(1 for t in TASKS if t["equipment_shared_with_task"])
    worker_over = sum(1 for t in TASKS if t["workers_required"] > t["workers_available"])
    weather = sum(1 for t in TASKS if t["weather_sensitive"] and t["indoor_outdoor"] == "Outdoor")
    blocked = sum(1 for t in TASKS if t["task_status"] == "Blocked")

    print(f"  Phases: {phases}")
    print(f"  Zones: {zones}")
    print(f"  Equipment conflicts: {equip_conflicts}")
    print(f"  Worker overallocations: {worker_over}")
    print(f"  Weather-sensitive outdoor: {weather}")
    print(f"  Blocked tasks: {blocked}")


if __name__ == "__main__":
    main()
