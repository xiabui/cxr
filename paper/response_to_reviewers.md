# Response to Reviewers

**Manuscript:** JDIM-D-26-04244 (submitted as JDIM-S-26-05248)  
**Title:** Bone Suppression for Nodule Detection in Chest Radiographs: A Reproducible Aggregate Gain with No Stable Stratified Attribution  
**Previous title:** Subtlety-Stratified Evaluation of Nodule Detection in Chest Radiographs: Aggregate Gains Replicate, Their Stratified Attribution Does Not (changed as explained under Major 5)  
**Journal:** Journal of Imaging Informatics in Medicine  
**Date:** 20 December 2026

---

We thank the reviewers for an unusually careful reading. Reviewer #3's report did
more than ask for clarifications: three of its questions led us to defects in our
own code and in our own reasoning that we would not have found otherwise. Two
experimental claims are withdrawn as a direct result, and one new experiment was
run to settle the most serious threat to the main finding. The paper is weaker in
the number of claims it makes and, we believe, considerably stronger in the
support each one has.

Four things changed substantively:

1. **A leakage experiment was run** (Major 7). The bone-suppression network was
   trained on the evaluation images. We retrained it on disjoint halves so that
   every image's suppressed channel comes from a network that never saw it. The
   leakage effect is −0.1 CPM points [−1.7, +1.2], and the clean channel gives
   the same +2.9 gain as before. The central finding is not a leakage artefact.

2. **Two code defects are disclosed and fixed** (Majors 3, 4). The cross-architecture
   contrast was neither paired nor equally initialised. We re-ran the contrast after
   fixing both, at the sixteen seeds our own power calculation had asked for, and
   the conclusion is reinstated on valid evidence: +1.2 [-0.6, +3.0], p = 0.20.

3. **The augmentation contrast is confounded** (Major 10). We audited the code
   after this reviewer asked us to rule out implementation problems, and found
   two, then a third that proved decisive. Neither the mechanistic reading nor the
   measurement survives: the 22-point penalty was a feature cache whose images and
   labels had been paired across two concurrent extraction processes, and we
   reproduce it by corrupting a clean cache the same way.

4. **All per-stratum attribution is withdrawn** (Majors 1, 5, 6). A two-level
   bootstrap, a per-seed decomposition and a heterogeneity test all point the same
   way: at these sample sizes no stratified attribution is stable. The paper now
   makes that the claim instead of choosing between attributions.

Section and table references are to the **revised** manuscript, whose numbering
has shifted: five Results subsections and eight tables are new, and two tables
were deleted. Where a reviewer cited a number from the submitted version we give
both; the full table concordance is at the end of this letter, generated from the
manuscript's own cross-reference file rather than compiled by hand. Nothing is
outstanding.

Several section titles also changed where the old title asserted what the section
no longer claims: 4.5 is now "A Second Architecture: Two Code Defects, and a Null
Result at Sixteen Seeds", 4.10 is "Which Stratum Benefits Is Not Stable at This
Sample Size" (it previously blamed the protocol), 4.11 is "Augmentation,
Reimplemented: The Penalty Was a Corrupted Feature Cache", and 4.12 is "Partial
Fine-Tuning: A Contrast Between a Corrupted Cache and a Clean One".

---

## Reviewer #3 — Major comments

### 1. What the single-run bootstrap measures

> *Once a model is trained, resampling images treats that model as fixed... What
> seed-averaging does is change the estimand... A single-seed interval that
> includes zero is less powerful, not wrong.*

**The reviewer is right and our description was wrong.** We said the single-run
interval "absorbs initialisation noise into what it presents as sampling
uncertainty, and is correspondingly too wide." That is not what happens, for the
reason given: once the model is fixed, the image bootstrap says nothing about
other seeds.

Changes:

- **(a) Estimand stated explicitly.** Section 4.4 now distinguishes the two
  estimands by name: bootstrapping images around one run estimates the effect
  *for that trained model*; averaging seeds first estimates the *expected* effect
  over training randomness. We state that the second interval is narrower because
  per-image idiosyncrasies partly cancel, and that this is narrowing by estimating
  a different quantity, not by being less conservative about the same one.
- **(b) Two-level bootstrap added.** New Section 4.6 resamples seeds *and* images
  within each replicate, preserving the three rules of Section 3.6. The interval
  on CPM widens from [+0.7, +5.0] to [+0.1, +5.5], a factor of 1.25, and *p* rises
  from 0.012 to about 0.02. Repeated with three different RNG seeds the bounds are
  [+0.11, +5.54], [+0.07, +5.50], [+0.02, +5.57] — stable, and still positive. The
  table also reports a seed-only resampling, [+2.1, +3.8], which shows most of the
  uncertainty is in the image sample rather than in training. The aggregate finding
  survives; the single surviving stratified claim does not (see item 6).
- **(c) Wording softened.** "Conceals a real effect" and "measuring the wrong
  thing" are gone from the Abstract, contribution 2, Section 4.4 and Recommendation 2,
  replaced by statements about which estimand is intended.

### 2. The "four CPM points" of initialisation spread

> *It seems to rest on a single pair of runs (36.5 vs 40.5) obtained under the bug
> described in 4.3... Please also state exactly what the seed controls.*

**Correct on both counts.** The figure appeared in four places and we have removed
it from all of them.

The four points came from comparing a run made *before* the seeding defect was
found with one made after, so it mixed a code change into what we reported as
initialisation noise. The per-arm figures we now quote throughout are measured:

| Arm | SD | Range |
|---|---|---|
| RAD-DINO, 3-channel | 0.96 | 2.6 |
| RAD-DINO, + suppression | 1.37 | 2.8 |
| ResNet-34, baseline | 2.64 | 5.7 |
| ResNet-34, + suppression | 1.44 | 3.6 |

The manuscript now says plainly where the discarded number came from. We would
rather disclose that than have it found a second time.

**On what the seed controls — this question found a second error of ours.** While
writing the new Methods paragraph we typed that the seed does not change the fold
assignment, then checked the code. It does: `raddino_train3.py` shuffles the image
index with the seed before partitioning. So every quantity we had called
"initialisation variance" is the *joint* variance of network initialisation and
cross-validation split. We have renamed it **run-to-run variance** in all five
places and added a Methods paragraph ("What the seed controls") stating that our
design cannot separate the two components and that separating them would require
holding the partition fixed across seeds, which we did not do. Under leave-one-out
the partition is deterministic, so there the seed affects initialisation and
ordering only; this is stated.

We note the quantity we report is the one a reader asking "what if I re-run this
study" actually wants, since re-running also re-partitions. But it was named
incorrectly.

### 3. Correlation between arms across seeds

> *r ≈ 0.6 on RAD-DINO but about −0.75 on ResNet... the SD of the ResNet
> difference (3.84) exceeds the root sum of squares of the arm SDs (3.01), which
> only happens under negative correlation. Can the authors explain?*

**This observation found two real defects in our code.** We re-checked the
arithmetic — it is exactly as the reviewer describes — and then read the source.
Section 4.5 now reports both, with mechanism and fix.

**Defect 1 — the pairing was broken.** `make_backbone` constructs
`nn.Conv2d(in_channels, 64, 7, 2, 3)` *before* the decoder and head. That draws
64·`in_channels`·7·7 pseudo-random values: 3,136 at one channel, 6,272 at two. The
random stream therefore diverges before the decoder and head exist, so the two
arms received **differently initialised decoders and heads despite sharing a
seed.** They were independent runs, not paired ones. At n = 5, r = −0.75 is
unremarkable noise about zero. This also explains the variance identity the
reviewer noticed: for independent arms the difference variance is the *sum* of the
arm variances, √(2.64² + 1.44²) = 3.01, close to the 3.84 observed.

**Defect 2 — one arm lost its pre-trained first layer.**
`load_pretrained_backbone` filtered transferred weights by exact shape match, so
the two-channel `conv1` of shape [64, 2, 7, 7] could not receive the NIH-pre-trained
kernel of shape [64, 1, 7, 7] and silently kept its ImageNet-derived
initialisation. The one-channel baseline did receive it. This is a systematic
handicap to the bone-suppression arm, **in the direction of the null result we
reported.**

Neither raised an exception or produced an implausible number.

**Fixes.** The generator state is saved before `conv1` is constructed and restored
immediately after, so nothing downstream depends on the channel count; and a
one-channel kernel is now spread across the input channels, divided by their count
to preserve the expected pre-activation scale, rather than discarded. A
processor-only test (`test_pairing_fix.py`, released) reproduces the original
mechanism and confirms the fix removes it:

