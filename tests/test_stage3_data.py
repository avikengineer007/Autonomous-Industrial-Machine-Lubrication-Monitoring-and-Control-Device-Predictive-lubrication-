"""Stage 3 tests: Telemetry parsing and run-split logging."""

from src.data.collector import parse_telemetry_line, RunDataLogger


def test_parse_valid_and_invalid_telemetry():
    valid = '{"time_sec":10.0,"rpm":1000,"load_n":120,"ambient_temp_c":24,"bearing_temp_c":30,"motor_current_a":1.2,"reservoir_ml":49.8}'
    assert parse_telemetry_line(valid) is not None
    assert parse_telemetry_line("{bad json") is None
    assert parse_telemetry_line('{"rpm":-10}') is None


def test_run_data_logger_saves_csv(tmp_path):
    logger = RunDataLogger(tmp_path)
    logger.log("run_01", {"time_sec": 10.0, "rpm": 1000})
    logger.log("run_02", {"time_sec": 10.0, "rpm": 1200})
    out = logger.save_csv("test.csv")
    assert out.exists()
    text = out.read_text()
    assert "run_01" in text and "run_02" in text
