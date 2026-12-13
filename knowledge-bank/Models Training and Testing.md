# Models, training and testing

Part of [[Drone Audio Thesis]]. Use the inputs defined in [[Signal Processing and Features]].

| Model | Input | Question |
|---|---|---|
| A: nearest centroid or regularized logistic regression | Clip means and standard deviations | How well does an order-free classifier work? |
| B: regularized logistic regression | The same summaries in first, middle and final thirds | Is coarse temporal order enough? |
| C: small 1D CNN | Full frame-feature sequence | Do learned local transitions help? Preserve coarse time positions before prediction. |
| D: small 2D CNN | Linear-frequency log-power spectrogram | Did the handcrafted features omit useful information? |

## Training protocol

- Use identical source-group splits and matched clips for all models. Keep all derivatives of a source together. Reserve physical units for an unseen-unit test where possible.
- Fit scaling and other learned preprocessing on training data. Select feature settings and hyperparameters on grouped validation data. For CNNs, start with cross-entropy, AdamW and early stopping on validation macro-F1.
- Check balance by flights and units as well as by clips. Add gain and training-only background mixing one at a time. Treat pitch augmentation cautiously because it can alter class cues.
- Record seeds and split manifests. Plot learning curves against independent flights or units.

## Evaluation

- Report macro-F1, per-class precision and recall, confusion matrices, and flight- or unit-level uncertainty. Report input duration separately from processing and inference time.
- Compare held-out flights, unseen units, steady versus transition clips, and held-out site, microphone or maneuver when available.
- Compare A/B/C to isolate timing with shared features. As a control, train and evaluate the same temporal architecture on block-permuted sequences that preserve some local structure.
- Choose the simplest qualifying model on validation. Define an acceptable performance margin in advance (e.g., two macro-F1 points if the data can resolve it). Confirm once on the locked test set. A point estimate of 0.90 with wide uncertainty is not strong evidence that the target is consistently met.
