import io
import math
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from ortools.sat.python import cp_model
from sklearn.ensemble import RandomForestClassifier


DATE_FMT = "%Y-%m-%d"


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _parse_date(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)):
        value = str(value)
    try:
        return datetime.strptime(str(value), DATE_FMT)
    except Exception:
        dt = pd.to_datetime(value, errors="coerce", dayfirst=True)
        if pd.isna(dt):
            raise ValueError(f"Unparseable date value: {value!r}")
        if isinstance(dt, pd.Timestamp):
            dt = dt.to_pydatetime()
        return datetime(dt.year, dt.month, dt.day)


def _safe_int(x: Any, default: int = 0) -> int:
    try:
        if pd.isna(x):
            return default
        return int(x)
    except Exception:
        return default


def _safe_float(x: Any, default: float = 0.0) -> float:
    try:
        if pd.isna(x):
            return default
        return float(x)
    except Exception:
        return default


def _safe_str(x: Any, default: str = "") -> str:
    if pd.isna(x):
        return default
    return str(x).strip()


def _parse_deps(v: Any) -> List[str]:
    if pd.isna(v):
        return []
    s = str(v).strip()
    if not s or s.lower() in {"none", "nan", ""}:
        return []
    parts = [p.strip() for p in s.replace(";", ",").split(",")]
    return [p for p in parts if p]


def _parse_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if pd.isna(v):
        return False
    s = str(v).strip().lower()
    return s in {"true", "1", "yes", "y"}


# ---------------------------------------------------------------------------
# Feature Engineering (enriched schema)
# ---------------------------------------------------------------------------

