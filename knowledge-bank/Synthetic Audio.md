# Synthetic audio

Part of [[Drone Audio Thesis]]. Start with a parametric generator to test [[Signal Processing and Features]] and the temporal controls in [[Models Training and Testing]].

## Minimum viable engine

1. Define rotor-speed histories: steady, rising and falling, with modest rotor-to-rotor variation. Initially supply RPM directly. Determine realistic ranges, including any relationship with size and mass, after the pilot; those quantities alone do not determine sound or RPM.
2. Generate phase-continuous blade-passing tones and harmonics plus a shaped broadband component. Vary tonal levels and save ground-truth tracks and generation seeds.
3. Add independent backgrounds and vary signal-to-noise ratio. Then add distance-dependent amplitude and motion-related Doppler. Add directivity or reflections only if comparisons with recordings justify them.
4. Split by underlying synthetic scenario and background before deriving clips. Keep nuisance factors from becoming class shortcuts.

## Validation

- Check that feature extraction recovers known synthetic tone tracks and transitions.
- Assemble low→high and high→low clips from the same segments. The order-free baseline should struggle while an effective temporal model can distinguish them.
- If real data is available, compare simulated and recorded harmonic spacing, prominence and rates of change. Compare real-only training with real-plus-synthetic training on the same locked real test set. Synthetic-only testing does not establish real-world transfer.

Reference: [Heutschi et al., *Synthesis of real world drone signals based on lab recordings*](https://acta-acustica.edpsciences.org/articles/aacus/full_html/2020/06/aacus200056/aacus200056.html), an alternative based on transforming recorded source sounds.
