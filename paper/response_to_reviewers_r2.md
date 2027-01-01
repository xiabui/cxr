# Response to Reviewer #3 — second revision

**Manuscript:** JDIM-D-26-04244.R1  
**Title:** Bone Suppression for Nodule Detection in Chest Radiographs: A Reproducible Gain Explained by an Unmatched Detection Head  
**Previous title:** Bone Suppression for Nodule Detection in Chest Radiographs: A Reproducible Aggregate Gain with No Stable Stratified Attribution  
**Journal:** Journal of Imaging Informatics in Medicine  
**Date:** 1 January 2027

---

We thank the reviewer for a second careful reading. Before the point-by-point
answers we have to report an error of our own that **changes the main conclusion of
the paper**.

## The aggregate gain from bone suppression was an artefact

While checking the Methods section against the code for this revision, we found that
the two RAD-DINO arms had been trained by two different scripts. The script for the
bone-suppressed arm has a 2-D dropout layer of 0.1 in the detection head. The script
for the 3-channel arm does not. Neither the paper nor the result files recorded this.
The contrast we reported as changing one factor therefore changed two.

We re-ran both arms from one script in one environment, with and without dropout.

| RAD-DINO, ten-fold, CPM | 3-channel | + bone suppression | Effect of bone suppression |
|---|---|---|---|
| No dropout, 5 seeds | 39.3 ± 1.1 | 39.2 ± 1.1 | −0.2 [−1.9, +1.8] |
| Dropout 0.1, 5 seeds | 43.4 ± 0.6 | 42.6 ± 2.2 | −0.7 [−2.5, +1.3] |
| Dropout 0.1, sixteen seeds | 44.0 ± 1.3 | 43.2 ± 1.5 | −0.7 [−2.2, +0.8] |
| R1, heads unmatched, 5 seeds | 40.4 ± 1.0 | 43.3 ± 1.4 | +2.9 [+0.7, +5.1] |

After seeing the null result at five seeds we extended the contrast to sixteen, the number
already used on the second architecture. Dropout alone adds +4.0 [+2.5, +5.8] points to the
3-channel arm. With matched heads under leave-one-out the difference is
−0.6 [−4.0, +3.0], where R1 reported +4.3 [+0.7, +8.6].

We therefore withdraw the claim of a reproducible aggregate gain. The paper now reports
no evidence of a gain on either backbone or on the external cohort. It also reports what
the initial result had withstood, because a difference that passes repeated seeds, a second
protocol, a two-level bootstrap, a tolerance sweep and a leakage control, and is still
wrong, is a finding in itself. Section 4.1 gives the initial result and the error,
Section 4.2 the matched contrast, and the title, Abstract, Introduction, Discussion and
Conclusion are rewritten to match.

**What is not affected.** Both ResNet-34 arms come from one script, as do both
detectors compared on VinDr-CXR, all arms of the augmentation contrast and both arms of
the leakage control. Their results stand as reported.

Section and table numbers below refer to the revised manuscript unless marked R1. The
last section maps the old numbers to the new ones. Further errors in R1 that the report did
not raise are listed under *Other corrections*.

## Major comments

**1. Length and structure.**
The main text is now 33 pages, against 42 in R1, with 11 Results subsections
instead of 16 and 15 tables instead of 18.

- Section 4.8 states the withdrawal of the augmentation result and its cause in one
  paragraph and keeps the corrected contrast (Table 10, R1 Table 11). The cache probe, the
  reconstruction of the corrupted arm and the timestamps are in Section 3 of Online
  Resource 2.
- R1 Section 4.12 with its Table 13, and R1 Section 4.13, are now Sections 1 and 2 of
  Online Resource 2.
- The single-run comparisons of R1 Sections 4.1 and 4.2 (Tables 1 and 2) are removed, as
  is the comparison of protocols by stratum (Table 10). R1 Sections 4.9 and 4.10 are merged
  into Section 4.7.
- References to our own drafts are gone from the main text, including the four you quote
  and "the previous revision" in the ResNet-34 section. That section now describes the two
  implementation defects and their repair once, then the result.

**2. Unreleased scores and scripts.**
You are right that our closing statement that nothing was outstanding was not accurate on
this point. We have regained access to the machine and recovered the files. The repository
now holds:

- the per-image scores for the sixteen-seed ResNet comparison (Tables 5 and 6), the leakage
  control (Table 7), every arm of the augmentation contrast (Table 10), including the
  initial and the deliberately mispaired cache, and both the initial and the matched
  RAD-DINO contrast (Tables 1 to 4, 8 and 9);
- the data behind the label-consistency check, as stored peaks and labels, with
  `label_probe.py`, which recomputes every entry of Table S2 from them;
- `jsrt_tolerance.py`, `test_aug_fix.py` and `matched_analysis.py`, which computes every
  number of the matched contrast;
- an index, `runs/README.md`, that maps each file to its table and to the software
  environment that produced it.