def _compute_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # --- Normalize columns (handle old schema gracefully) ---
    # If old column names are present, map them
    if "workers_assigned" in df.columns and "workers_required" not in df.columns:
        df["workers_required"] = df["workers_assigned"]
    if "machine_hours" in df.columns and "equipment_type" not in df.columns:
        df["equipment_type"] = "General"
    if "depends_on" in df.columns and "predecessors" not in df.columns:
        df["predecessors"] = df["depends_on"]

    # --- Ensure all enriched columns exist with safe defaults ---
    defaults = {
        "phase": "General", "zone": "Zone-A",
        "planned_duration_days": 0,
        "skill_required": "General Labor", "team_name": "Unassigned",
        "workers_required": 0, "workers_available": 0,
        "equipment_type": "None", "equipment_units_required": 0, "equipment_units_available": 0,
        "equipment_shared_with_task": "",
        "predecessors": "", "successors": "",
        "priority": "Medium", "weather_sensitive": False, "indoor_outdoor": "Indoor",
        "cost_estimate_lakhs": 0.0, "penalty_per_day_lakhs": 0.0,
        "progress_percent": 0, "task_status": "Not Started", "notes": "",
    }
    for col, default in defaults.items():
        if col not in df.columns:
            df[col] = default

    # --- Parse dates ---
    df["start_dt"] = df["start_date"].apply(_parse_date)
    df["end_dt"] = df["end_date"].apply(_parse_date)

    # Duration
    durations = (df["end_dt"] - df["start_dt"]).dt.days.clip(lower=1)
    df["duration_days"] = durations
    df["planned_duration_days"] = df["planned_duration_days"].apply(lambda x: _safe_int(x, 0))
    df.loc[df["planned_duration_days"] <= 0, "planned_duration_days"] = df.loc[
        df["planned_duration_days"] <= 0, "duration_days"
    ]

    # --- Numeric columns ---
    df["workers_required"] = df["workers_required"].apply(lambda x: _safe_int(x, 1))
    df["workers_available"] = df["workers_available"].apply(lambda x: _safe_int(x, 1))
    df["equipment_units_required"] = df["equipment_units_required"].apply(lambda x: _safe_int(x, 0))
    df["equipment_units_available"] = df["equipment_units_available"].apply(lambda x: _safe_int(x, 0))
    df["cost_estimate_lakhs"] = df["cost_estimate_lakhs"].apply(lambda x: _safe_float(x, 0.0))
    df["penalty_per_day_lakhs"] = df["penalty_per_day_lakhs"].apply(lambda x: _safe_float(x, 0.0))
    df["progress_percent"] = df["progress_percent"].apply(lambda x: _safe_int(x, 0))

    # --- Boolean / string columns ---
    df["weather_sensitive"] = df["weather_sensitive"].apply(_parse_bool)
    df["indoor_outdoor"] = df["indoor_outdoor"].apply(lambda x: _safe_str(x, "Indoor"))
    df["priority"] = df["priority"].apply(lambda x: _safe_str(x, "Medium"))
    df["task_status"] = df["task_status"].apply(lambda x: _safe_str(x, "Not Started"))
    df["notes"] = df["notes"].apply(lambda x: _safe_str(x, ""))
    df["equipment_type"] = df["equipment_type"].apply(lambda x: _safe_str(x, "None"))
    df["equipment_shared_with_task"] = df["equipment_shared_with_task"].apply(lambda x: _safe_str(x, ""))
    df["team_name"] = df["team_name"].apply(lambda x: _safe_str(x, "Unassigned"))
    df["skill_required"] = df["skill_required"].apply(lambda x: _safe_str(x, "General"))
    df["phase"] = df["phase"].apply(lambda x: _safe_str(x, "General"))
    df["zone"] = df["zone"].apply(lambda x: _safe_str(x, "Zone-A"))

    # Parse dependencies
    df["dep_list"] = df["predecessors"].apply(_parse_deps)
    df["dep_count"] = df["dep_list"].apply(len)
    df["successor_list"] = df["successors"].apply(_parse_deps) if "successors" in df.columns else [[] for _ in range(len(df))]

    # --- Resource precision features ---
    df["worker_overallocation_ratio"] = (
        df["workers_required"] / df["workers_available"].clip(lower=1)
    )
    df["equipment_overallocation"] = (
        df["equipment_units_required"] / df["equipment_units_available"].clip(lower=1)
    )
    df["equipment_conflict_flag"] = df["equipment_shared_with_task"].apply(
        lambda x: 1 if x and x.strip() else 0
    )

    # --- Financial risk features ---
    df["financial_exposure_lakhs"] = (
        df["penalty_per_day_lakhs"] * df["planned_duration_days"] * df["worker_overallocation_ratio"]
    )
    max_cost = df["cost_estimate_lakhs"].max()
    df["cost_weight"] = df["cost_estimate_lakhs"] / max_cost if max_cost > 0 else 0.0

    # --- Weather risk modifier ---
    df["weather_risk_modifier"] = df.apply(
        lambda row: 1.3 if row["weather_sensitive"] and row["indoor_outdoor"] == "Outdoor" else 1.0,
        axis=1,
    )

    # --- Priority weight ---
    priority_map = {"Critical": 1.0, "High": 0.75, "Medium": 0.5, "Low": 0.25}
    df["priority_weight"] = df["priority"].map(priority_map).fillna(0.5)

    # --- Blocked task flag ---
    df["is_blocked"] = df["task_status"].apply(lambda x: 1 if x == "Blocked" else 0)

    # --- Progress lag ---
    df["progress_lag"] = df.apply(
        lambda row: max(0, 50 - row["progress_percent"])
        if row["task_status"] == "In Progress" else 0,
        axis=1,
    )

    # --- Worker load (legacy feature) ---
    df["worker_load"] = df["workers_required"] * df["duration_days"]

    # --- Buffer days (slack to earliest successor) ---
    id_to_start: Dict[str, datetime] = {
        str(tid): s for tid, s in zip(df["task_id"].astype(str), df["start_dt"])
    }
    id_to_end: Dict[str, datetime] = {
        str(tid): e for tid, e in zip(df["task_id"].astype(str), df["end_dt"])
    }

    # Build successor map from predecessor relationships
    successors_map: Dict[str, List[str]] = {str(tid): [] for tid in df["task_id"].astype(str)}
    for _, row in df.iterrows():
        this_id = str(row["task_id"])
        for dep in row["dep_list"]:
            dep = str(dep)
            if dep in successors_map:
                successors_map[dep].append(this_id)

    buffer_days_list: List[int] = []
    for tid_str in df["task_id"].astype(str):
        succ_ids = successors_map.get(tid_str, [])
        if not succ_ids:
            buffer_days_list.append(7)
            continue
        end_dt = id_to_end[tid_str]
        min_gap: Optional[int] = None
        for succ in succ_ids:
            succ_start = id_to_start.get(succ, end_dt)
            gap = (succ_start - end_dt).days
            if min_gap is None or gap < min_gap:
                min_gap = gap
        buffer_days_list.append(max(min_gap if min_gap is not None else 7, 0))

    df["buffer_days"] = buffer_days_list

    # --- Downstream task count ---
    def _count_downstream(tid: str, visited: set = None) -> int:
        if visited is None:
            visited = set()
        if tid in visited:
            return 0
        visited.add(tid)
        succs = successors_map.get(tid, [])
        count = len(succs)
        for s in succs:
            count += _count_downstream(s, visited)
        return count

    df["downstream_task_count"] = [
        _count_downstream(str(tid)) for tid in df["task_id"].astype(str)
    ]

    return df


