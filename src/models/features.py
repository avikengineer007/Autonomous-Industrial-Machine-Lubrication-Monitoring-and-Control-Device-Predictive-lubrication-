"""Vibration and operating-context feature extraction."""

import numpy as np
from scipy.stats import kurtosis


def extract_vibration_features(
    vibration: np.ndarray,
    sample_rate_hz: int = 3200,
    rpm: float = 1000.0,
    bpfo_order: float = 3.58,
) -> dict[str, float]:
    """Compute time-domain and frequency-band vibration features."""
    x = np.asarray(vibration, dtype=np.float64)
    rms = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
    peak = float(np.max(np.abs(x)))
    crest_factor = peak / rms
    kurt = float(kurtosis(x, fisher=True))

    # FFT power spectrum
    freqs = np.fft.rfftfreq(len(x), d=1.0 / sample_rate_hz)
    psd = (np.abs(np.fft.rfft(x)) ** 2) / len(x)

    f_shaft = max(rpm / 60.0, 1.0)
    f_bpfo = bpfo_order * f_shaft

    def band_power(f_low: float, f_high: float) -> float:
        mask = (freqs >= f_low) & (freqs <= f_high)
        return float(np.sum(psd[mask])) if np.any(mask) else 0.0

    return {
        "rms": rms,
        "kurtosis": kurt,
        "crest_factor": crest_factor,
        "band_1x_3x": band_power(0.8 * f_shaft, 3.5 * f_shaft),
        "band_bpfo": band_power(max(1.0, f_bpfo - 15.0), f_bpfo + 15.0),
        "band_hf_friction": band_power(500.0, 1500.0),
    }


FEATURE_COLUMNS = [
    "rms",
    "kurtosis",
    "crest_factor",
    "band_1x_3x",
    "band_bpfo",
    "band_hf_friction",
    "rpm",
    "load_n",
    "ambient_temp_c",
    "temp_delta",
    "motor_current_a",
]