The results of R1 whose scores were never kept, two rows of Table 1 and all of Table 2,
are no longer in the paper.

The software versions are recorded for each group of runs in a new paragraph, "Software
environments", in the Reproducibility section. Preparing it showed that our explanation in
R1 was wrong. We had written that the rebuilt machine had a different CUDA library version.
Both environments used PyTorch 2.5.1 built for CUDA 12.1, with the cuDNN bundled in that
build. What we know to differ is the driver, the operating system and the Python version.
The versions of transformers, NumPy and OpenCV on the first machine were not recorded, and
we say so. We have not isolated the cause of the difference between runs and no longer name
one.

Every matched contrast is now computed within one environment. The external channel
contrast in Section 4.9 still crosses the two, and the text says so.

**3. The ResNet interval leaves out seed uncertainty.**
Done. The two-level interval is [−1.9, +4.4], somewhat wider than your approximation,
against [−0.6, +3.0] with images only and [−0.8, +3.1] with seeds only. It is in Table 5,
in the new Table 6 with all five strata, and wherever the ResNet result is discussed. The
effect remains undemonstrated. The RAD-DINO contrast carries the same three intervals
(Table 4).

Your point about the source of the remaining width is correct. The statement that it comes
from the 247 images has been removed throughout. Section 4.4 now says that on this
architecture seeds and images contribute about equally, and that neither more seeds nor more
images alone would settle the question.

**4. Source of the lung mask.**
It is not a learned model. It is an Otsu threshold with morphological cleaning that keeps the
two largest bright regions. No segmentation network was trained and no lung annotations were
used, so the leakage question does not arise for it. Section 3.4 now says this. It also
reports how often the mask fails, which we had not disclosed; see correction (b) below.

**5. Passages not updated to the current argument.**

| R1 passage | Now |
|---|---|
| 4.4, "obscured by training noise" | Removed. Section 3.6 defines the estimand of each interval, and the text no longer treats the single-run interval as an obscured version of another. |
| 4.9, "a second protocol relocates the gain" | Removed with the gain. Section 4.7 reports how the stratified difference varies from seed to seed. |
| 4.3, the self-contradictory sentence on the seed | Removed. Section 3.4 states what the seed governs. |
| Conclusion, "exposes trade-offs … in both directions" | Removed. Stratifying poses a question that 154 nodules cannot answer. |
| 4.11, two intervals for −14.6 | The correct one is [−19.2, −10.0], which we recomputed from the released scores. It is now in Table 10 and Online Resource 2. |

The Abstract's statement that the gain is "confined to cases of least clinical interest" is
removed as well.

**6. The final sentence of the Abstract.**
The Abstract is rewritten. It no longer mentions the review process, and says only that the
22-point penalty from augmentation was an artefact of a mispaired feature cache.

## Minor comments

1. **Floor illustration.** The paragraph that used the withdrawn arm is removed. The section
   rests on the exact binomial intervals.
2. **Matched 14 px row.** Added to Table 12 (R1 Table 15): −0.2 [−1.1, +0.5], *p* = 0.50.
   Every individual operating point has an interval containing zero.
3. **Hyperparameters.** Section 3.4 now says that the absolute CPM values may be somewhat
   optimistic, and that paired comparisons are less affected where both arms share the same
   settings.
4. **RAD-DINO image list.** Checked. The published list for the checkpoint we use
   has 882,775 entries. None matches any of the 1,426 VinDr-CXR identifiers we
   evaluate, and none has the file-name format of VinDr-CXR or JSRT, which
   also covers images we did not evaluate. All entries lie under the five
   declared sources. A search of identifiers cannot exclude an image re-released
   in another data set under a new name. Related Work reports the result,
   and `check_raddino_overlap.py` repeats it. The check also exposed an error of
   ours; see correction (i).
5. **Clean version.** Supplied with this submission, alongside the version with tracked
   changes.

## Other corrections

**(a) External negatives (Section 4.9).** R1 said that the 600 negative VinDr-CXR
images were annotated *No finding*. Only 315 were. The other 285 carry no nodule
or mass but at least one other abnormality. With negatives redrawn from the 315,
the external CPM is 16.9% [15.2, 18.8] in place of 16.4%.

**(b) Lung-mask coverage (Section 3.4).** Checking the mask for your comment 4, we found that
it covers less than half of at least one lung in 16 of the 247 JSRT images and in 333 of the
1,426 VinDr-CXR images; a further 280 could not be checked. Without the 16 JSRT images the
matched RAD-DINO difference is −1.3 [−2.7, +0.1] instead of
−0.7. We have not retrained with a corrected mask.

**(c) Sensitivity on level 1 (Section 4.11 and the Conclusion).** R1 said that it lay between
0% and 8% in every configuration. That is wrong. Counted over every stored run, it is 0 to
6 detections out of 25 (0–24%), and seed-averaged arms lie between
1.0% and 12.8%. That there is no evidence of improvement stands. We also removed the phrase
that this level is "indistinguishable from chance detection", which we had not tested.