# ---------------------------------------------------------------------------
# Risk Model — Random Forest with enriched features
# ---------------------------------------------------------------------------

def _rule_based_label(row: pd.Series, q33: float, q66: float) -> str:
    """Generate pseudo-labels for Random Forest training."""
    load = row["worker_load"]
    buffer = row["buffer_days"]
    dep_count = row["dep_count"]
    overalloc = row["worker_overallocation_ratio"]
    blocked = row["is_blocked"]
    equip_flag = row["equipment_conflict_flag"]
    priority_w = row["priority_weight"]

    # Blocked tasks are always High
    if blocked:
        return "High"

    # Severe overallocation with equipment conflict
    if overalloc > 1.3 and equip_flag:
        return "High"

    # Critical priority with any stress indicator
    if priority_w >= 1.0 and (overalloc > 1.0 or buffer <= 2):
        return "High"

    # Standard high-risk from load/buffer
    if (load >= q66 and buffer <= 1) or (dep_count >= 3 and buffer <= 2):
        return "High"

    # Medium risk indicators
    if overalloc > 1.0 or equip_flag or (load >= q33 and buffer <= 3):
        return "Medium"

    return "Low"


FEATURE_COLS = [
    "duration_days",
    "workers_required",
    "worker_overallocation_ratio",
    "equipment_overallocation",
    "equipment_conflict_flag",
    "worker_load",
    "buffer_days",
    "dep_count",
    "priority_weight",
    "weather_risk_modifier",
    "cost_weight",
    "financial_exposure_lakhs",
    "is_blocked",
    "progress_lag",
    "downstream_task_count",
]


def _train_risk_model(df: pd.DataFrame) -> Tuple[RandomForestClassifier, np.ndarray, np.ndarray]:
    features = df[FEATURE_COLS].fillna(0.0)

    q33, q66 = df["worker_load"].quantile([0.33, 0.66])
    labels = df.apply(lambda r: _rule_based_label(r, q33, q66), axis=1)

    label_to_int = {"Low": 0, "Medium": 1, "High": 2}
    int_to_label = {v: k for k, v in label_to_int.items()}

    y = labels.map(label_to_int).values

    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        random_state=42,
        n_jobs=-1,
        class_weight="balanced",
    )
    clf.fit(features.values, y)

    return clf, features.values, np.array([int_to_label[i] for i in sorted(int_to_label)])


# ---------------------------------------------------------------------------
# Post-processing overrides
# ---------------------------------------------------------------------------

def _apply_overrides(df: pd.DataFrame) -> pd.DataFrame:
    """Apply deterministic business rule overrides after ML prediction."""
    # Rule 1: Blocked tasks are always High risk
    df.loc[df["is_blocked"] == 1, "risk_label"] = "High"
    df.loc[df["is_blocked"] == 1, "risk_score"] = 0.99

    # Rule 2: Equipment conflicts elevate to minimum Medium
    mask = (df["equipment_conflict_flag"] == 1) & (df["risk_label"] == "Low")
    df.loc[mask, "risk_label"] = "Medium"
    df.loc[mask, "risk_score"] = df.loc[mask, "risk_score"].clip(lower=0.45)

    # Rule 3: Critical priority tasks with Medium risk → elevate to High
    mask = (df["priority"] == "Critical") & (df["risk_label"] == "Medium")
    df.loc[mask, "risk_label"] = "High"

    # Rule 4: Apply weather modifier to risk score
    df["risk_score"] = (df["risk_score"] * df["weather_risk_modifier"]).clip(upper=1.0)

    return df


