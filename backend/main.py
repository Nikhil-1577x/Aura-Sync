from __future__ import annotations

from typing import Any, Dict, List, Optional

import io
import sys
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import socketio

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from ai.data_loader import process_project_bytes, process_project_df
except Exception:  # pragma: no cover
    process_project_bytes = None  # type: ignore[assignment]
    process_project_df = None  # type: ignore[assignment]


# -----------------------------------------------------------------------------
# In-memory project state
# -----------------------------------------------------------------------------

class ProjectState:
    def __init__(self) -> None:
        self.csv_bytes: Optional[bytes] = None
        self.tasks: List[Dict[str, Any]] = []
        self.optimized: bool = False
        self.optimization_summary: Optional[Dict[str, Any]] = None
        self.project_name: str = "Project North Star"

    def set_project_csv(self, csv_bytes: bytes) -> None:
        self.csv_bytes = csv_bytes
        self.optimized = False
        self.optimization_summary = None

    def set_tasks(self, tasks: List[Dict[str, Any]]) -> None:
        self.tasks = tasks

    def get_tasks(self) -> List[Dict[str, Any]]:
        return self.tasks


project_state = ProjectState()


# -----------------------------------------------------------------------------
# FastAPI app + CORS
# -----------------------------------------------------------------------------

app = FastAPI(title="Aura-Sync EPC Backend", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------------------------------------------------------
# Socket.IO setup
# -----------------------------------------------------------------------------

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
)
sio_app = socketio.ASGIApp(sio, other_asgi_app=app)


@sio.event
async def connect(sid, environ):
    print(f"Client connected: {sid}")


@sio.event
async def disconnect(sid):
    print(f"Client disconnected: {sid}")


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def _ai_available() -> bool:
    return callable(process_project_bytes) and callable(process_project_df)


def _load_csv_df_from_bytes(csv_bytes: bytes):
    import pandas as pd
    return pd.read_csv(io.BytesIO(csv_bytes))


def _apply_duration_multiplier(df_raw, duration_multiplier: float):
    import pandas as pd

    if duration_multiplier <= 0:
        raise ValueError("duration_multiplier must be > 0")

    df = df_raw.copy()
    start = pd.to_datetime(df["start_date"], errors="coerce", dayfirst=True)
    end = pd.to_datetime(df["end_date"], errors="coerce", dayfirst=True)
    if start.isna().any() or end.isna().any():
        raise ValueError("start_date/end_date must be valid dates for what-if scenarios")

    durations = (end - start).dt.days.clip(lower=1)
    new_durations = (durations.astype(float) * float(duration_multiplier)).round().astype(int).clip(lower=1)
    df["end_date"] = (start + pd.to_timedelta(new_durations, unit="D")).dt.strftime("%Y-%m-%d")

    # Update planned_duration_days if it exists
    if "planned_duration_days" in df.columns:
        df["planned_duration_days"] = new_durations

    return df


def _apply_worker_reduction(df_raw, reduction: int, affected_phase: str = "All"):
    """Reduce workers_available by `reduction` for tasks in the given phase."""
    df = df_raw.copy()
    if "workers_available" not in df.columns:
        return df
    mask = df.index >= 0  # all rows
    if affected_phase != "All" and "phase" in df.columns:
        mask = df["phase"] == affected_phase
    df.loc[mask, "workers_available"] = (
        df.loc[mask, "workers_available"].astype(int) - reduction
    ).clip(lower=1)
    return df


def _apply_equipment_multiplier(df_raw, multiplier: float):
    """Reduce equipment_units_available by multiplier factor."""
    df = df_raw.copy()
    if "equipment_units_available" not in df.columns:
        return df
    df["equipment_units_available"] = (
        (df["equipment_units_available"].astype(float) * multiplier).round().astype(int).clip(lower=0)
    )
    return df