```
Defect 1: seeds 0/1/2 — PASS, 0 divergent parameters
Defect 2: (64,1,7,7) -> (64,2,7,7), channels identical PASS, sum preserved PASS
CONTROL (reproducing the old mechanism):
  1-channel arm: [0.3563, 0.4976, 0.2214]
  2-channel arm: [-0.3944, -0.3433, 1.8322]   -> DIFFERENT
```

**The corrected re-run, completed — and then extended to sixteen seeds.** All
configurations were re-run from scratch with the fixed code; nothing from the
defective version is carried forward. The previous revision reported the first
five seeds. Because the seed-budget calculation in that same section said sixteen
were needed (comment 4 below), we have since run the remaining eleven, so the
contrast is now reported at the count our own calculation specified rather than at
a third of it. Table 4 gives all sixteen, with the five-seed summary and the
superseded defective run in lower panels so all three can be compared.

| Seed | Baseline | + bone supp. | Δ |
|---|---|---|---|
| 0 | 31.1 | 29.7 | −1.4 |
| 1 | 26.7 | 32.6 | +5.8 |
| 2 | 32.8 | 34.6 | +1.8 |
| 3 | 36.1 | 34.2 | −1.9 |
| 4 | 34.1 | 28.9 | −5.2 |
| 5 | 30.4 | 35.2 | +4.8 |
| 6 | 30.6 | 35.3 | +4.7 |
| 7 | 31.5 | 37.9 | +6.4 |
| 8 | 33.2 | 34.6 | +1.4 |
| 9 | 32.8 | 32.7 | −0.1 |
| 10 | 29.1 | 34.5 | +5.4 |
| 11 | 35.9 | 29.9 | −6.1 |
| 12 | 36.7 | 35.4 | −1.3 |
| 13 | 37.3 | 32.7 | −4.7 |
| 14 | 30.6 | 36.7 | +6.1 |
| 15 | 26.8 | 30.1 | +3.2 |
| **Mean ± SD** | **32.2 ± 3.3** | **33.4 ± 2.7** | **+1.2 ± 4.3** |
| Pooled, image bootstrap | | | **+1.2 [−0.6, +3.0]**, p = 0.20 |
| *Seeds 0–4 only, as in the previous revision* | 32.2 ± 3.6 | 32.0 ± 2.6 | −0.2 ± 4.2 |

Seeds 0–4 reproduce the previous revision's figures exactly, so the eleven new
seeds are the only thing that changed.

Three things follow, and we report all three.

**The reviewer's diagnostic was right about the mechanism.** With the random
stream repaired, the between-arm correlation moves from r ≈ −0.75 to **r ≈
−0.02** over sixteen seeds, and the SD of the difference, 4.3, sits at the root
sum of squares of the arm SDs, 4.26 — as an uncorrelated pair must. The
arithmetic anomaly that prompted this audit is gone, and at sixteen seeds that
statement no longer depends on r having been estimated from five points. The two
arms are, for practical purposes, independent runs that happen to share a seed,
and far from the +0.66 seen on RAD-DINO, where a frozen encoder leaves most of
the network identical between arms.

**The null result survived, and we were wrong about which way the fix would
push.** Our earlier reply to this comment stated that the defect direction made
the corrected contrast "if anything, more favourable to bone suppression than
what we reported." It was not: repairing a bias that ran *against* the
bone-suppressed arm moved the five-seed point estimate from +0.7 to −0.2. We do
not read that movement as meaningful — both estimates are indistinguishable from
zero and their intervals overlap over nearly their whole length — but the
prediction was ours and it did not hold, so we withdraw it here rather than leave
it standing in the record of this exchange.

**Five seeds did not pin down even the sign, which is worth stating plainly.**
The point estimate moved again on the eleven new seeds, from −0.2 to +1.2. Both
figures are indistinguishable from zero and nothing in the conclusion turns on the
move, but the sign reversed. A five-seed estimate on this architecture did not
establish the direction of the difference, let alone its size — a concrete
instance of the reviewer's own concern about this contrast's power, and one we
would not have been able to report had we not run the larger budget.

Consequently the conclusion we withdrew in the previous revision is **reinstated
on valid evidence**: bone suppression is not demonstrable on this second
architecture, and that statement now rests on a contrast that is paired, equally
initialised, and run at the budgeted seed count. Section 4.5 is retitled
accordingly and states explicitly that "not demonstrable" is not "absent" — the
interval spans zero and its upper end still reaches the RAD-DINO effect of +2.9.

**One addition we made unprompted.** Section 4.5 now also reports the five
per-stratum differences for this contrast. Two of them exclude zero (+2.8
[+0.5, +5.9] at p = 0.015 in the most subtle stratum and +3.6 [+0.0, +7.2] at
p = 0.047 in the middle one); neither survives Benjamini–Hochberg across the five
strata (q = 0.075 and 0.117). We include them because withholding a nominally
positive stratified finding from a null section would be selective reporting, and
we decline to interpret them for the reason the paper gives throughout. One of the
two falls in the stratum Section 4.16 reports as unimproved, which we note
explicitly.

### 4. The seed-budget calculation (Eq. 1)

> *It addresses training variance only... Fourteen seeds would not by themselves
> give 80% power for the test the authors actually use. The calculation also
> assumes the true ResNet effect equals the RAD-DINO estimate.*

**Agreed on all three points.** Section 4.5 now carries three explicit cautions:
the normal approximation ignores the uncertainty in estimating σ_d from five
points; the calculation is a one-sample problem on a fixed image set and so speaks
to training variance alone, whereas our actual inference is an image bootstrap on
the seed-averaged difference whose width has a floor set by image sampling however
many seeds are run — so sixteen seeds would not deliver 80% power for the test we
use; and δ = 2.9 is imported from the other architecture, which is the very
assumption the section goes on to criticise. We state that a design calculation for
the two-level estimator would have to budget seeds and images jointly, and that we
did not carry one out. The equation is presented as a planning heuristic.

**One correction to our own earlier reasoning here.** We had expected σ_d = 3.84
to be inflated by the lost pairing, so that n ≈ 14 would prove an overestimate for
a correctly paired design. The corrected runs show the opposite: σ_d is **4.3**,
not lower, because the restored correlation is only −0.02 and near-zero
correlation buys almost nothing against an independent-arms expectation of 4.26.
Equation 1 returns **n ≈ 17** at the realised σ_d. The underlying point the
reviewer makes — that the seed budget was set from the expected effect size rather
than from the run-to-run variance of the arm being tested — holds more strongly
after the fix than before it.

**We have now run that budget, and the reviewer's second caution is the one that
bit.** Sixteen seeds are reported in comment 3 above. Two consequences are worth
recording. First, σ_d came out at 4.3 rather than the 4.2 estimated from five
points, which moves the requirement to n ≈ 17 — the first caution, about
estimating σ_d from a handful of runs, applying to our own estimate of it.
Second, and more substantively, the reviewer is right that no seed budget fixes
the test we actually use: at sixteen seeds the pooled image-level interval is
[−0.6, +3.0], which **still contains the 2.9-point effect the experiment was
built to detect.** Running the budgeted seeds made the null powered against
training noise; it did not make it decisive against the effect transferring, and
the remaining width comes from the 247 evaluation images. Section 4.5 now says
this explicitly, which is a sharper statement of the reviewer's point than our
previous reply managed.

### 5. "Replication" across CV protocols

> *Ten-fold and leave-one-out on the same 247 images are not independent
> replications.*

**Agreed.** We have added a paragraph at the end of Section 4.5 restricting the
word to the narrower sense and saying so explicitly: agreement between the two
protocols establishes only that a result is not an artefact of one partitioning
scheme, and five seeds on one fixed image set establish reproducibility of
training, not of sampling. The only genuinely independent replication in the paper
is the difficulty gradient on VinDr-CXR, which uses different images, different
readers, and a difficulty index built without reference to the JSRT scale.

Through the body we have replaced "replicates across protocols" with "holds under
both protocols" (four places) and "fail to replicate" with "fail to agree".

**The title is changed.** Both halves of the old one were wrong by the end of
this revision. "Aggregate Gains Replicate" invites the stronger reading the
reviewer identifies, and "Their Stratified Attribution Does Not" implied two
competing attributions contradicting each other — which is no longer the
paper's position, since the instability turns out to appear within a single
protocol on a change of seed. The revised title is:

> **Bone Suppression for Nodule Detection in Chest Radiographs: A Reproducible
> Aggregate Gain with No Stable Stratified Attribution**

"Reproducible" claims only what we show: the gain is there under both protocols
and across five seeds on one fixed image set. "No Stable" states the
sample-size finding rather than a disagreement. We also took the opportunity to
name the intervention, which the old title did not: a reader searching for bone
suppression in chest radiography would not have found this paper, although
testing that specific proposal from Horry et~al. is what it does.

The title has been updated in the manuscript, the separate title page and the
Editorial Manager submission metadata, since the published title is taken from
the metadata rather than from the source file.

### 6. Interpreting the disagreement, and multiplicity

> *The per-stratum intervals overlap substantially, so the disagreement is
> compatible with noise, and no test of heterogeneity is given... the ten-fold
> p-values are smaller largely as a result of seed-averaging. Surviving a
> multiplicity correction also does not make an attribution the correct one. I
> would drop the preference for either attribution.*

**We have done exactly that, and three new analyses support it more strongly than
we expected.**

- **The multiplicity table is deleted**, along with every argument resting on it.
  The reviewer identified the circularity correctly: the ten-fold *p*-values are
  smaller largely *because* of seed-averaging, so "survives Bonferroni independent
  of the seed-averaging argument" was not independent of it at all. Two further
  passages that referenced that table (Methods and Limitations) are revised, as is
  the Discussion paragraph that was built on it.

- **A heterogeneity test is now given** (`protocol_heterogeneity.py`). Paired
  bootstrap on the difference-of-differences, same image indices across all twelve
  runs, threshold recomputed per resample:

  | Metric | 10-fold | LOO | Gap | 95% CI | p | BH q |
  |---|---|---|---|---|---|---|
  | CPM | +2.9 | +4.3 | −1.4 | [−5.5, +1.8] | 0.322 | — |
  | Level 1 | −0.8 | +0.0 | −0.8 | [−7.0, +5.8] | 0.898 | 0.898 |
  | Level 2 | +1.4 | +17.2 | −15.9 | [−29.0, −3.0] | 0.016 | 0.073 |
  | Level 3 | +1.6 | +4.0 | −2.4 | [−16.4, +8.1] | 0.478 | 0.598 |
  | Level 4 | +6.3 | +13.2 | −6.8 | [−17.7, +4.6] | 0.374 | 0.598 |
  | Level 5 | +10.0 | −16.7 | +26.7 | [+3.6, +53.0] | 0.029 | 0.073 |

  The protocols **agree** on the aggregate (p = 0.32), which strengthens the main
  finding. Levels 2 and 5 are nominally heterogeneous but neither survives
  Benjamini–Hochberg.

- **The framing was wrong, and the correct framing is simpler.** We had attributed
  the disagreement to the *protocol*. It is not a protocol effect. We ran the
  stratified differences per seed within ten-fold alone (`perseed_strat.py`):

  | Stratum | min | max | **range** | pooled (5 seeds) |
  |---|---|---|---|---|
  | 1 | −16.0 | +12.0 | **28.0** | −0.8 |
  | 2 | −13.8 | +6.9 | **20.7** | +1.4 |
  | 3 | 0.0 | +6.0 | 6.0 | +1.6 |
  | 4 | +2.6 | +10.5 | 7.9 | +6.3 |
  | 5 | −8.3 | +25.0 | **33.3** | +10.0 |

  The "winning" stratum moves across levels 1, 4 and 5 on seed changes alone —
  one seed puts the largest gain on level 1, the stratum we had called resistant.
  Every protocol gap in the table above fits inside the range a seed change
  produces within one protocol (level 2: gap 15.9 against range 20.7; level 5: gap
  26.7 against 33.3). **Changing the protocol is not needed to produce
  disagreement of that size; changing one seed suffices.** The old framing was
  further confounded because the two arms differed in protocol *and* in number of
  seeds.

  Sections 4.8 and 4.9 are rewritten accordingly. The claim is now that at this
  sample size per-stratum attribution is unstable — not that two protocols
  disagree. The closing sentence of that section: *"That is not a weaker claim
  than the one it replaces; it is the same claim with the part we could not
  support removed."*

- **No stratified difference survives the two-level bootstrap**, including the
  level-4 result that was the paper's only stratified claim: [+1.9, +11.8] under
  image resampling becomes [−0.0, +14.1] when seeds are resampled too.

- **Bootstrap *p*-values**: how they are computed is now stated in Section 3.6 —
  two-sided, read off the same resample distribution as the interval, floored at
  1/(B+1).

### 7. Possible leakage through the bone-suppression network

> *Was it retrained within each CV fold? If not, the bone-suppressed channel of
> every test image came from a network that saw that exact image... If U-Net
> training was not fold-internal, please re-run with fold-internal training, or at
> least quantify the effect.*

**It was not fold-internal, and this was the most serious issue in the report. We
ran the experiment.** New Section 4.7.

Fold-internal retraining would confound removal of leakage with a weaker
suppression network (241 pairs do not divide into ten usable training sets), so we
used a design that holds training-set size fixed: the 241 pairs were split into two
disjoint halves, one U-Net trained on each, and every JSRT image assigned the
channel from the network that did **not** see it. Both channels therefore come from
a 120-pair network; only the seen/unseen relationship differs.

| Seed | Seen by U-Net | Unseen | Δ |
|---|---|---|---|
| 0 | 43.6 | 41.8 | +1.8 |
| 1 | 45.9 | 44.8 | +1.1 |
| 2 | 41.9 | 42.1 | −0.2 |
| 3 | 41.8 | 42.6 | −0.9 |
| 4 | 42.9 | 45.1 | −2.3 |
| **Mean ± SD** | 43.2 ± 1.7 | 43.3 ± 1.6 | **−0.1 ± 1.6** |

**Leakage effect: −0.1 [−1.7, +1.2], p = 0.82.** Positive in 2 of 5 seeds.

The bone-suppression gain measured against the clean channel is **+2.9
[+0.9, +4.8], p = 0.007**, against +2.8 [+0.7, +4.5] with the leaky channel — equal
or marginally larger, and matching the original +2.9 exactly. **The finding is not
a leakage artefact.**

A secondary result: both channels come from networks trained on half the data and
still yield +2.9, so the amount of suppression training data is not decisive
either.

We record one methodological lesson in the paper. Seed 0 alone gives +1.8, which
would have supported "leakage may account for more than half the gain". Seed 4
gives −2.3. Seed 0 was the extreme of the five. Stopping at one pair would have
produced a confidently wrong conclusion about the paper's central result — the
paper's own thesis applied to its own workflow.

**Also addressed:** the six JSRT images with no BSE-JSRT counterpart are now
stated and their handling described (Section 4.7). The U-Net architecture, loss and
training schedule are now in Methods ("The bone-suppression network"): four-level
U-Net, 48 base channels, 512 × 512, 80 epochs, AdamW at 1e-3, batch 4, 10% held
out, MSE + 0.5(1 − SSIM). We also now disclose that at inference the suppressed
output is applied only inside an estimated lung mask and blended with the original
at weight 0.7, so the second channel is a partially suppressed image rather than a
full soft-tissue reconstruction.

### 8. The "floor" in the most subtle stratum

> *The data cannot exclude a moderate improvement... I would ask that this be
> framed as absence of evidence of improvement rather than evidence of resistance.
> The statement that "scale of pre-training does not address it" also rests on one
> frozen foundation model at 512 × 512... Resolution is a simpler explanation.*

**Agreed on both, and the reviewer's arithmetic checks exactly.** The section is
retitled **"No Evidence of Improvement in the Most Subtle Stratum"** and rewritten.

Clopper–Pearson exact intervals, now in the text:

| Detected | Sensitivity | 95% CI |
|---|---|---|
| 0/25 | 0.0% | [0.0, 13.7] |
| 1/25 | 4.0% | [0.1, 20.4] |
| 2/25 | 8.0% | [1.0, 26.0] |

The paired difference is −0.8 [−8.6, +7.5] under the pooled estimator and
[−12.0, +11.5] under the two-level bootstrap. We now state that these data are
compatible with no change and with a moderate improvement alike, and that the
correct reading is absence of evidence. The Abstract, the contributions and the
Conclusion are revised to match. We also note (item 6) that one seed puts the
largest bone-suppression gain on this very stratium, which is further reason not
to call it resistant.