# ---------------------------------------------------------------------------
# Monte Carlo Simulation (enriched)
# ---------------------------------------------------------------------------

def _monte_carlo_duration(
    row: pd.Series, runs: int = 500
) -> Tuple[float, float, float, float]:
    """
    Simulate uncertain duration using weather and worker overallocation modifiers.
    Returns (on_time_probability, p50_duration, p90_duration, financial_exposure_lakhs).
    """
    base_duration = int(row.get("planned_duration_days", row.get("duration_days", 1)))
    if base_duration <= 0:
        base_duration = 1

    # Adjust variance for overallocated & weather-sensitive tasks
    variance_multiplier = row.get("weather_risk_modifier", 1.0)
    if row.get("worker_overallocation_ratio", 1.0) > 1.2:
        variance_multiplier *= 1.25

    std_dev = base_duration * 0.2 * variance_multiplier
    simulated = np.random.normal(loc=base_duration, scale=std_dev, size=runs)
    simulated = np.clip(simulated, base_duration * 0.5, base_duration * 3)

    on_time_pct = float((simulated <= base_duration).mean()) * 100
    p50 = float(np.percentile(simulated, 50))
    p90 = float(np.percentile(simulated, 90))

    penalty = row.get("penalty_per_day_lakhs", 0)
    financial_exposure = float(penalty * max(0, p90 - base_duration))

    return on_time_pct, p50, p90, financial_exposure


# ---------------------------------------------------------------------------
# Root Cause & Action Generators
# ---------------------------------------------------------------------------

def _generate_root_causes(row: pd.Series) -> List[str]:
    causes = []
    ratio = row.get("worker_overallocation_ratio", 1.0)
    if ratio > 1.5:
        causes.append(
            f"Severe worker overallocation: {int(row['workers_required'])} required, "
            f"{int(row['workers_available'])} available "
            f"({int(ratio * 100 - 100)}% over capacity)"
        )
    elif ratio > 1.0:
        causes.append(
            f"Worker overallocation: {int(row['workers_required'])} required, "
            f"{int(row['workers_available'])} available"
        )
    if row.get("equipment_conflict_flag", 0) == 1:
        causes.append(
            f"Equipment conflict: {row['equipment_type']} shared with "
            f"Task(s) {row['equipment_shared_with_task']}"
        )
    if row.get("equipment_overallocation", 1.0) > 1.0:
        causes.append(
            f"Equipment shortage: {int(row['equipment_units_required'])} "
            f"{row['equipment_type']} needed, {int(row['equipment_units_available'])} available"
        )
    if row.get("buffer_days", 7) < 2:
        causes.append("Critical path pressure: <2 days buffer before next dependent task")
    if row.get("weather_sensitive", False) and row.get("indoor_outdoor", "Indoor") == "Outdoor":
        causes.append("Weather exposure: outdoor task susceptible to weather delays")
    if row.get("is_blocked", 0) == 1:
        note = row.get("notes", "Reason not specified") or "Reason not specified"
        causes.append(f"Task blocked: {note}")
    if row.get("progress_lag", 0) > 20:
        causes.append(
            f"Progress lag: task is {int(row['progress_lag'])}% behind expected progress"
        )
    return causes if causes else ["No specific risk factors identified"]


def _generate_actions(row: pd.Series, df: pd.DataFrame) -> List[str]:
    actions = []
    ratio = row.get("worker_overallocation_ratio", 1.0)
    if ratio > 1.0:
        same_phase = df[
            (df["phase"] == row["phase"])
            & (df["task_id"] != row["task_id"])
            & (df["worker_overallocation_ratio"] < 0.8)
        ]
        if not same_phase.empty:
            donor = same_phase.iloc[0]
            needed = int(row["workers_required"] - row["workers_available"])
            actions.append(
                f"Reassign {needed} workers from '{donor['task_name']}' "
                f"(currently at {int(donor['worker_overallocation_ratio'] * 100)}% utilization)"
            )
        else:
            needed = int(row["workers_required"] - row["workers_available"])
            actions.append(
                f"Source {needed} additional {row['skill_required']} workers externally"
            )
    if row.get("equipment_conflict_flag", 0) == 1:
        actions.append(
            f"Reschedule {row['task_name']} to avoid overlap with "
            f"Task(s) {row['equipment_shared_with_task']} on {row['equipment_type']}"
        )
    if row.get("buffer_days", 7) < 2:
        actions.append(
            f"Start task {int(2 - row['buffer_days'] + 1)} day(s) earlier "
            f"to create minimum buffer before dependent tasks"
        )
    if row.get("weather_sensitive", False):
        actions.append(
            "Schedule weather-sensitive work in morning window (6AM–12PM). "
            "Prepare contingency indoor tasks for weather days."
        )
    return actions if actions else ["Monitor closely. No immediate action required."]