def _apply_weather_duration(df_raw, multiplier: float):
    """Apply duration multiplier ONLY to weather-sensitive tasks."""
    import pandas as pd

    df = df_raw.copy()
    if "weather_sensitive" not in df.columns:
        return df

    # Identify weather-sensitive rows
    ws_mask = df["weather_sensitive"].apply(
        lambda x: str(x).strip().lower() in {"true", "1", "yes"}
        if not isinstance(x, bool) else x
    )

    start = pd.to_datetime(df["start_date"], errors="coerce", dayfirst=True)
    end = pd.to_datetime(df["end_date"], errors="coerce", dayfirst=True)
    durations = (end - start).dt.days.clip(lower=1)

    new_durations = durations.copy()
    new_durations[ws_mask] = (new_durations[ws_mask].astype(float) * float(multiplier)).round().astype(int).clip(lower=1)

    df["end_date"] = (start + pd.to_timedelta(new_durations, unit="D")).dt.strftime("%Y-%m-%d")
    if "planned_duration_days" in df.columns:
        df.loc[ws_mask, "planned_duration_days"] = new_durations[ws_mask]

    return df


async def broadcast_tasks_update(reason: str = "what-if") -> None:
    payload = {
        "reason": reason,
        "tasks": project_state.get_tasks(),
    }
    await sio.emit("tasks_update", payload)


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------

@app.get("/health")
async def health_check() -> Dict[str, str]:
    return {"status": "ok", "service": "Aura-Sync EPC backend"}


@app.post("/upload")
async def upload_project(file: UploadFile = File(...)) -> JSONResponse:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    try:
        content = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read file: {exc}") from exc

    project_state.set_project_csv(content)

    if _ai_available():
        try:
            tasks = process_project_bytes(content)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"AI processing failed: {exc}") from exc
    else:
        tasks = []

    project_state.set_tasks(tasks)
    await broadcast_tasks_update(reason="upload")
    return JSONResponse(content={"tasks": tasks})


@app.get("/results")
async def get_results() -> JSONResponse:
    tasks = project_state.get_tasks()
    return JSONResponse(content={"tasks": tasks})


@app.get("/summary")
async def get_summary() -> JSONResponse:
    tasks = project_state.get_tasks()
    if not tasks:
        return JSONResponse(content={"status": "no_data"})

    high_risk = [t for t in tasks if t.get("risk_label") == "High"]
    medium_risk = [t for t in tasks if t.get("risk_label") == "Medium"]
    low_risk = [t for t in tasks if t.get("risk_label") == "Low"]
    total_exposure = sum(t.get("financial_exposure_lakhs", 0) for t in high_risk)
    max_delay = max(
        (t.get("p90_duration", 0) - t.get("planned_duration_days", 0) for t in high_risk),
        default=0,
    )
    critical_path_tasks = [t for t in tasks if t.get("critical_path")]
    blocked_tasks = [t for t in tasks if t.get("task_status") == "Blocked"]
    equip_conflicts = [t for t in tasks if t.get("equipment_conflict_flag") == 1]
    weather_sensitive = [t for t in tasks if t.get("weather_sensitive")]

    overall_health = (
        "AT_RISK" if len(high_risk) >= 3 else
        "MODERATE" if len(high_risk) >= 1 else
        "HEALTHY"
    )

    return JSONResponse(content={
        "status": "ok",
        "project_name": project_state.project_name,
        "total_tasks": len(tasks),
        "critical_tasks": len(high_risk),
        "medium_tasks": len(medium_risk),
        "healthy_tasks": len(low_risk),
        "total_cost_exposure_lakhs": round(total_exposure, 1),
        "estimated_delay_days": round(max_delay, 0),
        "blocked_tasks": len(blocked_tasks),
        "equipment_conflicts": len(equip_conflicts),
        "weather_sensitive_tasks": len(weather_sensitive),
        "critical_path_length": len(critical_path_tasks),
        "overall_health": overall_health,
        "optimized": project_state.optimized,
        "optimization_summary": project_state.optimization_summary,
        "phases": list(set(t.get("phase", "") for t in tasks)),
        "zones": list(set(t.get("zone", "") for t in tasks)),
    })


