# Raw per-image detection scores

This directory holds the per-image raw scores and the derived interval files
behind the confidence intervals reported in the manuscript. The point of
releasing them is that **every interval in the paper can be recomputed from
these files without retraining** — the bootstrap reads raw scores, resamples by
image, and recomputes the FROC threshold inside each resample.

```bash
python bootstrap_ci.py runs/scores_unet_s0.json
python bootstrap_ci.py --compare runs/scores_plain_s0.json runs/scores_unet_s0.json
python seed_pooled_ci.py --a 'runs/scores_plain_s*.json' \
                         --b 'runs/scores_unet_s*.json' --B 3000
```

`scores_*.json` groups scores **by image**, which is what makes the three
statistical rules in the paper enforceable: resample by image (not by nodule),
recompute the threshold inside each resample, and pair two configurations on
identical image indices.

## What maps to which table

Numbers refer to the second revision. *Env* is the software environment that
produced the runs (1 = original machine, 2 = rebuilt machine; both PyTorch
2.5.1 for CUDA 12.1, details in the Reproducibility section of the paper).

| Files | Configuration | Table | Env |
|---|---|---|---|
| `scores_ctl_{plain,bone}_d10_s0..15` | RAD-DINO, both arms from one script, dropout 0.1, sixteen seeds | 1, 2, 3, 4, 8, 9 | 2 |
| `scores_ctl_{plain,bone}_d0_s0..4` | the same without dropout | 2 | 2 |
| `scores_ctl_loocv_{plain,bone}` | the matched contrast, leave-one-out | 1 | 2 |
| `matched_analysis` | every number of the matched contrast | 1, 2, 3, 4, 7, 8, 9 | - |
| `scores_plain_s0..4`, `scores_unet_s0..4` | **initial** RAD-DINO contrast, heads unmatched: no dropout in `plain`, 0.1 in `unet` | 1, 3 (lower) | 1 |
| `scores_loocv_*` | initial contrast, leave-one-out, heads unmatched | 1 | 1 |
| `scores_tol{A,B}_s*` | initial tolerance sweep, heads unmatched, A = 3-channel, B = + bone suppression | 1 | 2 |
| `seed_pooled_ci`, `twolevel_ci`, `protocol_heterogeneity`, `ci_compare_plain_sN_vs_unet_sN` | statistics of the initial contrast | 1, 3 (lower) | - |
| `scores_resnet2_{base,bs}_s0..15` | ResNet-34, corrected code, sixteen seeds | 5, 6 | 2 |
| `scores_resnet_{base,bs}_s0..4` | ResNet-34, initial run with both defects | 5 (lower) | 1 |
| `twolevel_resnet2_rng*` | two-level bootstrap, ResNet-34 | 6 | - |
| `scores_unet_{thay,chuathay}_s0..4` | suppression network that saw / did not see the image | 1, 7 | 2 |
| `scores_aug3_{none,geo,int,both,bothall,bug}_s0..4` | corrected augmentation contrast, then defects put back | 10 | 2 |
| `scores_bugmis_s0..4` | the same with deliberate target mispairing | 10 | 2 |
| `scores_pub_s0..4`, `scores_pub_s42` | initial cache rerun | 10 (lower) | 2 |
| `scores_unet_kfold`, `scores_unetaug_kfold` and their `ci_compare` | initial single-run augmentation contrast (withdrawn) | 10 (last row) | 1 |
| `scores_aug2_*` | earlier pass with transforms that cannot be regenerated | text of 4.8 | 2 |
| `scores_mis_s0..4` | mispairing at the matched step budget | Online Resource 2, section 3 | 2 |
| `scores_ft_noaug`, `scores_ft_aug` | partial fine-tuning | Online Resource 2, S1 | 1 |
| `label_probe_features_{aug,fx_gi,fx_bug,fx_bugmis}` | probe peaks and stored labels (initial / corrected / first two defects / corrupted cache) | Online Resource 2, S2 | 2 |
| `scores_vindr*` | VinDr-CXR, bone-suppressed detector, by box margin | 11, 12, 13 | 1 |
| `scores_plain_m14`, `scores_plain_m21` | VinDr-CXR, 3-channel detector | 12 | 2 |
| `ci_compare_plain_m14_vs_vindr_m14` | external channel contrast at the matched margin | 12 | - |
| `vindr_strat_ci`, `vindr_regression`, `vindr_crosstab_ci` | VinDr stratification, regression, cross-tabulation | 13, 14, 15 | - |
| `vindr_fix9_peaks` | detector peaks on the nine VinDr-CXR images whose polarity was wrong in R1, before and after correction (`vindr_fix9.py`, merged into the external score files by `vindr_fix9_merge.py`) | 11-15 | - |
| `raddino_overlap` | search of the RAD-DINO image list for JSRT and VinDr-CXR | Related Work | - |

`python matched_analysis.py` recomputes every number of the matched contrast. Table 8 also
needs the scores re-matched at five tolerances by `jsrt_tolerance.py`.

```bash
python label_probe.py report runs/label_probe_features_aug.json
```

## Two notes about these files

**1. The `variants` field records what was available, not what was used.**
A `results_*.json` carrying `"variants": 8` means eight augmented variants
existed in the feature directory. Arms run with `--max-variants 1` used one.
The files here also do not record the epoch count, the feature directory or the
variant-sampling rule, except the `scores_ctl_*` files, which record all of these and the
dropout. For the others the launch scripts (`*.sh`) carry the settings. This gap is how the
initial RAD-DINO contrast came to have different detection heads in its two arms: nothing in
the files showed it.

**2. `seed_pooled_ci.json` differs from the paper by 0.1 points at each bound.**
It was regenerated at `--B 3000 --seed 0` and gives, for the initial contrast, CPM +2.9 [+0.6, +5.0],
p = 0.013; the manuscript reports [+0.7, +5.1], p = 0.012 from a run whose
bootstrap RNG seed was not recorded. That is the size of bootstrap RNG drift at
this B. We did not search for a seed that reproduces the published bound.
