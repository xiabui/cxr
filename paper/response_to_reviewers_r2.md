# Response to Reviewer #3 — second revision

**Manuscript:** JDIM-D-26-04244.R1  
**Title:** Bone Suppression for Nodule Detection in Chest Radiographs: A Reproducible Aggregate Gain with No Stable Stratified Attribution  
**Journal:** Journal of Imaging Informatics in Medicine  
**Date:** 31 December 2026

---

We thank the reviewer for a second careful reading. All six major and five minor
comments are answered below. No main conclusion changes. Section and table
numbers refer to the revised manuscript unless marked R1; the last section maps
the old numbers to the new ones.

We also list, under *Corrections we found ourselves*, errors in R1 that the
report did not raise. Some of them were repeated in our previous letter.

## Major comments

**1. Length and structure.**
The main text is now 36 pages, against 42 in R1, with 14 Results subsections
instead of 16.

- Section 4.11 states the withdrawal and its cause in one paragraph and keeps
  the corrected contrast (Table 12, R1 Table 11). The cache probe, the
  reconstruction of the corrupted arm and the timestamps are now in Section 3 of
  Online Resource 2.
- R1 Section 4.12 with its Table 13, and R1 Section 4.13, are now Sections 1 and
  2 of Online Resource 2.
- References to our own drafts are gone from the main text, including the four
  you quote and "the previous revision" in Section 4.5 and Table 4. Section 4.5
  now describes the two implementation defects and their repair once, then the
  result. It is much shorter for it.

**2. Unreleased scores and scripts.**
You are right that our closing statement that nothing was outstanding was not
accurate on this point. We have regained access to the machine and recovered the
files. The repository now holds:

- the per-image scores for the sixteen-seed ResNet comparison (Tables 4 and 6),
  the leakage control (Table 7), the tolerance sweep (Table 8) and every arm of
  the augmentation contrast (Table 12), including the initial and the
  deliberately mispaired cache;
- the data behind the label-consistency check, as stored peaks and labels, with
  `label_probe.py`, which recomputes every entry of Table S2 from them;
- `jsrt_tolerance.py` and `test_aug_fix.py`;
- an index, `runs/README.md`, that maps each file to its table and to the
  software environment that produced it.

The only results that still cannot be recomputed are the two single-seed
ResNet-34 rows of Table 1 and all of Table 2, whose scores were never kept. Table 1 and the
Reproducibility section say so.

The software versions are recorded for each group of runs in a new paragraph,
"Software environments", in the Reproducibility section. Preparing it showed that
our explanation in R1 was wrong. We had written that the rebuilt machine had a
different CUDA library version. Both environments used PyTorch 2.5.1 built for
CUDA 12.1, with the cuDNN bundled in that build. What we know to differ is the
driver, the operating system and the Python version. The versions of
transformers, NumPy and OpenCV on the first machine were not recorded, and we say
so. We have not isolated the cause of the difference between runs and no longer
name one.

Two comparisons cross the two environments, and the text now says so: the gain
over baseline quoted in Section 4.7, and the external channel contrast in Section
4.12. The leakage effect itself does not cross them.

**3. The ResNet interval leaves out seed uncertainty.**
Done with the estimator used for RAD-DINO. The two-level interval is
[−1.9, +4.4], somewhat wider than your approximation, against [−0.6, +3.0] with
images only and [−0.8, +3.1] with seeds only. It is in Table 4, in the new
Table 6 with all five strata, and wherever the ResNet result is discussed. The
effect remains undemonstrated.

Your point about the source of the remaining width is correct. The statement that
it comes from the 247 images has been removed from Section 4.5, the contributions,
Limitation 4 and the Conclusion. The text now says that on this architecture seed
variation contributes at least as much as the choice of images, unlike on the
frozen backbone, and that neither more seeds nor more images alone would settle
the question.

**4. Source of the lung mask.**
It is not a learned model. It is an Otsu threshold with morphological cleaning
that keeps the two largest bright regions. No segmentation network was trained
and no lung annotations were used, so the leakage question does not arise for it.
Section 3.4 now says this. It also reports how often the mask fails, which we had
not disclosed; see correction (b) below.

**5. Passages not updated to the current argument.**

| R1 passage | Now |
|---|---|
| 4.4, "obscured by training noise" | Removed. The text says that the two intervals estimate different quantities and that the single-seed one has less power for the expected effect. The Discussion carried the same framing and is corrected too. |
| 4.9, "a second protocol relocates the gain" | "changing the seed alone relocates the gain". |
| 4.3, the self-contradictory sentence on the seed | Rewritten: an early script applied the seed to the split but not to the head's initialisation; it now governs both, as Section 3.4 states. |
| Conclusion, "exposes trade-offs … in both directions" | Removed. Stratifying poses the question of which cases improved, and at this sample size does not answer it. |
| 4.11, two intervals for −14.6 | The correct one is [−19.2, −10.0], which we recomputed from the released scores. |

