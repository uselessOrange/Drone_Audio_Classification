"""CPU-only I4/V8 audio pilot. Run with --help for the CLI."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


RATE = 8000
LABELS = ("i4", "v8")
FEATURES = ("peak_hz_mean", "peak_hz_std", "prominence_db_mean", "prominence_db_std")


def analyze(path, low, high, start=0, end=None):
    rate, samples = wavfile.read(path)
    samples = samples[round(start * rate):None if end is None else round(end * rate)]
    samples = samples.astype(float)
    if samples.ndim == 2:
        samples = samples.mean(axis=1)
    if len(samples) < rate / 4 or not np.isfinite(samples).all():
        raise ValueError(f"{path}: need at least 250 ms of finite audio")
    if high >= min(rate, RATE) / 2:
        raise ValueError(f"{path}: search band exceeds available bandwidth")
    divisor = int(np.gcd(RATE, rate))
    samples = signal.resample_poly(samples, RATE // divisor, rate // divisor)
    hz, times, power = signal.spectrogram(
        samples, RATE, window="hann", nperseg=2000, noverlap=1600
    )
    band = (hz >= low) & (hz <= high)
    if band.sum() < 3:
        raise ValueError("Search band must contain at least three frequency bins")
    db = 10 * np.log10(np.maximum(power, np.finfo(float).tiny))
    peaks = np.full(len(times), np.nan)
    prominence = peaks.copy()
    for frame, spectrum in enumerate(db[band].T):
        indices, properties = signal.find_peaks(spectrum, prominence=0)
        if indices.size:
            strongest = np.argmax(spectrum[indices])
            peaks[frame] = hz[band][indices[strongest]]
            prominence[frame] = properties["prominences"][strongest]
    valid = np.isfinite(peaks)
    vector = None
    if valid.any():
        vector = np.array([
            peaks[valid].mean(), peaks[valid].std(),
            prominence[valid].mean(), prominence[valid].std(),
        ])
    return vector, valid.mean(), hz, times + start, db, peaks


def load_manifest(path):
    required = {"audio_path", "label", "engine_source_id", "recording_id",
                "trajectory_group_id", "start_s", "end_s"}
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"Manifest requires: {', '.join(sorted(required))}")
        rows = list(reader)
    if not rows:
        raise ValueError("Empty manifest")
    parents = {}
    groups = {}
    for row in rows:
        if any(not row[key] or not row[key].strip() for key in required):
            raise ValueError("Manifest has a blank required field")
        start, end = float(row["start_s"]), float(row["end_s"])
        if not (np.isfinite(end) and 0 <= start < end):
            raise ValueError("Expected finite segment bounds with 0 <= start < end")
        group = row["trajectory_group_id"]
        groups.setdefault(group, set()).add(row["label"])
        audio = (path.parent / row["audio_path"]).resolve()
        if not audio.is_file():
            raise ValueError(f"Missing audio: {audio}")
        for parent in (audio, ("recording", row["recording_id"])):
            if parents.setdefault(parent, group) != group:
                raise ValueError(f"Parent {parent} spans groups; merge those groups")
    if any(labels != set(LABELS) for labels in groups.values()):
        raise ValueError("Every trajectory group must contain both i4 and v8")
    return rows, groups


def fit(features, labels):
    mean = features.mean(axis=0)
    scale = features.std(axis=0)
    scale[scale == 0] = 1
    standardized = (features - mean) / scale
    centroids = np.stack([standardized[labels == label].mean(axis=0) for label in LABELS])
    return mean, scale, centroids


def predict(features, mean, scale, centroids):
    distance = (((features[:, None, :] - mean) / scale - centroids) ** 2).sum(axis=2)
    return np.asarray(LABELS)[distance.argmin(axis=1)]


def inspect(args, rows, groups):
    import matplotlib.pyplot as plt

    print(json.dumps({"clips": len(rows), "trajectory_groups": sorted(groups)}))
    selected_group = args.group or next(iter(groups))
    if selected_group not in groups:
        raise ValueError(f"Unknown trajectory group: {selected_group}")
    figure, axes = plt.subplots(2, 1, figsize=(9, 7), layout="constrained")
    for label, axis in zip(LABELS, axes):
        row = next(row for row in rows
                   if row["trajectory_group_id"] == selected_group and row["label"] == label)
        _, fraction, hz, times, db, peaks = analyze_row(args, row)
        band = (hz >= args.low) & (hz <= args.high)
        axis.pcolormesh(times, hz[band], db[band], shading="auto")
        axis.plot(times, peaks, ".", color="white", label="Dominant peak")
        if row.get("rpm_path"):
            rpm = np.atleast_1d(np.genfromtxt(
                args.manifest.parent / row["rpm_path"], delimiter=",", names=True
            ))
            axis.plot(times, np.interp(times, rpm["time_s"], rpm["rpm"],
                                      left=np.nan, right=np.nan)
                      * (4 if label == "i4" else 8) / 120, label="Firing frequency")
        axis.set(title=f"{label}: {fraction:.0%} usable frames", xlabel="Recording time (s)",
                 ylabel="Hz", ylim=(args.low, args.high))
        axis.legend()
    figure.savefig(args.output)
    plt.close(figure)


def analyze_row(args, row):
    return analyze(args.manifest.parent / row["audio_path"], args.low, args.high,
                   float(row["start_s"]), float(row["end_s"]))


def evaluate(args, rows, groups):
    if len(groups) < 2:
        raise ValueError("Need at least two independent matched groups; use inspect")
    vectors, fractions = [], []
    for row in rows:
        vector, fraction, *_ = analyze_row(args, row)
        if vector is None:
            raise ValueError(f"No usable peaks: {row['audio_path']} at {row['start_s']} s")
        vectors.append(vector)
        fractions.append(fraction)
    features = np.stack(vectors)
    labels = np.array([row["label"] for row in rows])
    memberships = np.array([row["trajectory_group_id"] for row in rows])
    predictions = np.empty_like(labels)
    for group in groups:
        test = memberships == group
        predictions[test] = predict(features[test], *fit(features[~test], labels[~test]))
    matrix = np.array([[np.sum((labels == actual) & (predictions == predicted))
                        for predicted in LABELS] for actual in LABELS])
    metrics = {
        "labels": LABELS,
        "confusion_matrix": matrix.tolist(),
        "macro_f1": float(np.mean(2 * matrix.diagonal() / (matrix.sum(0) + matrix.sum(1)))),
        "trajectory_groups": len(groups),
        "engine_sources_by_label": {
            label: len({row["engine_source_id"] for row in rows if row["label"] == label})
            for label in LABELS
        },
        "frequency_band_hz": [args.low, args.high],
    }
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "predictions.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([*rows[0], *FEATURES, "usable_frame_fraction", "prediction"])
        for row, vector, fraction, prediction in zip(rows, features, fractions, predictions):
            writer.writerow([*row.values(), *vector, fraction, prediction])
    mean, scale, centroids = fit(features, labels)
    np.savez(args.output / "model.npz", mean=mean, scale=scale, centroids=centroids,
             low=args.low, high=args.high)
    summary = json.dumps(metrics, indent=2)
    (args.output / "metrics.json").write_text(summary + "\n")
    print(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "evaluate"):
        command = commands.add_parser(name)
        command.add_argument("manifest", type=Path)
        command.add_argument("output", type=Path, help="Plot filename or evaluation directory")
        command.add_argument("--low", type=float, default=40)
        command.add_argument("--high", type=float, default=600)
        if name == "inspect":
            command.add_argument("--group")
    command = commands.add_parser("predict")
    command.add_argument("model", type=Path)
    command.add_argument("audio", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "predict":
            with np.load(args.model, allow_pickle=False) as model:
                vector, fraction, *_ = analyze(args.audio, float(model["low"]), float(model["high"]))
                if vector is None:
                    raise ValueError("No usable peaks")
                label = predict(vector[None, :], model["mean"], model["scale"], model["centroids"])[0]
            print(json.dumps({"label": label, "usable_frame_fraction": fraction}))
        else:
            if not 0 < args.low < args.high < RATE / 2:
                raise ValueError(f"Expected 0 < low < high < {RATE / 2:g} Hz")
            rows, groups = load_manifest(args.manifest)
            operation = inspect if args.command == "inspect" else evaluate
            operation(args, rows, groups)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
