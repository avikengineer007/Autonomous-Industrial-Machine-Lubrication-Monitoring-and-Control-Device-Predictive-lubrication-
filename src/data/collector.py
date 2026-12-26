"""Telemetry data collector and run-split dataset logger."""

import json
from pathlib import Path
import pandas as pd


REQUIRED_KEYS = {
    "time_sec",
    "rpm",
    "load_n",
    "ambient_temp_c",
    "bearing_temp_c",
    "motor_current_a",
    "reservoir_ml",
}


def parse_telemetry_line(line: str) -> dict | None:
    """Parse and validate a single JSON-line telemetry record."""
    try:
        rec = json.loads(line.strip())
    except json.JSONDecodeError:
        return None
    if not isinstance(rec, dict) or not REQUIRED_KEYS.issubset(rec.keys()):
        return None
    if rec["rpm"] < 0 or rec["bearing_temp_c"] < -20 or rec["bearing_temp_c"] > 200:
        return None
    return rec


class RunDataLogger:
    """Collects telemetry records tagged by run_id and saves to CSV."""

    def __init__(self, out_dir: str | Path):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.records: list[dict] = []

    def log(self, run_id: str, record: dict) -> None:
        row = {"run_id": run_id, **record}
        self.records.append(row)

    def save_csv(self, filename: str = "telemetry_runs.csv") -> Path:
        df = pd.DataFrame(self.records)
        path = self.out_dir / filename
        df.to_csv(path, index=False)
        return path