For the same reason we changed the Abstract's statement that the gain is
"confined to cases of least clinical interest". It attributes the gain to
strata, which the paper says cannot be done.

**6. The final sentence of the Abstract.**
It now reads: "An apparent 22-point penalty from augmentation was traced to an
implementation artefact, a mispaired feature cache, and disappears once corrected." The review process is not mentioned.

## Minor comments

1. **Floor illustration.** The paragraph that used the withdrawn arm is removed.
   The section rests on the exact binomial intervals.
2. **Matched 14 px row.** Added to Table 14 (R1 Table 15): −0.2 [−1.1, +0.5],
   *p* = 0.50. Every individual operating point has an interval containing zero.
3. **Hyperparameters.** Section 3.4 now says that the absolute CPM values may be
   somewhat optimistic and that the paired comparisons are less affected.
4. **RAD-DINO image list.** Checked. The published list for the checkpoint we use
   has 882,775 entries. None matches any of the 1,426 VinDr-CXR identifiers we
   evaluate, and none has the file-name format of VinDr-CXR or JSRT, which
   also covers images we did not evaluate. All entries lie under the five
   declared sources. A search of identifiers cannot exclude an image re-released
   in another data set under a new name. Related Work reports the result,
   and `check_raddino_overlap.py` repeats it. The check also exposed an error of
   ours; see correction (i).
5. **Clean version.** Supplied with this submission, alongside the version with
   tracked changes.

## Corrections we found ourselves

**(a) External negatives (Section 4.12).** R1 said that the 600 negative VinDr-CXR
images were annotated *No finding*. Only 315 were. The other 285 carry no nodule
or mass but at least one other abnormality. With negatives redrawn from the 315,
the external CPM is 17.0% [15.3, 19.0] in place of 16.5%.

**(b) Lung-mask coverage (Section 3.4).** Checking the mask for your comment 4, we
found that it covers less than half of at least one lung in 16 of the 247 JSRT
images and in 327 of the 1,426 VinDr-CXR images; a further 284 could not be
checked. Without the 16 JSRT images the five-seed gain is +2.4 [+0.2, +4.7]
instead of +2.9. We have not retrained with a corrected mask.

**(c) Sensitivity on level 1 (Section 4.14 and the Conclusion).** R1 said that it
lay between 0% and 8% in every configuration. That is wrong. Counted over every
stored run, it is 0 to 6 detections out of 25 (0–24%), and seed-averaged arms
lie between 1.0% and 12.8%. The conclusion, that there is no evidence of
improvement, stands. We also removed the phrase that this level is
"indistinguishable from chance detection", which we had not tested.

**(d) Augmentation (Section 4.11).** An earlier pass over the four corrected arms
gave intervals that exclude zero for geometric augmentation, +3.7 [+1.2, +6.4],
and for both types together, +2.6 [+0.1, +5.1]. Its transforms cannot be
regenerated, so the paper rests on the reproducible pass, where neither interval
excludes zero. R1 gave the earlier point estimates and said that the
conclusions agreed, but did not give these intervals. The text now does.

**(e) The cache probe (Online Resource 2, Section 3).** R1 described the per-image
hit counts as bimodal with "almost nothing in between". In fact 66 of the 154
images lie in between, at three to five of seven. The finding that the fault is
concentrated by image is unchanged: 27 images are right on all seven variants,
against 136 in a correct cache.

**(f) Recorded settings.** R1 said that the released code writes the epoch count,
the cache directory and the variant-sampling rule to each result file. It did
not. It does now. The stored files predate the change, so the launch scripts
that carry those settings are released with them.

**(g) The external channel contrast (Section 4.12).** R1 said that the two
detectors differ in exactly one thing. Neither training run was seeded, so they
also differ in initialisation and batch order. The text now says so.

**(h) Section and table numbers in our previous letter.** The answers on
VinDr-CXR gave some wrong numbers. In R1 numbering, the external validation was
Section 4.14 (not 4.13) with Table 15 (not 13), and the external stratification
was Section 4.15 (not 4.14) with Tables 17 and 18 (not 14 and 15).

**(i) Size of the RAD-DINO pre-training set (Related Work).** R1 and our previous
letter said that the public checkpoint rests on 748,336 images. We had obtained
that by subtracting the private cohort from the total in the RAD-DINO paper. The
published list and the model card both give 882,775. No result depends on the figure.

