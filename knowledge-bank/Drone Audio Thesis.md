# Drone audio thesis

**Research question:** Does the order of acoustic changes improve recognition of known drone models on unseen recordings, and what is the simplest model that captures that improvement?

Start with offline, mono clips containing one audible drone. The target is the drone **model**, not the identity of the individual aircraft. Continuous detection and unknown-model rejection are separate experiments.

**Success criterion:** Target macro-F1 ≥ 0.90 on a locked test set. Report per-class results and uncertainty across independent flights or units. A result on synthetic audio establishes performance within the simulator only.

## Knowledge bank

- [[Data Acquisition]] — recording setup, environments, metadata and pilot.
- [[Signal Processing and Features]] — time–frequency settings and acoustic measurements.
- [[Models Training and Testing]] — baselines, experiment controls and selection criteria.
- [[Synthetic Audio]] — minimum viable simulator and validation.
- [[Simple Audio Classification Pilot]] — public datasets and the first real-audio experiment.

## Execution order

1. Run the recording pilot and verify that tonal features are measurable.
2. Compare order-free and ordered summaries on identical splits.
3. Test a small temporal CNN and a spectrogram CNN on those same splits.
4. Use synthetic clips to validate feature extraction and temporal sensitivity. Evaluate augmentation only against a locked real test set if available.

**Repository inspiration:** The Python `vowel_classifier.py` nearest-centroid workflow provides a baseline pattern. MATLAB’s `feature_vector_V2.m` provides a framed cepstral example. Their vowel-specific settings are not drone defaults; retain frame timestamps and check whether quiet-frame filtering removes useful transitions.
