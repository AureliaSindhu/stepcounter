# Progress report (Week 8): plan

## 1. Record the data (~30–40 min)

**Setup**
- Install **phyphox** (free). Open **"Acceleration (without g)"**.
- Phone in your **front pants pocket**, screen facing your leg, top of phone pointing up. Use the same pocket and orientation every time.
- Metronome app in your earbuds: **90 bpm** (slow), **120 bpm** (normal), **150 bpm** (fast). Take one step per beat.
- Pick a flat, straight route (a hallway works).

**Each recording**
1. Press ▶ in phyphox and put the phone in your pocket.
2. Stand still for ~3 s.
3. Walk exactly the planned number of steps, counting out loud (or have someone film your feet).
4. Stand still for ~3 s, take the phone out and press ⏸.
5. Export: ⋮ → **Export Data** → **CSV (Comma, decimal point)**. AirDrop or email the zip to your laptop and take the `Raw Data.csv` out of it.
6. Rename the file and put it in `eecs50_proposal/data/`.

**Files to record**

| File name | What | Steps |
|---|---|---|
| `practice_20.csv` | any normal pace (used to set the threshold) | 20 |
| `slow_1.csv`, `slow_2.csv`, `slow_3.csv` | 90 bpm | 40 |
| `normal_1.csv`, `normal_2.csv`, `normal_3.csv` | 120 bpm | 40 |
| `fast_1.csv`, `fast_2.csv`, `fast_3.csv` | 150 bpm | 40 |

If you lose count and a walk was not exactly 40 steps, either redo it or write the real count in `data/true_counts.csv`:

```
file,true_steps
fast_2.csv,41
```

**Short on time?** Record the practice walk plus one walk at each speed (`slow_1`, `normal_1`, `fast_1`). That's enough for the progress report, and you can add trials 2–3 for the final report.

## 2. Run the analysis

```bash
cd scripts && python3 analyze_walks.py --data ../data --out ../results
```

It prints the sample rate and a table of count errors, and saves the following to `results/`:
- `results.csv`: every trial × every window (counted steps, error, measured step rate, predicted gain)
- `error_vs_window.png`: main result (count error vs. window, one line per speed, predicted gain dashed)
- `example_trace.png`: 5 s of fast walking, raw vs. light vs. heavy smoothing, with counted peaks marked
- `spectra.png`: FFT of each speed, with the measured step rate marked

## 3. What goes in the progress report

Same template as the proposal. Update every section:

| Section | What to change from the proposal |
|---|---|
| 1. Background | Mostly the same. Fix anything the grader commented on. |
| 2. Problem definition | Add the real sample rate and the three metronome speeds. |
| 3. Methods | **Must** include a picture of key code (e.g. `moving_average` and `count_steps` in `step_counter.py`) and explain it. Mention how the threshold is set from the practice walk. Upload the code. |
| 4. Results | **Must** include figures and explain them: `error_vs_window.png`, `example_trace.png`, `spectra.png`. Say where the measurements match the predicted gain and where they don't. |
| 5. Discussion | Was the prediction right? What surprised you? What's next: Nam's IIR comparison, more trials, other phone positions. |
| 6. People | Update what each person has actually done so far. |

**Nam's part:** Nam should run the same recordings through a first-order IIR smoother, `y[n] = a·y[n−1] + (1−a)·x[n]`, so the report has his comparison too. He can reuse `load_phyphox` and the data files.

## 4. Thing to watch

The counting threshold is fixed, set from the practice walk with light smoothing. Heavy smoothing shrinks the bumps, so with long windows **every** bump can fall below the threshold and the count drops to 0. That would make 0.3–0.5 s all look the same. If that happens with the real data, it's worth reporting, because it's exactly the gain loss the frequency response predicts. It also suggests a second test: scale the threshold to each smoothed signal, which would show whether the steps disappear or only shrink.