@app.post("/optimize")
async def optimize_schedule() -> JSONResponse:
    """Re-run the AI pipeline to produce optimized schedule dates."""
    tasks = project_state.get_tasks()
    if not tasks:
        raise HTTPException(status_code=400, detail="Upload a CSV first.")

    if not project_state.csv_bytes or not _ai_available():
        raise HTTPException(status_code=400, detail="AI engine not available.")

    try:
        # Re-process to get optimized dates
        optimized_tasks = process_project_bytes(project_state.csv_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Optimization failed: {exc}") from exc

    # Calculate savings
    original_tasks = project_state.get_tasks()
    tasks_rescheduled = 0
    total_days_saved = 0
    total_cost_saved = 0.0

    orig_map = {t["task_id"]: t for t in original_tasks}
    for opt_task in optimized_tasks:
        tid = opt_task["task_id"]
        orig = orig_map.get(tid)
        if orig and opt_task.get("optimized_start") != orig.get("start_date"):
            tasks_rescheduled += 1
        if orig:
            orig_p90 = orig.get("p90_duration", orig.get("planned_duration_days", 0))
            opt_p90 = opt_task.get("p90_duration", opt_task.get("planned_duration_days", 0))
            days_diff = orig_p90 - opt_p90
            if days_diff > 0:
                total_days_saved += days_diff
                total_cost_saved += days_diff * orig.get("penalty_per_day_lakhs", 0)

    optimization_summary = {
        "tasks_rescheduled": tasks_rescheduled,
        "days_saved": round(total_days_saved, 1),
        "cost_saved_lakhs": round(total_cost_saved, 1),
    }

    project_state.set_tasks(optimized_tasks)
    project_state.optimized = True
    project_state.optimization_summary = optimization_summary

    await sio.emit("optimization_complete", {
        "tasks": optimized_tasks,
        "summary": optimization_summary,
    })

    return JSONResponse(content={
        "status": "optimized",
        "tasks_rescheduled": optimization_summary["tasks_rescheduled"],
        "days_saved": optimization_summary["days_saved"],
        "cost_saved_lakhs": optimization_summary["cost_saved_lakhs"],
        "tasks": optimized_tasks,
    })


@app.post("/whatif")
async def what_if(body: Dict[str, Any]) -> JSONResponse:
    """
    Enhanced scenario analysis.
    Supports:
      - duration_multiplier (float) — scale all durations
      - worker_reduction (int) + affected_phase (str) — remove workers
      - equipment_available_multiplier (float) — reduce equipment
      - affected_tasks: "weather_sensitive_only" — apply multiplier only to weather-sensitive
    """
    if not project_state.csv_bytes:
        raise HTTPException(status_code=400, detail="Upload a CSV first.")

    if not _ai_available():
        raise HTTPException(status_code=400, detail="AI engine not available.")

    try:
        df_raw = _load_csv_df_from_bytes(project_state.csv_bytes)

        # Apply modifications based on scenario parameters
        duration_multiplier = body.get("duration_multiplier")
        worker_reduction = body.get("worker_reduction")
        equipment_multiplier = body.get("equipment_available_multiplier")
        affected_tasks = body.get("affected_tasks", "all")
        affected_phase = body.get("affected_phase", "All")

        if duration_multiplier is not None:
            dm = float(duration_multiplier)
            if affected_tasks == "weather_sensitive_only":
                df_raw = _apply_weather_duration(df_raw, dm)
            else:
                df_raw = _apply_duration_multiplier(df_raw, dm)

        if worker_reduction is not None:
            wr = int(worker_reduction)
            df_raw = _apply_worker_reduction(df_raw, wr, affected_phase)

        if equipment_multiplier is not None:
            em = float(equipment_multiplier)
            df_raw = _apply_equipment_multiplier(df_raw, em)

        # If no modifications were applied, require at least one
        if duration_multiplier is None and worker_reduction is None and equipment_multiplier is None:
            raise HTTPException(
                status_code=400,
                detail="Provide at least one scenario parameter: duration_multiplier, worker_reduction, or equipment_available_multiplier.",
            )

        updated_tasks = process_project_df(df_raw)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"What-if processing failed: {exc}") from exc

    project_state.set_tasks(updated_tasks)
    project_state.optimized = False
    await broadcast_tasks_update(reason="what-if")
    return JSONResponse(content={"tasks": updated_tasks})


# -----------------------------------------------------------------------------
# ASGI entrypoint
# -----------------------------------------------------------------------------

app_socketio = sio_app

# Run with: uvicorn main:app_socketio --reload


# -----------------------------------------------------------------------------
# Optional: serve built frontend
# -----------------------------------------------------------------------------

dist_dir = REPO_ROOT / "frontend" / "dist"
if dist_dir.exists():
    app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")