# ---------------------------------------------------------------------------
# Schedule Optimizer (OR-Tools CP-SAT)
# ---------------------------------------------------------------------------

def _optimize_schedule(
    df: pd.DataFrame, risk_scores: Dict[str, float]
) -> Dict[str, Tuple[datetime, datetime]]:
    if df.empty:
        return {}

    model = cp_model.CpModel()
    project_start = df["start_dt"].min()
    horizons = (df["end_dt"] - project_start).dt.days + 14
    horizon = int(horizons.max())

    max_workers_capacity = max(int(df["workers_required"].max()), 1)

    task_vars = {}
    intervals = []
    demands = []

    for _, row in df.iterrows():
        tid = str(row["task_id"])
        dur = int(row["duration_days"])
        original_start = (row["start_dt"] - project_start).days

        start_var = model.NewIntVar(0, horizon, f"s_{tid}")
        end_var = model.NewIntVar(0, horizon, f"e_{tid}")
        dur_var = model.NewIntVar(dur, dur, f"d_{tid}")

        interval_var = model.NewIntervalVar(start_var, dur_var, end_var, f"int_{tid}")

        task_vars[tid] = (start_var, end_var, dur_var, original_start, dur)
        intervals.append(interval_var)
        demands.append(int(row["workers_required"]))

    # Precedence constraints
    for _, row in df.iterrows():
        tid = str(row["task_id"])
        for dep in row["dep_list"]:
            dep = str(dep)
            if dep in task_vars:
                dep_end = task_vars[dep][1]
                this_start = task_vars[tid][0]
                model.Add(this_start >= dep_end)

    # Resource capacity
    model.AddCumulative(intervals, demands, max_workers_capacity)

    # Keep low/medium risk tasks close to original schedule
    for tid, (start_var, end_var, _, original_start, dur) in task_vars.items():
        risk = risk_scores.get(tid, 0.0)
        if risk < 0.6:
            model.Add(start_var == original_start)
        else:
            model.Add(start_var >= original_start)

    # Minimize makespan
    makespan = model.NewIntVar(0, horizon, "makespan")
    for tid, (_, end_var, _, _, _) in task_vars.items():
        model.Add(makespan >= end_var)
    model.Minimize(makespan)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    solver.parameters.num_search_workers = 8

    status = solver.Solve(model)

    optimized: Dict[str, Tuple[datetime, datetime]] = {}
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for _, row in df.iterrows():
            tid = str(row["task_id"])
            optimized[tid] = (row["start_dt"], row["end_dt"])
        return optimized

    for tid, (start_var, _, _, _, dur) in task_vars.items():
        start_day = solver.Value(start_var)
        start_dt = project_start + timedelta(days=start_day)
        end_dt = start_dt + timedelta(days=dur)
        optimized[tid] = (start_dt, end_dt)

    return optimized


# ---------------------------------------------------------------------------
# Critical Path Detection
# ---------------------------------------------------------------------------

