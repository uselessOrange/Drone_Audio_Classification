# I4 vs. V8 pilot runbook

Part of [[Simple Audio Classification Pilot]] and [[Drone Audio Thesis]].

## What this experiment measures

Can four simple audio features distinguish two synthetic engine sources on a maneuver held out of training? The [Procedural Engine Sounds demo](https://rdoerfler.github.io/procedural-engine-sounds-page/) renders the same control trace through different engine configurations. This run uses set A (inline-four) and set B (V8 SUV), with gearshift, overrun and neutral tip-in as the three held-out groups. The dataset is CC BY-NC 4.0.

## Reproduce the demo run

Run from the workspace root. Python uses the shared sandbox environment with NumPy, SciPy and Matplotlib. FFmpeg and curl are needed only for this download/conversion step. No GPU is required.

```sh
mkdir -p engine-demo
(
  set -e
  cd engine-demo
  for engine in A B; do
    for clip in 330 439 432; do
      stem="${engine}_${clip}"
      curl -fLSs "https://rdoerfler.github.io/procedural-engine-sounds-page/assets/clips/${stem}.m4a" \
        -o "${stem}.m4a"
      ffmpeg -nostdin -v error -n -i "${stem}.m4a" -ac 1 -t 5 "${stem}.wav"
    done
  done
)
```

Save the following as `engine-demo/manifest.csv`:

```csv
audio_path,label,engine_source_id,recording_id,trajectory_group_id,start_s,end_s
A_330.wav,i4,A,A_330,gearshift,0,5
B_330.wav,v8,B,B_330,gearshift,0,5
A_439.wav,i4,A,A_439,overrun,0,5
B_439.wav,v8,B,B_439,overrun,0,5
A_432.wav,i4,A,A_432,tip-in,0,5
B_432.wav,v8,B,B_432,tip-in,0,5
```

```sh
~/Code/sandbox/venv/bin/python engine_pilot.py inspect engine-demo/manifest.csv engine-demo/gearshift.png --group gearshift
~/Code/sandbox/venv/bin/python engine_pilot.py evaluate engine-demo/manifest.csv engine-demo/results
~/Code/sandbox/venv/bin/python engine_pilot.py predict engine-demo/results/model.npz engine-demo/B_330.wav
```

Repeat `inspect` with `--group overrun` and `--group tip-in` and distinct output filenames to see the errors. The `predict` command above checks that the saved model can be loaded; its input was seen by the final model, so it is not an independent test.

## How it works

1. Slice each WAV using the manifest times, average audio channels if needed, and resample to 8 kHz. Compute a Hann-windowed log-power spectrogram with 250 ms frames and a 50 ms hop.
2. Within the default 40–600 Hz band, find the strongest local spectral peak in each frame and measure its prominence in dB. Ignore frames with no local peak. A clip with no usable frames causes evaluation to fail rather than disappearing from the results.
3. Summarize peak frequency and prominence by their means and standard deviations. The usable-frame fraction is recorded for diagnosis, not used as a model feature.
4. Hold out one trajectory group at a time. Standardize features using the training groups, compute one centroid per class, and predict the closer centroid by Euclidean distance.
5. Save held-out predictions in `predictions.csv` and aggregate scores in `metrics.json`. Fit `model.npz` separately using all manifest clips for later single-WAV prediction.

## Protocol, step by step

### 1. Build a matched comparison

For each maneuver, select the I4 and V8 renders of the same control trace. RPM and load change the sound even when the engine stays the same. Matching the trace reduces the chance that the model simply learns that one label tends to occur at higher RPM or under heavier load. The demo page identifies the matched maneuvers; for new data, check the RPM and torque curves rather than relying on similar filenames. The engine source ID records which engine generated the sound; the trajectory group ID records which examples must travel together during evaluation. They serve different purposes.

### 2. Prepare equivalent audio inputs

Decode the preview clips to WAV, mix the audio channels to mono, and take the first five seconds of each render. The same start and duration keep the comparison on the same part of the maneuver. When adapting this to shorter clips, use the shared available duration and record it in the manifest. For the four-channel release WAVs, separate RPM and torque **before** mixing the audio channels. Resampling to 8 kHz gives every clip the same frequency grid; it is sufficient for the baseline's 40–600 Hz search band, not a claim that higher frequencies are uninformative.

### 3. Measure sound frame by frame

A single spectrum for the entire clip would blur changes during a gearshift or a ramp. Instead, take a 250 ms slice, taper its ends with a Hann window to reduce spectral leakage, estimate its power by frequency, and advance by 50 ms. A five-second clip gives 96 complete frames, with frequency bins 4 Hz apart. Convert power to decibels for peak measurement and plotting. Within the search band, select the highest local peak; its **prominence** measures how far it stands above the surrounding spectral valleys, not how loud the whole recording is. If a frame has no local peak, omit it from the summaries and count it as unusable. If all frames are unusable, stop rather than silently removing the clip from the evaluation.

### 4. Inspect what the peak is tracking

Use `inspect` to compare the spectrogram and tracked peaks for both clips in a group. With optional synchronized RPM data, overlay the nominal firing frequency: a four-stroke cylinder fires once every two revolutions, so the calculation is `cylinders × RPM / 120`. At 3,000 RPM this is 100 Hz for I4 and 200 Hz for V8. The tracked peak can instead be a harmonic or another strong component; the formula is a diagnostic reference, not a classification rule. The published demo run used the audio-only previews and did not verify either error against RPM. Use development clips to choose any revised search band, then freeze it before scoring new groups.

### 5. Turn each clip into four numbers

Average the usable peak frequencies and compute their standard deviation; do the same for prominence. The means describe typical peak location and strength, and the standard deviations describe how much those measurements vary within the clip. These summaries deliberately discard order: reversing the same feature frames would produce the same vector. That makes this an order-free baseline, not a test of whether temporal order helps. RPM, torque, and the usable-frame fraction are not classifier inputs.

### 6. Fit and score without sharing a maneuver across the split

For the gearshift fold, train on the four overrun and tip-in clips and predict the two gearshift clips. Repeat with overrun held out, then with tip-in held out. In each fold, subtract the training mean and divide by the training standard deviation for each feature, so a difference measured in Hz does not automatically dominate one measured in dB. Apply that same transform to the held-out clips. Compute each class centroid by averaging its standardized training vectors and choose the closer centroid for each held-out clip. Do not use held-out examples to set the scaler or centroids. Keep derived clips from the same recording in one group; otherwise, near-duplicates can make the score look better than it is.

### 7. Read the outputs and decide what to test next

Each clip receives one out-of-fold prediction in `predictions.csv`. Read the confusion matrix by true class (rows) and predicted class (columns). Macro-F1 averages the two class F1 scores equally; with six clips, report the count and maneuver-level mistakes alongside it. `model.npz` contains a separate model refitted on all six clips for use with `predict`; its answers on those clips are not held-out results. Inspect the two errors before changing features, then assess any changes on fresh matched trajectories. A claim about unseen engines would need independent sources per class and an engine-source holdout, which the current CLI does not perform.

## Results

| Held-out maneuver | I4 clip prediction | V8 clip prediction |
|---|---|---|
| Gearshift | I4 | V8 |
| Overrun | I4 | I4 (error) |
| Neutral tip-in | V8 (error) | V8 |

**4/6 correct; macro-F1 0.67.** The confusion matrix, with true labels as rows and predicted labels as columns in I4/V8 order, was `[[2, 1], [1, 2]]`. All six clips had a usable peak in every frame. A usable peak can still be the wrong harmonic.

Only three matched groups and one engine source per class were evaluated. The score describes held-out maneuvers for these two simulator sources; it does not estimate performance on real recordings or unseen engines.

## Using full-release clips or adding data

- **Extract the audio channels first.** The full release uses four-channel WAVs: channels 1–2 are audio, channel 3 is RPM divided by 10,000, and channel 4 is torque divided by 1,000. The pilot averages WAV channels, so passing a raw four-channel WAV would mix control annotations into the classifier input. The website's demo audio used above does not require this extraction.
- **Use RPM for inspection only.** Export an optional `rpm_path` CSV with ascending `time_s,rpm` values on the original recording timeline. `inspect` overlays the nominal four-stroke firing frequency (`cylinders × RPM / 120`) on the observed peaks. Check whether each error follows the fundamental, a harmonic, or neither.
- **Group by shared trajectories and recording ancestry.** Put matched class examples, all segments from a parent recording, and any repeated renders of the same trajectory in the same group. Keep recording IDs globally unique. The CLI checks that both classes appear in every group and that the same path or recording ID does not span groups; verify RPM/load matching and shared provenance when creating the manifest.
- **Keep new evaluation independent.** Freeze the search band and feature settings using development data. Treat these six demo clips as development examples once their results inform changes. To measure generalization across cylinder layouts, use multiple independent engine sources per class and hold out entire sources; the current CLI holds out trajectories only.
