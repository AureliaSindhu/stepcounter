"""EECS 50 project: predicting phone step-counter errors from moving-average
frequency response.

Pipeline: |a| -> subtract mean -> moving average (convolution) -> peak count
with a height threshold only (no minimum spacing, so the filter alone decides
which bumps survive).
"""
import numpy as np
from scipy.signal import find_peaks, freqz

WINDOWS_S = [0.10, 0.20, 0.30, 0.40, 0.50]   # moving-average lengths T (s)
CADENCE_HZ = {"slow": 1.5, "normal": 2.0, "fast": 2.5}


def moving_average(x, T, fs):
    """y[n] = (1/N) * sum_{k=0}^{N-1} x[n-k], with N = round(T*fs)."""
    N = max(1, round(T * fs))
    h = np.ones(N) / N                  # impulse response
    return np.convolve(x, h, mode="same")


def ma_gain(f, T, fs):
    """|H(e^jw)| of an N-point moving average at frequency f (Hz)."""
    N = max(1, round(T * fs))
    w = 2 * np.pi * np.asarray(f) / fs
    _, H = freqz(np.ones(N) / N, worN=w)
    return np.abs(H)


def count_steps(accel_xyz, fs, T, threshold):
    """Count peaks of the smoothed acceleration magnitude above `threshold`."""
    mag = np.linalg.norm(accel_xyz, axis=1)
    x = mag - mag.mean()
    y = moving_average(x, T, fs)
    peaks, _ = find_peaks(y, height=threshold)   # height only, no `distance`
    return len(peaks), y, peaks


def cadence_from_fft(accel_xyz, fs, fmin=0.5, fmax=4.0):
    """Dominant frequency (Hz) of the acceleration magnitude in [fmin, fmax]."""
    mag = np.linalg.norm(accel_xyz, axis=1)
    x = mag - mag.mean()
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / fs)
    band = (f > fmin) & (f < fmax)
    return f[band][np.argmax(X[band])]


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    fs = 100.0                          # assumed; confirm from pilot data
    f = np.linspace(0.01, 6, 1000)
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.axvspan(1.5, 2.5, color="0.9", label="walking pace (1.5-2.5 steps/s)")
    for T in WINDOWS_S:
        ax.plot(f, ma_gain(f, T, fs), label=f"T = {T:.2f} s")
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Gain |H(f)|")
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 1.05)
    ax.set_title("How much each window lets through")
    ax.legend(fontsize=7, ncol=2, loc="upper right")
    fig.tight_layout()
    fig.savefig("ma_frequency_response.png", dpi=200)

    print("Predicted gain at step frequency:")
    for T in WINDOWS_S:
        g = ma_gain(list(CADENCE_HZ.values()), T, fs)
        print(f"  T={T:.2f}s  " + "  ".join(f"{k}:{v:.2f}" for k, v in zip(CADENCE_HZ, g)))
