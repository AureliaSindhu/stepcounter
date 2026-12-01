# Step Counter: Predicting Errors from Moving-Average Frequency Response

Phones count steps by finding bumps in the accelerometer signal. They smooth the signal first, and how much smoothing they use changes the count. This project uses **frequency response** to predict when a moving-average filter will make a step counter miss or add steps, then tests the prediction.

## What's inside

- `step_counter_project.ipynb`: the main notebook (start here)
- `scripts/`: the same code as plain Python files
- `simulated_data/`: simulated walks used for the current results
- `figures/`: the figures used in the report

## How to run

You need Python 3 with `numpy`, `scipy` and `matplotlib`.

```bash
pip install numpy scipy matplotlib jupyter
jupyter notebook step_counter_project.ipynb
```

Then choose **Run → Run All Cells**. Figures are saved in `figures/`.

Or run the analysis script instead:

```bash
cd scripts && python3 analyze_walks.py --data ../simulated_data --out ../results
```

## Using real recordings

1. Record walks with the free [phyphox](https://phyphox.org) app ("Acceleration without g"), phone in your front pocket.
2. Export each walk as CSV and name it `practice_20.csv`, `slow_1.csv`, `normal_1.csv`, `fast_1.csv`, and so on.
3. Put the files in a `data/` folder.
4. In the notebook (Part 4), change `DATA_DIR` to `Path("data")` and run again.

## Note

The current results use **simulated** walks, built from published walking data (step rate and step-timing variation). Real recordings are in progress.