def _detect_critical_path(df: pd.DataFrame) -> List[str]:
    """Simple forward-pass critical path detection."""
    # Convert to dicts to avoid Series boolean ambiguity
    id_to_data: Dict[str, Dict[str, Any]] = {}
    for _, row in df.iterrows():
        tid = str(row["task_id"])
        id_to_data[tid] = {
            "deps": list(row["dep_list"]) if isinstance(row.get("dep_list"), list) else _parse_deps(row.get("predecessors", "")),
            "duration": int(row.get("duration_days", row.get("planned_duration_days", 1))),
        }

    earliest_start: Dict[str, int] = {}
    earliest_finish: Dict[str, int] = {}

    def _get_ef(tid: str) -> int:
        if tid in earliest_finish:
            return earliest_finish[tid]
        data = id_to_data.get(tid)
        if data is None:
            return 0
        deps = data["deps"]
        es = max((_get_ef(d) for d in deps), default=0)
        ef = es + data["duration"]
        earliest_start[tid] = es
        earliest_finish[tid] = ef
        return ef

    for tid in id_to_data:
        _get_ef(tid)

    if not earliest_finish:
        return []

    project_end = max(earliest_finish.values())

    # Backward pass to find float
    latest_finish: Dict[str, int] = {}
    latest_start: Dict[str, int] = {}

    # Build successor map
    successors_map: Dict[str, List[str]] = {tid: [] for tid in id_to_data}
    for tid, data in id_to_data.items():
        for dep in data["deps"]:
            if dep in successors_map:
                successors_map[dep].append(tid)

    def _get_lf(tid: str) -> int:
        if tid in latest_finish:
            return latest_finish[tid]
        succs = successors_map.get(tid, [])
        if not succs:
            lf = project_end
        else:
            lf = min((_get_ls(s) for s in succs), default=project_end)
        latest_finish[tid] = lf
        data = id_to_data.get(tid)
        dur = data["duration"] if data else 1
        latest_start[tid] = lf - dur
        return lf

    def _get_ls(tid: str) -> int:
        if tid in latest_start:
            return latest_start[tid]
        _get_lf(tid)
        return latest_start[tid]

    for tid in id_to_data:
        _get_lf(tid)

    # Tasks with zero float are on the critical path
    critical = []
    for tid in id_to_data:
        total_float = latest_finish.get(tid, 0) - earliest_finish.get(tid, 0)
        if total_float <= 0:
            critical.append(tid)

    return critical


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def process_project(csv_path: str) -> List[Dict[str, Any]]:
    df_raw = pd.read_csv(csv_path)
    return process_project_df(df_raw)


def process_project_bytes(csv_bytes: bytes) -> List[Dict[str, Any]]:
    df_raw = pd.read_csv(io.BytesIO(csv_bytes))
    return process_project_df(df_raw)