**(d) Augmentation (Section 4.8).** An earlier pass over the four corrected arms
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

**(f) Recorded settings.** R1 said that the released code writes the epoch count, the cache
directory and the variant-sampling rule to each result file. It did not. It does now, together
with the dropout and the name of the script. Files older than that change lack these fields,
so the launch scripts that carry the settings are released with them.

**(g) The external channel contrast (Section 4.9).** R1 said that the two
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
  narrowly.
- *Horry et al.* We had written that they saw "the same collapse" and "near-total
  failure" on the hardest nodules. Their preprint reports about 58% sensitivity
  there, at 5 to 8 false positives per image. Our quotation of their suggestion also
  left out that they name dual-energy acquisition as the example. Both are
  corrected, as is our description of their best configuration.
- *Easy nodules (Abstract and Introduction).* We had written that easy nodules
  outnumber hard ones. In JSRT they do not: levels 1 and 2 hold 54 nodules, levels 4
  and 5 hold 50. The argument now rests on CPM weighting all nodules equally.
- *BSE-JSRT (Sections 3.1 and 4.5, Declarations).* We had said that the
  bone-suppressed images come from dual-energy acquisition. They were made from the
  JSRT images by image processing. The leakage concern is reworded; the experiment
  and its result are unaffected.
- *Smaller points.* The statement that our results independently reproduce those of
  Muthyala et al. is removed, since we did not test it. The miss rate from Quekel et
  al. and the methods listed for hidden stratification are now described as in the
  sources.

**(k) Statistical description (Sections 3.2 and 3.6).** R1 said that every interval is BCa. Only
those on the performance of a single configuration in Table 11, and those of Table 13, are. All
others, including every interval on a difference, are percentile intervals. R1 also said that no
stratified result survives Benjamini–Hochberg correction. In the initial contrast one did under
the image-level bootstrap: level 4, p = 0.003 and q = 0.017. It was part of the artefact, and
Section 4.7 uses it as an example. Section 3.2 named the loss incorrectly; Section 3.4 described
it correctly.

**(l) CLAIM checklist (Online Resource 1).** Item 36 said that none of the data sets releases
patient age or sex. JSRT does. The note now gives the figures, and Limitation 1 says that we did
not stratify by them. Its section numbers are updated.

**(m) Methods (Section 3).** The comparison with the code that exposed the unmatched head also
showed the following. None of these changes a result.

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
  equalisation and resizing on each data set; the epoch selection of the suppression network, and the fact that it was
  trained on images without contrast equalisation; and the IoU threshold of 0.3 used
  to merge VinDr-CXR boxes.

**(n) Nine inverted external images (Section 4.9 and Limitations).** R1 said that
nine of the 1,426 VinDr-CXR images might have been normalised the wrong way. They had been:
compared with a higher-resolution release of the same images, all nine had been left with dark
lung fields where the detector expects bright ones. We corrected them and recomputed every
external number. CPM at the 21 px margin changes from 16.5% to 16.4%, the channel contrast from
+0.0 to 0.0 with the same interval [−0.9, +0.8], and the other entries of Tables 11 to 15 by at
most 0.8 points (odds ratios by at most 0.02). No conclusion changes.

## Where things have moved

| R1 | This revision |
|---|---|
| Section 4.1 with Table 1; Table 3 | Section 4.1 and Table 1 (initial contrast); Section 4.2 and Tables 2 and 3 (matched contrast, new) |
| Section 4.2 with Table 2 | removed |
| Section 4.3 | Section 4.3, matched runs |
| Sections 4.4 and 4.6 with Table 5 | Sections 3.6 (method) and 4.3 (Table 4, matched runs) |
| Section 4.5 with Table 4 | Section 4.4 with Table 5 |
| — | Table 6, two-level bootstrap on ResNet-34 (new) |
| Section 4.7 with Table 6 | Section 4.5 with Table 7 |
| Section 4.8 with Table 7 | Section 4.6 with Table 8, matched runs |
| Sections 4.9 and 4.10 with Tables 8 and 9 | Section 4.7 with Table 9, matched runs |
| Table 10, difference across protocols | reduced to one sentence in Section 4.7 |
| Section 4.11 with Table 11 | Section 4.8 with Table 10 |
| Section 4.11, tracing the fault, with Table 12 | Section 3 and Table S2, Online Resource 2 |
| Section 4.12 with Table 13 | Section 1 and Table S1, Online Resource 2 |
| Section 4.13, code audit | Section 2, Online Resource 2 |
| Section 4.14 with Tables 14 and 15 | Section 4.9 with Tables 11 and 12 |
| Section 4.15 with Tables 16, 17 and 18 | Section 4.10 with Tables 13, 14 and 15 |
| Section 4.16 | Section 4.11 |
