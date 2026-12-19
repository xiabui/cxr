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

| Files | Configuration | Table |
|---|---|---|
| `scores_loocv_*`, `results_loocv_baseline`, `results_loocv_bonesup_attention` | leave-one-out protocol, all configurations | 1, 2 |
| `scores_plain_s0..4`, `scores_unet_s0..4` | RAD-DINO, three-channel repeat vs. + bone suppression, five seeds | 3, 8 |
| `ci_compare_plain_sN_vs_unet_sN` | the same contrast, per seed | 9 |
| `seed_pooled_ci` | seed-averaged, image-bootstrapped | 3 |
| `twolevel_ci` | two-level (seed + image) bootstrap | 5 |
| `protocol_heterogeneity` | difference-of-differences across protocols | 10 |
| `scores_unet_kfold`, `scores_unetaug_kfold`, `ci_compare_unet_kfold_vs_unetaug_kfold` | the **superseded** augmentation contrast | 11 (lower panel) |
| `scores_ft_noaug`, `results_ft_aug` | partial fine-tuning | 13 |
| `scores_vindr_m21`, `scores_plain_m14`, `scores_plain_m21` | VinDr-CXR external testing, and the bone-suppression channel contrast | 14, 15 |
| `vindr_strat_ci`, `vindr_regression`, `vindr_crosstab_ci` | VinDr stratification, regression, cross-tabulation | 16, 17, 18 |

## Three honest caveats about these files

**1. The `variants` field records what was available, not what was used.**
A `results_*.json` carrying `"variants": 8` means eight augmented variants
existed in the feature directory, not that eight were drawn. The five-seed
bone-suppression arm ran with `--max-variants 1`, so it used one. The released
code records the epoch count, the feature directory and the variant-sampling
rule; the files here predate that fix. This is the provenance gap the manuscript
discloses, visible in the artefacts themselves.

**2. `seed_pooled_ci.json` differs from the paper by 0.1 points at each bound.**
It was regenerated here at `--B 3000 --seed 0` and gives
CPM $+2.9$ $[+0.6, +5.0]$, $p = 0.013$; the manuscript reports
$[+0.7, +5.1]$, $p = 0.012$ from a run whose bootstrap RNG seed was not
recorded. That is the width of bootstrap RNG drift at this B, the same drift the
manuscript already reports for the two-level analysis across three RNG seeds. We
did not search for an RNG seed that reproduces the published bound — doing so
would be the selection error this paper is about.

**3. The revision's runs are not here yet.** The sixteen-seed ResNet comparison,
the thirty reimplemented augmentation runs, the published-cache reproduction, the
deliberate-mispairing control and the tolerance sweep were produced on a machine
we have since lost access to. Their score files are not in this snapshot. What is
here covers the RAD-DINO five-seed result, both protocols, the external testing,
and every derived interval listed above.