**(j) Statements about other work.** After error (i) we checked what the paper says
about its main sources against those sources, and corrected the following.

- *Prior detection studies (Related Work).* R1 said that the bone-suppression
  literature is evaluated on image quality, "not on whether suppression improves
  lesion detection, and never per subtlety stratum". That is wrong. Several reader
  studies show improved nodule detection, two of them on JSRT radiographs and one
  stratified by conspicuity, and two studies tested automated detectors, with
  different outcomes. Six are now cited, and the paper's contribution is stated more
  narrowly: intervals, repeated training runs and stratified attribution for a
  detector.
- *Horry et al.* We had written that they saw "the same collapse" and "near-total
  failure" on the hardest nodules. Their preprint reports about 58% sensitivity
  there, at 5 to 8 false positives per image. Our quotation of their suggestion also
  left out that they name dual-energy acquisition as the example. Both are
  corrected, as is our description of their best configuration.
- *Easy nodules (Abstract and Introduction).* We had written that easy nodules
  outnumber hard ones. In JSRT they do not: levels 1 and 2 hold 54 nodules, levels 4
  and 5 hold 50. The argument now rests on CPM weighting all nodules equally.
- *BSE-JSRT (Sections 3.1 and 4.7, Declarations).* We had said that the
  bone-suppressed images come from dual-energy acquisition. They were made from the
  JSRT images by image processing. The leakage concern is reworded; the experiment
  and its result are unaffected.
- *Smaller points.* The statement that our results independently reproduce those of
  Muthyala et al. is removed, since we did not test it. The miss rate from Quekel et
  al. and the methods listed for hidden stratification are now described as in the
  sources.

**(k) Statistical description (Sections 3.2, 3.6 and 4.9, Limitation 8).** R1 said that
every interval is BCa. Only those on the performance of a single configuration in
Tables 1 and 13, and those of Table 15, are. All others, including every interval on a
difference, are percentile intervals. R1 also said that no stratified result
survives Benjamini–Hochberg correction. One does under the image-level bootstrap:
level 4 in the five-seed analysis, p = 0.003 and q = 0.017. It does not survive the
two-level bootstrap, so the conclusion is unchanged. Section 3.2 named the loss
incorrectly; Section 3.4 described it correctly. No number changes.

**(l) Table 2.** The caption said that all its columns come from the runs of Table 1.
The RAD-DINO column is a separate early run. The caption now says so.

**(m) CLAIM checklist (Online Resource 1).** Item 36 said that none of the data sets
releases patient age or sex. JSRT does. The note now gives the figures, and Limitation 1
says that we did not stratify by them. Its section numbers are updated.

**(n) Methods (Section 3).** We compared every setting stated in Section 3 with the code
and corrected the following. None changes a result.

- *NIH pre-training.* R1 and our previous letter described a 14-label task. The code
  trains a binary one, whether an image carries a *Nodule* or *Mass* label.
- *Peak decoding.* The "10 px" separation is a window of 10 × 10 cells on the output
  grid, which is 40 × 40 image pixels.
- *Matching.* A second peak within tolerance of a nodule already matched is ignored for
  RAD-DINO and VinDr-CXR and counted as a false positive for ResNet-34. The rule is
  the same within every contrast, but absolute values on the two backbones are not
  strictly comparable.
- *Previously unstated.* Horizontal flips in ResNet-34 training, in both arms;
  ResNet-34 folds stratified by subtlety; the 518 × 518 input of RAD-DINO; the order of
  equalisation and resizing on each data set; the settings of the early ResNet-34 rows
  of Table 1; the epoch selection of the suppression network, and the fact that it was
  trained on images without contrast equalisation; and the IoU threshold of 0.3 used
  to merge VinDr-CXR boxes.

## Where things have moved

| R1 | This revision |
|---|---|
| Tables 1–5 | unchanged |
| — | Table 6, two-level bootstrap on ResNet-34 (new) |
| Tables 6–11 | Tables 7–12 |
| Table 12, cache probe | Table S2, Online Resource 2 |
| Table 13, fine-tuning | Table S1, Online Resource 2 |
| Tables 14–18 | Tables 13–17 |
| Sections 4.1–4.11 | unchanged |
| Section 4.12, fine-tuning | Section 1, Online Resource 2 |
| Section 4.13, code audit | Section 2, Online Resource 2 |
| Section 4.11, tracing the fault | Section 3, Online Resource 2 |
| Sections 4.14, 4.15, 4.16 | Sections 4.12, 4.13, 4.14 |