**On resolution — the reviewer's figures are right and we have checked them.**
JSRT is digitised at 0.175 mm over 2048 px, a 358.4 mm field of view; at 512 px
this is 0.70 mm/px, so a 5 mm nodule spans 7.1 px and a 10 mm nodule 14.3 px.
RAD-DINO uses 14 × 14 patches, so the smallest lesions in this stratum occupy
roughly half a patch to one patch. The paper now **withdraws** the claim that scale
of pre-training fails to address the hardest stratum, and says only that at
512 × 512 this stratum sits at a level indistinguishable from chance and that we
cannot say whether representation or resolution is responsible. A tiled or
higher-resolution variant is named as the experiment we did not run.

### 9. The JSRT hit criterion

> *A 15-mm radius is generous... a similar sweep on JSRT (for example 7.5 mm, or
> nodule radius plus a fixed margin) would strengthen the stratified analysis.*

**Done.** The concern is well founded and specific to the stratified analysis:
subtle nodules are smaller, so a fixed generous radius could inflate their
sensitivity relative to the clear ones, in the direction that would flatten our
stratified gradient. The new **Section 4.8, Table 7** reports the sweep.

We could not produce it from stored results. Our released score files record,
per image, the score of each nodule *already matched* at the fixed radius plus
the scores of the false-positive peaks — not the peak coordinates. We therefore
re-ran all ten configurations (five seeds × two channels) with peak coordinates
and nodule geometry retained, and re-matched those same runs at five
tolerances. Score files now carry peak coordinates and per-nodule geometry, so
this question is answerable in future without retraining; this is stated in the
reproducibility paragraph of the Introduction.