def process_project_df(df_raw: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Main entrypoint — enriched pipeline:
    1. Validate & compute features
    2. Train Random Forest on enriched feature set
    3. Apply post-processing overrides
    4. Run Monte Carlo with variance modifiers
    5. Detect critical path
    6. Generate root causes & recommended actions
    7. Optimize schedule with CP-SAT
    8. Return enriched task dicts
    """
    required_cols = ["task_id", "task_name", "start_date", "end_date"]
    missing = [c for c in required_cols if c not in df_raw.columns]
    if missing:
        raise ValueError(f"Missing required columns in CSV: {missing}")

    df = _compute_features(df_raw)

    clf, feature_matrix, _ = _train_risk_model(df)

    # Predict risk
    proba = clf.predict_proba(feature_matrix)
    classes = clf.classes_
    int_to_label = {0: "Low", 1: "Medium", 2: "High"}

    if 2 in classes:
        high_col_idx = list(classes).index(2)
    else:
        high_col_idx = int(np.argmax(classes))

    risk_scores: List[float] = proba[:, high_col_idx].tolist()
    pred_classes = clf.predict(feature_matrix)
    risk_labels = [int_to_label[int(c)] for c in pred_classes]

    # Assign to DataFrame for override processing
    df["risk_score"] = risk_scores
    df["risk_label"] = risk_labels

    # Apply overrides
    df = _apply_overrides(df)

    # Build risk score map
    risk_score_map: Dict[str, float] = {
        str(tid): float(score)
        for tid, score in zip(df["task_id"].astype(str), df["risk_score"])
    }

    # Monte Carlo
    mc_results = []
    for _, row in df.iterrows():
        on_time, p50, p90, fin_exp = _monte_carlo_duration(row)
        mc_results.append({
            "on_time_probability": round(on_time, 1),
            "p50_duration": round(p50, 1),
            "p90_duration": round(p90, 1),
            "mc_financial_exposure": round(fin_exp, 2),
        })
    mc_df = pd.DataFrame(mc_results)

    # Critical path
    critical_path_tasks = set(_detect_critical_path(df))

    # Optimize schedule
    optimized_dates = _optimize_schedule(df, risk_score_map)

    # Build results
    results: List[Dict[str, Any]] = []
    for idx, row in df.iterrows():
        tid = str(row["task_id"])
        mc = mc_results[idx]
        opt_start, opt_end = optimized_dates.get(tid, (row["start_dt"], row["end_dt"]))

        root_causes = _generate_root_causes(row)
        actions = _generate_actions(row, df)

        task_obj: Dict[str, Any] = {
            "task_id": row["task_id"],
            "task_name": row["task_name"],
            "phase": row["phase"],
            "zone": row["zone"],
            "start_date": row["start_dt"].date().isoformat(),
            "end_date": row["end_dt"].date().isoformat(),
            "planned_duration_days": int(row["planned_duration_days"]),
            "skill_required": row["skill_required"],
            "team_name": row["team_name"],
            "workers_required": int(row["workers_required"]),
            "workers_available": int(row["workers_available"]),
            "worker_overallocation_ratio": round(float(row["worker_overallocation_ratio"]), 2),
            "equipment_type": row["equipment_type"],
            "equipment_units_required": int(row["equipment_units_required"]),
            "equipment_units_available": int(row["equipment_units_available"]),
            "equipment_conflict_flag": int(row["equipment_conflict_flag"]),
            "equipment_shared_with_task": row["equipment_shared_with_task"],
            "predecessors": _parse_deps(row.get("predecessors", "")),
            "successors": _parse_deps(row.get("successors", "")),
            "priority": row["priority"],
            "weather_sensitive": bool(row["weather_sensitive"]),
            "indoor_outdoor": row["indoor_outdoor"],
            "cost_estimate_lakhs": float(row["cost_estimate_lakhs"]),
            "penalty_per_day_lakhs": float(row["penalty_per_day_lakhs"]),
            "financial_exposure_lakhs": round(mc["mc_financial_exposure"], 2),
            "progress_percent": int(row["progress_percent"]),
            "task_status": row["task_status"],
            "notes": row["notes"],
            "risk_label": row["risk_label"],
            "risk_score": round(float(row["risk_score"]), 2),
            "on_time_probability": mc["on_time_probability"],
            "p50_duration": mc["p50_duration"],
            "p90_duration": mc["p90_duration"],
            "critical_path": tid in critical_path_tasks,
            "root_causes": root_causes,
            "recommended_actions": actions,
            "downstream_task_count": int(row["downstream_task_count"]),
            "optimized_start": opt_start.date().isoformat(),
            "optimized_end": opt_end.date().isoformat(),
            "recommendation": _build_recommendation(
                task_name=row["task_name"],
                risk_label=row["risk_label"],
                risk_score=float(row["risk_score"]),
                on_time_probability=mc["on_time_probability"],
                original_start=row["start_dt"],
                original_end=row["end_dt"],
                optimized_start=opt_start,
                optimized_end=opt_end,
            ),
        }
        results.append(task_obj)

    return results


def _build_recommendation(
    task_name: str,
    risk_label: str,
    risk_score: float,
    on_time_probability: float,
    original_start: datetime,
    original_end: datetime,
    optimized_start: datetime,
    optimized_end: datetime,
) -> str:
    delay_days = (optimized_start - original_start).days
    base = f"Task '{task_name}' is classified as {risk_label} risk (score {risk_score:.2f}, on-time probability {on_time_probability:.1f}%)."

    if risk_label == "High":
        if delay_days > 0:
            return (
                base
                + f" Consider starting {delay_days} day(s) earlier or reallocating resources; optimized schedule shifts it to start on {optimized_start.date()} and finish on {optimized_end.date()}."
            )
        return (
            base
            + f" Prioritize resource allocation and monitor closely; optimized schedule keeps it starting on {optimized_start.date()} and finishing on {optimized_end.date()}."
        )
    if risk_label == "Medium":
        return (
            base
            + f" Monitor dependencies and buffer; optimized schedule plans it from {optimized_start.date()} to {optimized_end.date()}."
        )
    return (
        base
        + f" Current plan appears robust; optimized schedule keeps it from {optimized_start.date()} to {optimized_end.date()}."
    )
