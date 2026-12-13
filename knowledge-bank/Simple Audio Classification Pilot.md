# Simple audio classification pilot

Part of [[Drone Audio Thesis]]. Start with real **helicopter vs. engine** clips; use matched synthetic **I4 vs. V8** clips for a follow-up with RPM ground truth.

## Public datasets

| Dataset | Use |
|---|---|
| [ESC-50](https://github.com/karolpiczak/ESC-50) | Real-audio pilot: 40 five-second clips each for `helicopter` and `engine`, with source-aware folds. The generic engine class has no cylinder-layout labels. Full dataset: CC BY-NC. |
| [Procedural Engine Sounds](https://rdoerfler.github.io/procedural-engine-sounds-page/) | Matched I4/I6/V8 renders with synchronized RPM and torque. Start with the individual examples rather than the full release. |
| [AeroSonicDB](https://zenodo.org/records/10215080) | Real aircraft recordings with engine-type and session metadata; candidate for turboprop vs. turbofan. |
| [DroneAudioDataset](https://github.com/saraalemadi/DroneAudioDataset) | Drone classification follow-up. Check research-use terms and keep augmentations with their source recordings. |

## End-to-end protocol

1. **Acquisition:** Select the 80 ESC-50 clips and keep filename, class, source ID and official fold. Listen for recording-condition differences before interpreting the result.
2. **Processing:** Use the full mono clips. Compute a Hann-windowed log-power spectrogram with 250 ms windows and a 50 ms hop. Inspect plots before cropping frequencies. Skip denoising and augmentation at first.
3. **Features:** Extract the dominant low-frequency peak, peak prominence and three relative band-energy values per frame. Treat the peak as an acoustic measurement rather than assumed RPM.
4. **Models:** Model A uses whole-clip means and standard deviations. Model B computes the same statistics separately for the first, middle and final thirds. Both use standardized Euclidean nearest-centroid classification.
5. **Training:** Rotate through the five official folds. Fit the scaler and centroids on four folds and predict the fifth. Fix settings up front or tune only in an inner validation split.
6. **Testing:** Report out-of-fold macro-F1, a confusion matrix and the score difference. Train and evaluate a timing control with randomized thirds. Keep Model A if timing does not help.
7. **Synthetic control:** Compare low→high and high→low using identical segments in different orders. Hold out frequency pairs. Start with reordered feature frames, then repeat on generated waveforms; pooled features should lose the order while ordered summaries should recover it.

## I4 vs. V8 follow-up

See [[I4 vs V8 Pilot Runbook]] for the exact demo inputs, reproduction steps, and held-out results.

The I4/V8 pilot can run first using `engine_pilot.py` at the workspace root. It requires NumPy, SciPy and Matplotlib in the shared sandbox environment.

Prepare a CSV with `audio_path,label,engine_source_id,recording_id,trajectory_group_id,start_s,end_s` and optional `rpm_path`. Paths are relative to the manifest; labels are `i4` and `v8`. Use globally unique recording IDs. The optional RPM CSV must have ascending recording-relative `time_s` and `rpm` columns. Verify RPM and load matching before assigning groups; the script checks labels and recording boundaries, not physical matching.

```sh
~/Code/sandbox/venv/bin/python engine_pilot.py inspect manifest.csv pair.png
~/Code/sandbox/venv/bin/python engine_pilot.py evaluate manifest.csv results
~/Code/sandbox/venv/bin/python engine_pilot.py predict results/model.npz clip.wav
```

Use `inspect --group GROUP` to view a specific pair. Freeze the frequency band (`--low` and `--high`, defaults 40–600 Hz) on development material before evaluation. `evaluate` needs at least two matched groups and writes out-of-fold predictions, metrics, and a separate model fitted on all manifest clips. `predict` expects an already segmented WAV. Frames with no local spectral peak are omitted; a clip with no usable frames fails evaluation rather than being silently dropped.

Match RPM trajectories across engines and keep all renders of each trajectory in the same split. Use audio only for classification and use RPM afterward to verify features. Four-stroke nominal firing frequency is cylinder count × RPM / 120: at 3,000 RPM, 100 Hz for an I4 and 200 Hz for a V8. Peak frequency alone is ambiguous across arbitrary RPMs. A score on these renders tests the supplied source signatures on held-out maneuvers; generalization to unseen engines requires independent examples per layout.