Two of the five rules are fixed radii (15 mm, and the reviewer's 7.5 mm). The
other three are the reviewer's second suggestion, nodule radius plus a margin:
*radius*+0, +5 and +10 mm, which vary per nodule (for *radius*+0, 2.5 to 30 mm,
median 7.5 mm). We agree these are the sharper test, because a single fixed
radius is necessarily lenient on small nodules and strict on large ones.

| Tolerance | Median | A (3-channel) | B (+bone supp.) | Difference [95% CI] |
|---|---|---|---|---|
| fixed 15 mm *(the paper's)* | 15.0 | 39.7 ± 0.7 | 43.2 ± 1.1 | **+3.5 [+1.2, +5.8]** |
| fixed 7.5 mm | 7.5 | 36.4 ± 1.0 | 39.4 ± 1.7 | **+3.0 [+0.9, +5.1]** |
| *radius*+0 | 7.5 | 38.2 ± 1.2 | 41.1 ± 0.7 | **+2.9 [+0.7, +5.0]** |
| *radius*+5 | 12.5 | 39.8 ± 0.8 | 43.3 ± 1.1 | **+3.5 [+1.2, +5.8]** |
| *radius*+10 | 17.5 | 40.3 ± 0.7 | 43.8 ± 0.7 | **+3.4 [+1.2, +5.8]** |

Tightening the criterion costs absolute performance, as it must — CPM in the
suppressed arm falls from 43.2 to 39.4, and the share of nodules with any peak
inside tolerance from about 68% to about 58%. The difference does not follow it:
it stays between +2.9 and +3.5 with every interval excluding zero. The
aggregate gain is not an artefact of a lenient matching radius.

**The reviewer's prediction about the stratified analysis is borne out.** At
7.5 mm the gradient across subtlety largely disappears: per-stratum differences
are +0.8, +0.7, +0.0, +6.8, +3.3 for levels 1–5, against −0.8, +2.8, +3.2,
+5.8, +5.0 at 15 mm. Level 4 is the only stratum whose interval excludes zero
at four of five tolerances, and under *radius*+0 it reaches zero exactly
(+5.3, [+0.0, +12.1], p = 0.056). This is the same conclusion our Section 4.10
reaches from the seed analysis, now reached independently by changing the
matching rule instead: the aggregate effect survives, no per-stratum
attribution of it does.

**One number needs declaring, because it would otherwise read as an
inconsistency.** The fixed-15 mm row above gives +3.5, where our primary
analysis reports +2.9 for the same configurations. These are not the same runs.
The server was rebuilt from backup after the hardware failure described under
item 3, with a different CUDA library version, and individual runs are not
bit-reproducible across that change: per-seed CPM moves by up to about 2 points
while the five-seed average is stable to a few tenths. We had already measured
this, in the leakage experiment of Section 4.7, where the arm reproducing the
original configuration gave 43.6/45.9/41.9/41.8/42.9 against the original
42.1/44.8/42.0/42.9/44.7 — per-seed differences up to 1.8 points, means
matching to 0.1. The 0.6-point gap between the two fixed-15 mm estimates sits
inside that spread.

This is why Table 7 carries its own fixed-15 mm row rather than comparing a new
7.5 mm figure against the published 15 mm one. Comparing across machines would
have mixed two sources of variance — exactly the error this paper documents. We
also verified that our re-matching code reproduces, on each of the ten stored
files, the matching the original evaluation performed: identical CPM to six
decimal places and identical thresholds at all six operating points, in all ten
files.

### 10. Augmentation experiments

> *The augmentation itself is not described in Methods beyond "eight variants per
> image"... Before attributing it to the frozen backbone, please rule out
> implementation problems. Is the heatmap target transformed together with the
> image? Is the bone-suppressed channel transformed identically, or recomputed?
> Does the eight-fold increase in samples per epoch interact with the fixed
> 60-epoch schedule?... Table 8 shows only levels 1, 3 and 5... please clarify
> whether the no-augmentation arm is the five-seed mean.*

**We audited the code as asked. Two of the three implementation questions turned
up real problems; pursuing the residual turned up two more, and in the end both
the attribution and the measurement are withdrawn.** New Section 4.13, with the
rebuilt contrast in Section 4.11.

**Augmentation is now fully described in Methods** ("Augmentation"): eight variants
per image, variant 0 the unmodified image; rotation U[−7°, +7°], isotropic scale
U[0.93, 1.07], translation U[−4%, +4%] of the side, composed into one affine matrix,
bilinear resampling; then gain U[0.90, 1.10], offset U[−0.05, +0.05] on the unit
interval, gamma U[0.85, 1.18].

**(i) Is the heatmap target transformed with the image? Yes.** Nodule centres are
carried through the same affine matrix and the Gaussian target is rebuilt from the
transformed centres. One inconsistency is now disclosed: the frozen pipeline drops
a centre displaced outside the frame, the fine-tuned pipeline retains it.

**(ii) Is the bone-suppressed channel transformed identically, or recomputed?
Transformed, not recomputed — but the intensity perturbation is not shared, and
this is a defect.** The suppressed channel is read from the precomputed image and
carried through the identical affine matrix, which is correct. The intensity
jitter, however, is drawn separately: in the frozen pipeline each channel draws its
own gain, offset and gamma from the same advancing generator, so **the two channels
receive different intensity transforms**; in the fine-tuned pipeline the jitter is
applied to the original channel only, leaving the suppressed channel unperturbed.
The border extrapolation mode also differs between the two pipelines (replicate vs
reflect). Under augmentation the second channel is therefore no longer the
bone-suppressed counterpart of the first at matched intensity, and it departs from
it differently in each experiment.

This affects augmented arms only. The non-augmented arms run with a variant cap of
one and see variant 0, for which no intensity perturbation is applied, **so the
bone-suppression results of Sections 4.4, 4.6, 4.7 and 4.8 are untouched**, a
point we return to below with a direct measurement rather than an argument.

**(iii) Does the eight-fold increase interact with the fixed 60-epoch schedule?
Yes.** An epoch iterates over all image–variant pairs, so an eight-variant arm
performs eight times as many optimiser updates per epoch as its one-variant
control, while the cosine schedule advances once per epoch with T_max = epochs.
Both arms traverse the same learning-rate curve; the augmented arm takes eight
times as many steps at every point on it. The contrast is thus a joint
manipulation of data diversity and optimisation budget.

**Consequence — the three runs are no longer outstanding, and neither the
attribution nor the measurement survived them.** We made all three, over five
seeds each, with the seeding also repaired (new Section 4.11, Table 11):

| Arm | CPM (mean ± SD) | Δ vs. no aug. [95% CI] | Sign |
|---|---|---|---|
| No augmentation | 42.8 ± 1.5 | — | — |
| + geometric only | 45.4 ± 0.8 | +2.6 [−0.0, +5.4] | 5/5 |
| + intensity only | 43.2 ± 1.1 | +0.4 [−1.1, +1.9] | 2/5 |
| + both | 44.5 ± 0.8 | +1.6 [−0.8, +4.1] | 5/5 |
| + both, unmatched budget | 40.9 ± 3.0 | −2.0 [−5.1, +0.9] | 1/5 |
| ⤷ and split channel jitter | 39.7 ± 2.0 | −3.1 [−6.2, −0.5] | 0/5 |

Switching augmentation on in a corrected pipeline costs **nothing**: no arm sits
below the baseline. We therefore withdraw the measurement as well as the
attribution. We also report, without proposing a mechanism, that the gain is
carried by the geometric component and that intensity perturbation is inert, and
that the seeding repair moved the point estimates by about one CPM point — a
third source of run-to-run variation, which we now name as such.

**We then pursued the gap further than the reviewer asked, and found what the
implementation had done.** Reinstating both confounds recovers only 3.1 of the
22.1 points. Rather than leave nineteen points unexplained we re-ran the exact
published configuration against its own feature cache: it gives 25.1 ± 1.9 over
five seeds, with the published 21.2 inside that spread, so the published number
is not an unlucky draw but a property of that cache. A direct probe then
identified the fault. Training a head on the untransformed variant only and
applying it to the seven augmented variants asks whether each stored feature map
carries the coordinates of the transform that produced it:

| | published cache | rebuilt caches |
|---|---|---|
| untransformed variant | 100% | 100% |
| augmented variants 1–7 | **50.7%** | 97% |

Chance here is 59%, not zero: labelling every variant with its *untransformed*
coordinate still succeeds most of the time, because the median nodule
displacement of 19 px is below the 21.4 px tolerance. The published cache scores
below chance. Three further measurements locate the fault — it is not a shift of
the variant index (no other variant's label fits better), it is per-image rather
than per-variant (bimodal over images: 20% score 6–7 of 7, 37% score ≤2), and
the affected images fall in blocks of the sorted image list rather than along a
gradient, with a correctly paired cache serving as the control for how image
difficulty varies along that list.

**The cause is two individually mild defects composing.** The per-variant
generator was seeded from Python's string hash, which is salted per process; and
the extraction script skips any variant whose feature file already exists while
rewriting the coordinate file for every image at the end of a run. Either alone
is survivable — salted hashing leaves a cache irreproducible but internally
consistent, and the resume path is harmless under stable seeding. Together, two
concurrent extractions over the same image list leave a cache in which some
images carry features from one random stream and coordinates from another.
Neither defect raised an error. Both are now disclosed in Methods and
Section 4.13, and the released code seeds each (image, variant) pair from a
`crc32` of its name.

**This also accounts for the fine-tuning comparison, which we had read as
confirmation.** The reviewer was right that one single-seed experiment could not
carry that weight, and the reason turns out to be stronger than the one given.
The fine-tuning code builds each augmented image and its target in a single call
inside the training loop and writes no cache, so it could not inherit the
mispairing; the frozen pipeline read the corrupted cache. The two rows of
Table 13 therefore differed in where their targets came from, and the
fine-tuned arm's 3.1-point penalty agrees to the point with the 3.1 points we
measure when the frozen arm is rebuilt with both original defects and correct
pairing. The 22-to-3 gap we attributed to backbone adaptation was the cache. A
confirmation obtained this way is not weak evidence but none.

**The mispairing accounts for the gap.** Three of the statements above rest on
measurement: the residual is a property of this cache, its augmented targets do
not match the images they are stored with, and no other property we tested
distinguishes it from a correctly paired cache. That mispairing of this extent
*produces* a gap of this size was an inference from those three, so we tested it
by corrupting a correctly paired cache the same way — the same 75% of images,
each given coordinates from an independent draw of the same transform
distribution — and retraining over five seeds.

Our first attempt at that test was a design error of exactly the kind this
manuscript is about, and we record it because the reviewer is entitled to see
it. The residual was measured between two arms differing in one factor, pairing:
both read unshared photometric parameters and both train at the unmatched
budget. We built the control on a cache with *shared* photometric parameters and
ran it at the *matched* budget — off on two axes at once. At the matched budget
the corruption costs 3.5 points [−7.6, +0.8], negative on all five seeds but
with an interval containing zero. Rather than reason from that figure we
rebuilt the control to match the contrast it was meant to explain.

It reconstructs the published arm:

| Cache | Pairing probe | CPM (5 seeds) |
|---|---|---|
| `features_aug` (published) | 50.7% | 25.1 ± 1.9 |
| `fx_bugmis` (corrupted to match) | 50.1% | 23.3 ± 1.3 |
| `fx_bug` (same code, correct pairing) | 97.4% | 39.7 ± 2.0 |

Paired, image-level, B = 3000: corrupted against its correctly paired twin,
**−16.5 [−20.9, −11.9]**, p < 0.001, negative on 5/5; the same quantity on the
published cache, −14.6 [−19.2, −10.0]. The published and deliberately corrupted
caches are **not distinguishable from one another**: −1.8 [−5.4, +1.9], p = 0.37
on the aggregate, with every stratified interval containing zero. The
stratified signature reproduces including its one null — levels 2 to 5 lose
between 14 and 30 points in both, while level 1 loses 1.6 [−6.7, +2.3] against
2.4 [−7.7, +2.7], a stratum already at the floor having nothing further to lose.

Two things follow, and both are in the manuscript (Section 4.11). The residual
is attributable to the mispairing rather than merely coincident with it. And the
damage interacts with the optimiser budget — 3.5 points at the matched budget
against 16.5 at eight times the steps — which is itself a result: corrupted
targets cost most where the head is given the most opportunity to fit them. We
had offered that interaction as a reading we declined to adopt because it was
convenient; it is now measured.

**What bounds the damage.** The mispairing reaches augmented variants only. The
untransformed variant is stored with the undisplaced coordinate and scores 100%
in both caches, so every arm that reads that variant alone — the unaugmented
baseline and **both arms of the bone-suppression contrast** — is unaffected. The
baseline reproduces to within a point across caches (42.8 here against 43.3
reported earlier), which is the visible form of the same fact.


**Table 11 (Table 8 as submitted) now shows all five levels**, from the same run:

| Level | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Δ | 0.0 | −20.7 | −26.0 ✱ | −26.3 ✱ | −41.7 ✱ |

Showing all five strengthens the description: the degradation is monotonic in
conspicuity and **three** levels exclude zero, not two. The Figure 2 caption, which
said no stratified difference resolves except at the two easiest levels, was
inconsistent with this and is corrected.

**On the no-augmentation arm:** the reviewer is right that it is a single run
(seed 42, `unet_kfold`), not the five-seed mean. The CPM of 43.3 **coincides
exactly with the five-seed mean**, which is why it looks like one. We now state
this coincidence explicitly, since unflagged it reads as an error.

**B = 2000 vs 3000 (also minor comment 7):** the reviewer is right that these
conflict, and checking which was correct mattered. We first "harmonised" the table
down to 2000, then looked at the run records: the augmentation and leave-one-out
branches genuinely used B = 3000 and only the five-seed branch used 2000. The
table was right and Methods was wrong. Methods is corrected and the per-analysis
value of B is now stated with each result.

### 11. External validation

**(a) Reconciling Section 4.13 with the Discussion.** Agreed, and the Discussion
paragraph was indeed left over from an earlier draft. It is rewritten to hold two
statements apart: the sweep bounds the *criterion* confound at about 2 CPM points
(at most 2.8), which is all it licenses; it does not make the two CPM figures
interchangeable, and the remaining ~26 points mix failure to transfer with every
other cohort difference. Section 4.13 previously called the remainder "a genuine
failure to transfer" and no longer does.

**(b) The matched row.** Correct. JSRT's tolerance is 21.4 px, so the matched row
is **14 px (≈21.6 px)**, giving CPM 15.7%, not the 21 px row. The text now uses
the 14 px row for the matched comparison and describes 21 px as a conservative
upper bound: the criterion explains **2.0 points** at the matched setting and **at
most 2.8** at the wider one. The table caption states this.

**(c) Image selection, normals, resizing.** Now described (Section 4.13, "How the
cohort was assembled"): all 826 training-release images with at least one
`Nodule/Mass` annotation plus 600 `No finding` images as negatives, giving 1,426;
2,580 reader boxes merged by IoU to 1,795 lesions. We explain why the training
release was used rather than the five-reader consensus test set — the per-reader
identities are what make the agreement-based difficulty index possible — and note
the cost in label noise. On resizing: images came from a redistribution as
512 × 512 PNGs, which is our working resolution, and box coordinates were rescaled
from the original DICOM dimensions in the release metadata rather than from the
PNG. We now state explicitly that VinDr pixel spacing varies and is not given for
every image, so the pixel sweep is a sensitivity analysis in pixels and not a
matched physical tolerance.

**(d) External result for the 3-channel configuration without suppression.**
**Done, and the answer is more informative than we expected.** This was the right
control to ask for. We trained a second head on the same 247 JSRT images with the
second channel replaced by a repeat of the first, and applied it to the same
external cohort. The two heads differ in exactly one thing — both are produced by
the same script from single unaugmented variants of the same images over the same
60 epochs, so the only change is the channel.

| Box margin | 3-channel repeat | + bone suppression | Δ [95% CI] |
|---|---|---|---|
| 14 px (matched) | 15.9 | 15.7 | — |
| 21 px | 16.5 | 16.5 | **+0.0 [−0.9, +0.8]**, p = 0.99 |

The channel is worth **nothing** externally, and every individual operating point
from 0.125 to 4.0 FP/image has an interval containing zero. At the matched
tolerance the suppressed channel is marginally behind.

We have put this in the Results (new Table 13 and the paragraph before it) rather
than in a limitation, because it sharpens the paper's own argument: the same
channel is worth +2.9 CPM points [+0.7, +5.1] internally, reproduces across five
seeds and both protocols, and survives the leakage control — and is worth nothing
measurable on a cohort the suppression network never saw. We state plainly what
we cannot distinguish: whether the U-Net fails to transfer, or whether the
detector fails to transfer far enough for the channel to matter. What the control
does establish is that the external drop is **not** an artefact of carrying an
out-of-domain channel along, since removing the channel recovers none of it.

One incidental check worth recording, since it bears on how the external numbers
should be read: we confirmed that `raddino_export_head.py` trains on variant 0
only (`keys = [f"{s}_v0" for s in stems]`), so neither external head saw
augmented data. Had the original external head been trained with the eight-variant
augmentation, the external figures would have been confounded with the 22-point
augmentation penalty. They are not.

**(e) Regression instead of cross-tabulation.** Done, and we should record that
the regression had been *run* for an earlier draft but never written into the
manuscript; it is now in Section 4.14 as Table 14 (`vindr_regression.py`). We
used logistic regression with a **cluster bootstrap by image** rather than a GEE,
because the dependent variable "was this lesion detected" depends on the FROC
threshold, which is a function of the whole sample; a GEE treats the outcome as
fixed and cannot represent that uncertainty, whereas the cluster bootstrap
recomputes the threshold inside each replicate. Both covariates in one model:

| Covariate | Odds ratio | 95% CI |
|---|---|---|
| Readers marking the lesion (+1) | 1.61 | [1.37, 1.91] |
| log equivalent side (+1) | 2.05 | [1.80, 2.33] |

Each coefficient is adjusted for the other and neither interval contains 1, so the
two axes are genuinely independent — a stronger result than the 3 × 3 table. **Table 15 now carries an interval in every
cell** (`vindr_crosstab_ci.py`, released). The 16-lesion cell gives 18.8%
[0.0, 43.8], flagged in both caption and text as not to be relied on, exactly as
the reviewer warned. Recomputing the table also dissolved its one anomaly: the
non-monotone step at large lesion size is 27.6% against 29.1%, a 1.5-point gap
between cells whose intervals overlap almost entirely, so it needs no
explanation beyond sampling. The earlier draft had discussed it as though it
required one. Tertile boundaries are now recomputed inside each bootstrap
replicate, as the operating threshold already was, since both are functions of
the sample.

**(f) 1-of-3 agreement mixes low conspicuity with possible false annotations.**
Agreed; the Abstract wording is revised and the limitation stated where the index
is introduced.

### 12. Single-seed results (Tables 1–2, Section 4.2)

> *Section 4.2 is titled "Stratification Reverses the Ordering"... I could not
> find that phenomenon in the seeded results... Figure 2 plots three RAD-DINO
> configurations, not the Table 2 configurations.*

**All three points are correct.** Section 4.2 is retitled **"An Illustration,
Without Inference"**, and the text now states that the seeded experiments **do not
reproduce** the easy-for-hard trade-off those two tables suggest — the reviewer
looked for it and it is not there. The Discussion paragraph "What stratification
buys" is rewritten: both outcomes lead to the same conclusion, that an aggregate
figure alone is insufficient to report, so the argument does not need the
single-run trade-off.

The sentence claiming Figure 2 "shows the same table with its intervals drawn" was
wrong — a line we added ourselves during an earlier revision — and is corrected.
Figure 2 plots three seeded RAD-DINO configurations.

Both tables carry a note that they vary two factors at once and that no claim
rests on them. We have kept them in the main text rather than the supplement
because Section 4.2's purpose is to show what stratification looks like before any
inference is attempted, but we will move them if the editor prefers.

### 13. Missing methodological detail

**All items are now in Section 3.4 (Implementation Details), which was added for
this revision:**

| Requested | Where |
|---|---|
| Decoder architecture | "Detection head and targets" — both backbones, channel widths, strides, output bias −2.19 |
| Optimiser, LR, schedule, batch, epochs per configuration | "Optimisation" |
| Exact form of the focal MSE loss | "Loss" — CornerNet form, α = 2, β = 4, clamp 1e−4, positive term ×40, AMP disabled |
| Two-channel input to one-channel ResNet | "Two-channel input to a one-channel backbone" — and see item 3, where this was also a defect |
| CBAM placement | "Detection head and targets" — between backbone features and decoder |
| NIH pre-training task and schedule | "NIH pre-training" — 14-label classification, stopped at epoch 6, val AUC 0.784 |
| Hyperparameter choice and test-data independence | "Optimisation" — no search was run; values fixed during earlier development **on the same dataset**, so they are not independent of the test data, stated as a limitation |
| Pooling scores across fold models | "Pooling scores across folds" — no calibration applied; the assumption is weakest under leave-one-out, where 247 models are pooled, which we give as a further reason to treat ten-fold as primary |
| Which protocol is primary | "Evaluation protocol" — **corrected**. The submitted version named leave-one-out as primary, a sentence left over from a draft in which Tables 1 and 2 were the headline result. Every multi-seed analysis in this paper runs under ten-fold, so ten-fold is now named as primary and leave-one-out as the second protocol. The two statements had contradicted each other on the same page |
| Augmentation | "Augmentation" (new, item 10) |
| Bone-suppression network | "The bone-suppression network" (new, item 7) |
| `--max-variants` | Now stated; see below |

**Three reproducibility gaps we found while writing this section, which we would
rather disclose than have found for us.** First, the variant cap is a command-line
setting and our result files log the number of variants *available* in the feature
directory (8) rather than the number *used* (1 for the non-augmented arms).
Second, those files record the seed and the fold count but **not** the epoch
count, the feature-cache directory, or the variant-sampling rule — which are
exactly the three settings that distinguish the arms of Table 11 from one another,
so a stored result does not identify the configuration that produced it. We
recovered the commands behind the published numbers from shell scripts rather than
from the result files. Third, and most seriously, `PYTHONHASHSEED` was unset while
a per-image random seed was derived from Python's string hash, so no augmented
feature cache we built is regenerable; that defect is the first half of the
mispairing described under item 10. All three are stated in Methods and in the
Reproducibility section, and the released code writes the three missing fields and
seeds from a `crc32` instead.

**A fourth gap, found while preparing the release itself.** The repository our
Declarations and Reproducibility section point to had never actually received the
score files: the directory holding them was excluded by a `.gitignore` entry, so
the public repository stood as it had at first submission while the manuscript
said that every interval could be recomputed from released scores. It now carries
the per-image scores for the five-seed frozen-backbone comparison, for both
cross-validation protocols, for the fine-tuning contrast and for the external
testing, together with an index recording which file supports which table. The
runs behind Tables 4, 6, 7 and 12, and behind the reimplemented arms of Table 11,
were produced on a machine we lost access to during this revision and are not in
the release; two scripts the paper names, `jsrt_tolerance.py` and
`test_aug_fix.py`, are on that same machine. The manuscript now states which
scores are released and which are not, in place of the earlier claim that all of
them were. We note also that one released file, the seed-pooled interval, was
stored at B = 500 and has been regenerated at the B = 3000 the paper reports; it
gives +2.9 [+0.6, +5.0] against the published [+0.7, +5.1], a difference of 0.1 at
each bound that is the width of bootstrap RNG drift at this B. We did not search
for an RNG seed reproducing the published bound.

**On RAD-DINO pre-training contamination:** confirmed, and now in Related Work.
Table D.1 of the RAD-DINO report names six sources — BRAX, CheXpert, MIMIC-CXR,
ChestX-ray14, PadChest, and a private in-house cohort of 90,000 — totalling
838,336 images; the released public checkpoint excludes the private cohort,
leaving 748,336. **JSRT is not named anywhere in that table, and VinDr-CXR appears
in that work only as a classification evaluation set, not in pre-training.** We
note that we have not audited the published image list case by case. We also now
disclose an overlap that concerns our own design: ChestX-ray14 contributes 112,120
images to RAD-DINO's pre-training and is also the corpus we use to pre-train the
ResNet-34 encoder, so the two backbones are not independent in their pre-training
data — though neither has seen JSRT.

### 14. Related work and positioning

**Four paragraphs added to Related Work**, following the reviewer's suggestion:

- **Hidden stratification** — positioning our case against the general problem.
  Oakden-Rayner et al. address *unlabelled* subgroups; we are in the easier case
  where a difficulty scale exists, and our contribution is what happens next: having
  the labels is not sufficient, because at this sample size the per-stratum
  estimates are themselves too unstable.
- **Variance in machine-learning benchmarks** — Bouthillier et al. decomposed
  variance sources systematically outside medical imaging; our measurements are
  consistent with theirs on a much smaller dataset.
- **FROC methodology** — including why we do *not* use JAFROC: our comparison is
  between algorithms on a fixed case set rather than between readers, and the
  central difficulty is sample size, which a more sophisticated test does not
  remove.
- **What this paper is** — repositioning the contribution explicitly, as the
  reviewer suggested: not a new method and not a new evaluation paradigm, but a
  worked case study documented closely enough — *including the analyses that failed
  and the defects we found in our own code* — that a reader can judge each step.

The new citations are complete: Oakden-Rayner et al. (ACM CHIL 2020, pp. 151–159,
doi:10.1145/3368555.3384468), Bouthillier et al. (Proc. MLSys 3, pp. 747–769, 2021 —
MLSys issues no DOIs, so the entry carries the proceedings URL), and, for the FROC
methodology, both Chakraborty & Winter (Radiology 174(3):873–881, 1990,
doi:10.1148/radiology.174.3.2305073) for the origin of the free-response analysis and
Chakraborty (CRC Press, 2017, doi:10.1201/9781351228190) for the significance-testing
procedures the sentence refers to.

---

## Reviewer #3 — Minor comments

| # | Comment | Response |
|---|---|---|
| 1 | JSRT "14 medical centres" vs "single-centre" / "one institution" | **Corrected, and this was worse than an inconsistency** — the two wrong statements were in the *Limitations*, so the paper was claiming a limitation it does not have. JSRT is multi-centre in origin. Revised to say it is multi-centre in origin but distributed as a single fixed set, so our intervals describe resampling within that set and not variation across institutions. |
| 2 | Abstract says "every figure carries an interval", untrue of Tables 1–2; abstract is long | Changed to "Every **seeded** result carries…". On length: the Abstract is 490 words against 467 in the submitted version, so it has grown by 23 despite now reporting the leakage experiment, the two-level bootstrap and the two withdrawals. **We were not able to retrieve the journal's abstract limit and would welcome instruction**; we can cut to 250 words, or to any stated limit, on request. |
| 3 | "four to eight percentage points" wrong for level 3 | Corrected to "two to eight", with the arithmetic given: one nodule moves sensitivity by 100/n, so 2.0 points at level 3 (n = 50) and 8.3 at level 5 (n = 12). |
| 4 | r = 0.999 likely computed on five category means | **The reviewer is correct, and we have now verified it against the source.** Shiraishi et al. (2000, p. 73) report the coefficient for "the relationship between the degree of subtlety and the average confidence rating score (maximum = 50)"; their Fig. 4 plots five points, one per subtlety degree. The Introduction now states this directly — computed across the five category means, not across individual nodules — and draws the consequence the reviewer intended: the coefficient establishes that the five levels are ordered as intended and well separated on average, but not that any one nodule is correctly placed. |
| 5 | Figure 1 unpaired bands visually contradict the paired analysis | The caption now states that the bands are unpaired and that the paired analysis is the inferential one. A paired-difference panel is a good suggestion and we will add it if the editor would like the figure recut. |
| 6 | Figure 2 caption conflicts with Table 8 on level 3 | Corrected. The caption was a "takeaway" line we added in an earlier revision and it was wrong; with all five levels now shown, three exclude zero. |
| 7 | B = 2000 vs B = 3000 | Harmonised the right way round — see item 10. The table was correct and Methods was wrong; B is now stated per analysis. |
| 8 | Table 3 seed 3 and Table 4 seed 1 rounding | Rounding, as the reviewer supposed; differences are computed from unrounded CPMs. A footnote now says so. |
| 9 | Table 6 should give all leave-one-out intervals | Done — all intervals shown, so the overlap between protocols is visible. |
| 10 | Table 11 bin boundaries overlap | Defined as half-open: [11, 17), [17, 36). |
| 11 | Contribution 8: "one to two orders of magnitude" | Corrected to "one to two" with the factor given (36 to 150). |
| 12 | AMP underflow and GradScaler | Methods now states that loss scaling was not tried, that the run is short enough in full precision that the saving was not worth a second failure mode, and that this is a limitation of our setup rather than a claim about AMP. |
| 13 | Rhetorical, self-referential register; repetition across sections | Accepted and acted on, with one honest caveat. We cut the two sentences quoted plus twelve more of the same kind ("this is the paper's own thesis applied to its experimental design", "which is the point", "we report this plainly because it bears on the paper's argument", and the "worth stating/recording" tic), and rewrote the Discussion and Conclusion to state conclusions rather than re-report figures: Discussion 1,617 to 1,364 words, Conclusion 587 to 431. On repetition we measured it rather than guessing — scanning the typeset body for repeated nine-word spans found three substantive duplications (the frozen-backbone explanation given twice, the exact-interval sentence twice, the seed-mean caveat twice), all now removed. What remains repeated is two lines of methodological boilerplate in table captions, which we have kept so that captions stand alone. **The caveat:** the paper is 42 pages against 25 as submitted, because this revision adds five Results subsections (22 against 17) and six tables (18 against 12) that the reviews asked for, together with the experiments behind them. The compression recovered one page; it could not offset seventeen. If the editor sets a length, we will cut to it and say which analyses moved to supplementary material. Separately, we found on re-reading the author instructions that our abstract had exceeded the journal's 150–250 word limit since first submission (474 words then, and longer after this revision's additions); it is now 248 words, and the build script gates on the limit so it cannot drift again. |
| 14 | Reference 8 (RAD-DINO) published in Nature Machine Intelligence (2025); check reference 5 | RAD-DINO updated to the published version with DOI 10.1038/s42256-024-00965-w; the arXiv title has no "RAD-DINO:" prefix and the corrected title is used. Volume and article number are supplied, as are reference 5's. More broadly: 6 of 13 entries lacked volume or pages and 8 lacked a DOI; the whole bibliography has now been completed and machine-audited against Crossref by DOI, which also caught two author lists of our own that were short by one name each. |
| 15 | Ethics and data-use statement, including licence terms for the Kaggle redistributions | Done — see below, since the point deserves more than a table row. |

---

## Reviewer #4

**Formatting of statistical notation.** Reviewer #4 reports missing brackets in
confidence intervals, a missing ± in "Mean ± SD", and a malformed "Δ [95% CI]"
header. We checked the PDF that Editorial Manager generated for review and these
characters are present and correct in all four locations cited: `[−0.9, +6.3]`
carries both brackets, `Mean ± SD` carries the symbol, and the Δ header is intact.

We do not raise this to dismiss the comment. The same class of report has now
reached us three times from three independent readers of the same region of the
paper, which makes a rendering problem on the reader's side the likely common
cause — mathematical-mode characters being dropped by text extraction or by a
particular PDF viewer. We can now be more specific about the likely mechanism. Extracting text from
our own compiled PDF shows that LaTeX's math mode emits these glyphs at
unusual code points: the minus sign comes out as U+2212 MINUS SIGN rather than
an ASCII hyphen (110 occurrences) and Δ as U+2206 INCREMENT rather than U+0394
GREEK CAPITAL DELTA (10 occurrences). Any reading path that normalises or drops
code points outside a common subset will mangle exactly the notation reported
as broken, while the rendered glyphs remain correct. That is consistent with
three independent readers reporting the same fault in the same region.

Since we cannot fix what is already correct in the source, we have reduced our
reliance on those characters where it costs nothing: interval notation is now
introduced explicitly at first use in the Abstract, and the revision is
submitted as LaTeX source so the editorial office can regenerate the PDF. If it
would help, we can replace math-mode Δ with the word "difference" in table
headers.

**Table 8 (now Table 10), no-augmentation arm.** Reviewer #4 suspected this arm is a single run
rather than the five-seed mean, because its CPM of 43.3 matches the five-seed mean.
This is correct, and the match is a coincidence: it is seed 42 alone, and 43.3
happens to equal the five-seed average. This is now stated in the table caption and
the text, since left unflagged it reads as an error. See item 10.

---

## Minor comment 15 — ethics and data-use statement

This is in the revised Declarations as an expanded **Ethics approval**
paragraph and a new **Data use and licensing** paragraph. Because Springer's
blinded review copy omits Declarations, we reproduce the substance here.

**Ethics.** The study is a secondary analysis of imaging that was already public
and already de-identified by its originators. No approval was sought or
required: no human participants, no recruitment, no intervention, no contact
with patients or clinicians, no access to identifiable records, notes or linkage
keys, and no new imaging. We did not attempt re-identification, and no analysis
is conducted at the level of an individual patient. For VinDr-CXR the data
providers state that informed consent was waived because the retrospective
collection did not affect clinical care and identifiable information had been
removed.

**Licensing — and where a displayed licence cannot be relied on.** The reviewer
is right to ask specifically about the Kaggle routes, because checking them
turned up a problem we should state rather than paper over. Three of our four
datasets reached us through community redistributions, and we checked each
licence field directly:

| Dataset | Route we used | Licence as displayed |
|---|---|---|
| JSRT images + subtlety ratings | Kaggle `raddar/nodules-in-chest-xrays-jsrt` | **Unknown** |
| BSE-JSRT (241 pairs) | Kaggle `hmchuong/xray-bone-shadow-supression` | **CC0: Public Domain** |
| VinDr-CXR | VinBigData Kaggle competition, via a resized-PNG redistribution | **Unknown**, with a notice that use constitutes acceptance of the competition rules |
| NIH ChestX-ray14 | NIH Clinical Center release | NIH terms for research use |

Two of the three display "Unknown". The third displays CC0, but that label was
applied by a redistributor who originated neither the radiographs nor the
bone-suppressed versions, so **we do not treat it as the governing licence.**
The Declarations now say so explicitly and name Shiraishi et al. (2000) and
Juhász et al. (2010) as the terms we regard as controlling. We also record that
the official English-language JSRT database pages at `db.jsrt.or.jp` did not
resolve when we checked them for this statement, which is part of why a
redistribution route was used at all.

For completeness we state what we did **not** use: the PhysioNet release of
VinDr-CXR v1.0.0 is a restricted-access resource under the PhysioNet
Credentialed Health Data License 1.5.0, requiring credentialing, CITI training
and a signed data use agreement. We did not obtain it, so the five-reader
consensus test split available only there is outside this work — which is also
why our difficulty index uses the three-reader training split, as Section 4.13
explains.

All use was non-commercial academic research. The Declarations encourage readers
building on this work to obtain the data from its originators rather than from
the redistributions we used.

---

## Changes we made that no reviewer asked for

Four, all disclosed here so they are not discovered as surprises.

**1. Figures 1 and 2 no longer plot the augmented arm.** In the submitted
version both figures carried three RAD-DINO configurations, the third being the
augmentation run we now show to have trained on a mispaired feature cache
(Major 10). We have withdrawn that measurement, and a reader who takes in a
figure without reading its caption reads a ranking of three configurations, one
of which no longer stands. We kept the superseded numbers in Tables 11 and 13,
where a caveat sits in the cell beside them, and removed them from the figures,
where it cannot. The two remaining arms are the same runs as before, resampled
with the same seed; nothing else in either figure changed. The reasoning is
stated in Section 4.13 so the asymmetry is on the record.

**2. The abstract now names the method.** Neither the title nor the abstract
previously said what kind of system was evaluated. A reader searching for
deep-learning nodule detection would not have found the paper, and CLAIM item 1
requires the category of technology in the title or abstract. The Methods
sentence now names the convolutional heat-map detector, the frozen
self-supervised vision-transformer features, and the ResNet-34 backbone. The
abstract is 249 words, within the journal's 150–250 range; it was 474 words as
submitted, which we did not notice at the time and correct here.

**3. A completed CLAIM 2024 checklist is supplied as Online Resource 1,** with a
statement in Declarations, following the journal's instruction that adherence to
an EQUATOR-hosted reporting guideline be summarised in a Declarations statement.
Filling it was not a formality: it is what caught the omission in point 2. Two
items are answered **no** rather than marked not applicable — item 21, intended
sample size, because there was none and we instead report what that cost us; and
item 36, demographic characteristics, because none of the four datasets releases
them. Item 38 is answered yes for discrimination and explicitly not for
calibration. Each of the three is explained in a paragraph of its own.

**4. The checklist is referenced by section number, not page number,** because
the blinded and unblinded manuscripts paginate differently and the reviewers see
the blinded one.

---

## Table numbering

Six tables were added in revision and two removed, so most numbers have moved.
This crosswalk is generated from the compiled document and the submitted source
rather than compiled by hand.

| Submitted | Revised | Content |
|---|---|---|
| 1 | 1 | Leave-one-out cross-validation on JSRT |
| 2 | 2 | Sensitivity by subtlety level at 1.0 FP/image |
| 3 | 3 | Bone suppression, five seeds, ten-fold |
| 4 | 4 | Bone suppression on ResNet-34 (now the corrected runs) |
| — | **5** | Bone-suppression difference under three resampling schemes (new) |
| — | **6** | Bone-suppression channel with and without leakage (new) |
| — | **7** | Bone-suppression contrast under five hit tolerances (new) |
| 5 | 8 | Bone-suppression gain by subtlety level, five seeds |
| 6 | *removed* | Per-stratum gain under two protocols — superseded by Table 9 |
| 7 | *removed* | Multiplicity adjustment across strata — argument withdrawn (Major 6) |
| — | **9** | Per-stratum gain for each individual seed (new) |
| — | **10** | Heterogeneity between cross-validation protocols (new) |
| 8 | 11 | The augmentation contrast (now rebuilt; six arms, five seeds) |
| — | **12** | Label consistency of the augmented feature caches (new) |
| 9 | 13 | Frozen versus partially fine-tuned backbone |
| 10 | 14 | External validation under increasing match tolerance |
| — | **15** | External CPM with and without the bone-suppression channel (new) |
| 11 | 16 | Sensitivity on VinDr-CXR, stratified two ways |
| — | **17** | Logistic regression for external detection (new) |
| 12 | 18 | External sensitivity jointly by size and consensus |

Figure numbering is unchanged.

---

## Summary of outstanding items

None. Every point raised by both reviewers has been addressed in the manuscript.

The three items our earlier draft of this letter listed as outstanding are now
complete: the JSRT hit-tolerance sweep (Major 9, new Section 4.8 and Table 7 —
ten runs re-executed with peak coordinates retained, rematched at five
tolerances; the aggregate gain holds at +2.9 to +3.5 points throughout, while the
stratified pattern does not), the augmentation re-runs (Major 10, thirty runs,
new Section 4.11 and Table 11), and the corrected ResNet contrast (Majors 3 and
4, all thirty-two configurations).

On the last of those we went past what was asked: having computed in the previous
revision that this contrast needed sixteen seeds, we ran the eleven that were
missing rather than leave the calculation as advice to others. Table 4 now reports
all sixteen. The result is +1.2 [−0.6, +3.0], p = 0.20, the between-arm
correlation the reviewer flagged has moved from −0.75 to −0.02, and the
conclusion previously withdrawn is reinstated on valid evidence. Two further
observations came out of the larger budget and are reported in Section 4.5: the
point estimate changed sign between five seeds and sixteen, and the pooled
interval still reaches +2.9 at its upper end, so the limiting factor there is the
evaluation set rather than the number of training runs.

We are grateful for a review that improved the paper by subtraction. Four of its
questions were about what a number depended on rather than whether it was
significant, and those four are the ones that found our errors.
