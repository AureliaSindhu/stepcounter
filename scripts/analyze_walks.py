"""Analyze phyphox walking recordings for the EECS 50 step-counter project.

Put the exported CSV files in data/, named like
    practice_20.csv                      one practice walk (number = its true step count)
    slow_1.csv  normal_1.csv  fast_1.csv  the trials (speed_trialnumber)
Each trial is assumed to be 40 steps. If a walk had a different true count,
list it in data/true_counts.csv with columns  file,true_steps

Run:   python analyze_walks.py              (or --data DIR --out DIR)
Writes results/results.csv and three figures into results/.
"""
import argparse
import csv
import re
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

from step_counter import WINDOWS_S, cadence_from_fft, count_steps, ma_gain, moving_average

DEFAULT_STEPS = 40
SPEEDS = ["slow", "normal", "fast"]
STEP_BAND_HZ = (1.2, 3.2)   # search for the step rate here, so the stride peak (~1 Hz) is skipped
LABEL = ""                  # prefix for figure titles, e.g. "SIMULATED: "


def load_phyphox(path):
    """Read a phyphox CSV and return (fs, accel Nx3) on a uniform time grid."""
    with open(path, newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        rows = list(csv.reader(fh, csv.Sniffer().sniff(sample, delimiters=",;\t")))
    header = [h.strip().lower() for h in rows[0]]
    data = np.array([[float(v.replace(",", ".")) for v in r] for r in rows[1:] if r], dtype=float)

    def col(pattern):
        for i, h in enumerate(header):
            if re.search(pattern, h):
                return i
        raise ValueError(f"{path.name}: no column matching {pattern!r} in {header}")

    t = data[:, col(r"time")]
    xyz = data[:, [col(rf"(^|\s){a}(\s|\(|$)") for a in "xyz"]]

    dt = np.diff(t)
    fs = 1 / np.median(dt)
    jitter = np.std(dt) / np.median(dt)
    t_uniform = np.arange(t[0], t[-1], 1 / fs)       # resample in case timestamps are uneven
    xyz = np.column_stack([np.interp(t_uniform, t, xyz[:, k]) for k in range(3)])
    return fs, xyz, jitter


def calibrate_threshold(path, true_steps):
    """Threshold = half the median height of the true_steps tallest peaks (light smoothing)."""
    fs, xyz, _ = load_phyphox(path)
    _, y, peaks = count_steps(xyz, fs, WINDOWS_S[0], threshold=None)
    heights = np.sort(y[peaks])[::-1][:true_steps]
    return 0.5 * np.median(heights)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--label", default="", help='prefix for figure titles, e.g. "SIMULATED"')
    args = ap.parse_args()
    global LABEL
    LABEL = f"{args.label}: " if args.label else ""
    data, out = Path(args.data), Path(args.out)
    out.mkdir(exist_ok=True)

    true_counts = {}
    if (data / "true_counts.csv").exists():
        with open(data / "true_counts.csv", newline="") as fh:
            true_counts = {r["file"]: int(r["true_steps"]) for r in csv.DictReader(fh)}

    practice = sorted(data.glob("practice_*.csv"))
    if not practice:
        raise SystemExit("Need a practice walk named practice_<steps>.csv in " + str(data))
    practice_steps = int(re.search(r"practice_(\d+)", practice[0].stem).group(1))
    threshold = calibrate_threshold(practice[0], practice_steps)
    print(f"Threshold from {practice[0].name}: {threshold:.3f} m/s^2")

    trials = sorted(p for p in data.glob("*.csv")
                    if re.fullmatch(rf"({'|'.join(SPEEDS)})_\d+", p.stem))
    if not trials:
        raise SystemExit("No trial files like slow_1.csv found in " + str(data))

    rows, signals = [], {}
    for p in trials:
        speed = p.stem.split("_")[0]
        fs, xyz, jitter = load_phyphox(p)
        steps = true_counts.get(p.name, DEFAULT_STEPS)
        cadence = cadence_from_fft(xyz, fs, *STEP_BAND_HZ)
        signals[p.stem] = (fs, xyz, cadence)
        for T in WINDOWS_S:
            n, _, _ = count_steps(xyz, fs, T, threshold)
            rows.append(dict(file=p.name, speed=speed, fs_hz=round(fs, 1),
                             timestamp_jitter=round(jitter, 3), cadence_hz=round(cadence, 2),
                             window_s=T, predicted_gain=round(float(ma_gain([cadence], T, fs)[0]), 2),
                             true_steps=steps, counted=n, error=n - steps))

    with open(out / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print(f"\nSample rate ~{rows[0]['fs_hz']} Hz, timestamp jitter {rows[0]['timestamp_jitter']:.1%}")
    print("\nMean count error (counted - true) per window:")
    print("speed    cadence  " + "  ".join(f"T={T:.2f}s" for T in WINDOWS_S))
    for s in SPEEDS:
        r = [x for x in rows if x["speed"] == s]
        if not r:
            continue
        cad = np.mean([x["cadence_hz"] for x in r])
        errs = [np.mean([x["error"] for x in r if x["window_s"] == T]) for T in WINDOWS_S]
        print(f"{s:<8} {cad:5.2f} Hz " + "  ".join(f"{e:+7.1f}" for e in errs))

    plot_error_vs_window(rows, out / "error_vs_window.png")
    plot_example(signals, threshold, out / "example_trace.png")
    plot_spectra(signals, out / "spectra.png")
    print(f"\nWrote {out/'results.csv'} and figures to {out}/")


def plot_error_vs_window(rows, path):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax2 = ax.twinx()
    for s, color in zip(SPEEDS, ["tab:blue", "tab:orange", "tab:red"]):
        r = [x for x in rows if x["speed"] == s]
        if not r:
            continue
        errs = [[x["error"] for x in r if x["window_s"] == T] for T in WINDOWS_S]
        mean = [np.mean(e) for e in errs]
        lo = [m - min(e) for m, e in zip(mean, errs)]
        hi = [max(e) - m for m, e in zip(mean, errs)]
        ax.errorbar(WINDOWS_S, mean, yerr=[lo, hi], marker="o", capsize=3, color=color, label=s)
        gain = [np.mean([x["predicted_gain"] for x in r if x["window_s"] == T]) for T in WINDOWS_S]
        ax2.plot(WINDOWS_S, gain, ls="--", color=color, alpha=0.5)
    ax.axhline(0, color="0.6", lw=0.8)
    ax.set_xlabel("Moving-average window T (s)")
    ax.set_ylabel("Count error (steps)")
    ax2.set_ylabel("Predicted gain at step rate (dashed)")
    ax2.set_ylim(0, 1.05)
    ax.legend(title="speed", fontsize=8)
    ax.set_title(LABEL + "Count error vs. smoothing window")
    fig.tight_layout()
    fig.savefig(path, dpi=200)


def plot_example(signals, threshold, path, seconds=5.0):
    """Five seconds of the fastest trial: raw, light and heavy smoothing, with peaks."""
    import matplotlib.pyplot as plt
    name = next((k for k in signals if k.startswith("fast")), next(iter(signals)))
    fs, xyz, _ = signals[name]
    mag = np.linalg.norm(xyz, axis=1)
    x = mag - mag.mean()
    mid, half = len(x) // 2, int(seconds * fs / 2)
    sl = slice(mid - half, mid + half)
    t = np.arange(len(x))[sl] / fs
    panels = [("raw", x), (f"T = {WINDOWS_S[0]:.2f} s", moving_average(x, WINDOWS_S[0], fs)),
              (f"T = {WINDOWS_S[3]:.2f} s", moving_average(x, WINDOWS_S[3], fs))]
    fig, axes = plt.subplots(3, 1, figsize=(7, 5.5), sharex=True)
    for ax, (label, y) in zip(axes, panels):
        peaks, _ = find_peaks(y[sl], height=threshold)
        ax.plot(t, y[sl], lw=0.9)
        ax.plot(t[peaks], y[sl][peaks], "rv", ms=5, label=f"{len(peaks)} peaks counted")
        ax.axhline(threshold, color="0.5", ls=":", lw=0.8)
        ax.set_ylabel("m/s²")
        ax.set_title(label, fontsize=9, loc="left")
        ax.legend(fontsize=7, loc="upper right")
    axes[-1].set_xlabel("Time (s)")
    fig.suptitle(f"{LABEL}{name}: same 5 s with different smoothing", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)


def plot_spectra(signals, path):
    """FFT of the acceleration magnitude for one trial per speed."""
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.4))
    for s in SPEEDS:
        name = next((k for k in signals if k.startswith(s)), None)
        if name is None:
            continue
        fs, xyz, cadence = signals[name]
        mag = np.linalg.norm(xyz, axis=1)
        x = mag - mag.mean()
        X = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        f = np.fft.rfftfreq(len(x), 1 / fs)
        keep = f < 6
        line, = ax.plot(f[keep], X[keep] / X[keep].max(), lw=0.9, label=f"{name} (step rate {cadence:.2f} Hz)")
        ax.axvline(cadence, color=line.get_color(), ls=":", lw=0.8)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Normalized |X(f)|")
    ax.set_title(LABEL + "Spectrum of acceleration magnitude")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=200)


if __name__ == "__main__":
    main()
