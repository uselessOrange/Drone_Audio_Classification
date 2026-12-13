# Data acquisition

Part of [[Drone Audio Thesis]].

## Recording protocol

- **Classes and replication:** Start with three models. Aim for multiple independent flights per model and at least two physical units per model; more units give a stronger unseen-unit test. With one unit per model, restrict claims to new flights of those units.
- **Measurement:** Save continuous mono, uncompressed WAV at 48 kHz. Use a windscreen and fixed gain; disable automatic gain and noise suppression where possible. Check clipping and retain originals. Optional synchronized rotor-speed telemetry can validate acoustic features but should not be a classifier input.
- **Controlled conditions:** Start at a quiet open site with a fixed microphone. Repeat steady hover, hover–climb–hover, hover–descent–hover, and approach/recede passes across all classes. Repeat at a small set of recording geometries; vary one factor at a time during the pilot.
- **Generalization conditions:** Repeat a subset in another session or site. Hold out a microphone separately if resources permit. Record drone-free backgrounds for noise characterization and possible later detection work.
- **Metadata:** Record source ID, model, unit, flight/session, site, microphone and gain, propeller configuration, approximate distance and angle, maneuver timestamps, and wind/background conditions.

## Pilot exit criteria

- Plots show which tonal cues repeat across runs, which change during maneuvers, and which disappear in noise.
- The same maneuvers and acquisition settings are represented across classes; model labels are not proxies for location or maneuver.
- Source IDs and labels are present before segmentation. Assign whole source groups to splits before creating overlapping clips or augmentations.
