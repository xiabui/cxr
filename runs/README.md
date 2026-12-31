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
| `scores_loocv_*` | RAD-DINO, leave-one-out | 1 (upper), 11 | 1 |
| `scores_plain_s0..4`, `scores_unet_s0..4` | RAD-DINO, 3-channel vs. + bone suppression, five seeds | 3, 5, 9, 10, 11 | 1 |
| `ci_compare_plain_sN_vs_unet_sN` | the same contrast, per seed | 10 | 1 |
| `seed_pooled_ci` | seed-averaged, image-bootstrapped | 3 | 1 |
| `twolevel_ci` | two-level (seed + image) bootstrap, RAD-DINO | 5 | 1 |
| `scores_resnet2_{base,bs}_s0..15` | ResNet-34, corrected code, sixteen seeds | 4, 6 | 2 |
| `scores_resnet_{base,bs}_s0..4` | ResNet-34, initial run with both defects | 4 (lower) | 1 |
| `twolevel_resnet2_rng*` | two-level bootstrap, ResNet-34 | 6 | 2 |
| `scores_unet_{thay,chuathay}_s0..4` | suppression network that saw / did not see the image | 7 | 2 |
| `scores_tol{A,B}_s*` | tolerance sweep, A = 3-channel, B = + bone suppression | 8 | 2 |
| `protocol_heterogeneity` | difference of differences across protocols | 11 | 1 |
| `scores_aug3_{none,geo,int,both,bothall,bug}_s0..4` | corrected augmentation contrast, then defects put back | 12 | 2 |
| `scores_bugmis_s0..4` | the same with deliberate target mispairing | 12 | 2 |
| `scores_pub_s0..4`, `scores_pub_s42` | initial cache rerun | 12 (lower) | 2 |
| `scores_unet_kfold`, `scores_unetaug_kfold` and their `ci_compare` | initial single-run augmentation contrast (withdrawn) | 12 (last row) | 1 |
| `scores_aug2_*` | earlier pass with transforms that cannot be regenerated | text of 4.11 | 2 |
| `scores_mis_s0..4` | mispairing at the matched step budget | Online Resource 2, section 3 | 2 |
| `scores_ft_noaug`, `scores_ft_aug` | partial fine-tuning | Online Resource 2, S1 | 1 |
| `label_probe_features_{aug,fx_gi,fx_bug,fx_bugmis}` | probe peaks and stored labels (initial / corrected / first two defects / corrupted cache) | Online Resource 2, S2 | 2 |
| `scores_vindr*` | VinDr-CXR, bone-suppressed detector, by box margin | 13, 14, 15 | 1 |
| `scores_plain_m14`, `scores_plain_m21` | VinDr-CXR, 3-channel detector | 14 | 2 |
| `ci_compare_plain_m14_vs_vindr_m14` | external channel contrast at the matched margin | 14 | - |
| `vindr_strat_ci`, `vindr_regression`, `vindr_crosstab_ci` | VinDr stratification, regression, cross-tabulation | 15, 16, 17 | 1 |
| `raddino_overlap` | search of the RAD-DINO image list for JSRT and VinDr-CXR | Related Work | - |

Not here: the two single-seed ResNet-34 rows of Table 1 and all of Table 2, whose
per-image scores were not retained.

```bash
python label_probe.py report runs/label_probe_features_aug.json
```

## Two notes about these files

**1. The `variants` field records what was available, not what was used.**
A `results_*.json` carrying `"variants": 8` means eight augmented variants
existed in the feature directory. Arms run with `--max-variants 1` used one.
The files here also do not record the epoch count, the feature directory or the
variant-sampling rule. The training scripts now write all of them, but every
file here predates that change; the launch scripts (`*.sh`) carry the settings.

**2. `seed_pooled_ci.json` differs from the paper by 0.1 points at each bound.**
It was regenerated at `--B 3000 --seed 0` and gives CPM +2.9 [+0.6, +5.0],
p = 0.013; the manuscript reports [+0.7, +5.1], p = 0.012 from a run whose
bootstrap RNG seed was not recorded. That is the size of bootstrap RNG drift at
this B. We did not search for a seed that reproduces the published bound.
