# Signal processing and features

Part of [[Drone Audio Thesis]]. Inputs come from [[Data Acquisition]].

## Processing

1. Check clipping, dropouts and labels. Keep a minimally processed reference. Resample with anti-aliasing only after inspecting pilot spectra.
2. Start with a linear-frequency log-power STFT. Compare Hann windows of 100–150 ms for changes and roughly 500 ms for narrow tones, with a 25–50 ms hop. Window duration governs time–frequency resolution; clip duration governs context.
3. Start with 5-second clips and compare 1 and 10 seconds. Compare a broad frequency band with a validation-selected crop, and fixed-reference power with clip-relative normalization. Try log-Mel compression only after checking whether narrow lines are useful.
4. Keep timestamps and record settings. Check whether suppressing quiet frames or denoising damages transitions.

## Frame-level acoustic measurements

| Measurement | Interpretation and limitation |
|---|---|
| Harmonic spacing and confidence | Candidate blade-passing frequency, \(B \cdot \mathrm{RPM}/60\) for a rotor with \(B\) blades. The strongest peak may be a harmonic; validate where telemetry exists. |
| Tonal prominence and band-energy ratios | Describe harmonic versus broadband energy. Check dependence on site and microphone. |
| Harmonic-band spread | Proxy for nearby tones when individual rotors cannot be resolved. |
| Frequency and energy slopes, transition duration | Describe changes during maneuvers; motion-induced Doppler and changing RPM can both shift pitch. |
| Optional cepstral coefficients | Compact spectral-envelope baseline. Compare with and without them. |

Start with spacing, confidence, prominence, spread and a few band-energy ratios. Flag weak estimates as missing rather than encoding an apparent low pitch. Treat size, mass, airspeed and RPM as latent variables unless independently measured.
