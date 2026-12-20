# Cover letter — revised manuscript

**20 December 2026**

To the Editor-in-Chief  
Journal of Imaging Informatics in Medicine

Dear Editor,

Please find enclosed the revised version of **JDIM-D-26-04244**, submitted as
editable LaTeX source as requested, together with a point-by-point response to
the reviewers.

**The title has changed**, and we flag it here because the published title is
taken from the submission metadata. It is now *"Bone Suppression for Nodule
Detection in Chest Radiographs: A Reproducible Aggregate Gain with No Stable
Stratified Attribution"*. Reviewer #3 was right that "Aggregate Gains Replicate"
would be read in a stronger sense than two cross-validation protocols on the
same 247 images can support, and the second half of the old title no longer
described the paper once we withdrew the per-stratum attribution altogether.

Five things in this revision are substantive rather than editorial, and we
would rather state them here than have them found:

1. **We ran the leakage experiment** Reviewer #3 asked for. The bone-suppression
   network had been trained on the evaluation images. Retrained on disjoint
   halves so that no image's suppressed channel comes from a network that saw
   it, the leakage effect is −0.1 CPM points [−1.7, +1.2], and the clean channel
   gives the same +2.9 gain. The central finding is not an artefact.

2. **We found two defects in our own code**, both surfaced by Reviewer #3's
   question about why the two arms of one comparison were negatively correlated
   across seeds. A pseudo-random stream whose length depended on the input
   channel count had silently unpaired a five-seed paired comparison, and a
   pre-trained first-layer kernel was being discarded on a shape mismatch,
   handicapping one arm systematically. Both are fixed, with a processor-only
   test that reproduces the original mechanism. Every affected configuration has
   been re-run, and we then went further: the previous revision calculated that
   this contrast needed sixteen seeds rather than the five it had, so we ran the
   missing eleven instead of leaving the calculation as advice to others. At
   sixteen seeds the contrast is +1.2 CPM points [−0.6, +3.0], so bone
   suppression remains undemonstrated on a second architecture — but the point
   estimate changed sign between five seeds and sixteen, and the interval still
   reaches the effect it was built to detect, which places the limit on the 247
   evaluation images rather than on the number of training runs.

3. **We audited the augmentation code** before letting its result stand, as
   Reviewer #3 asked. It varies optimiser budget eightfold alongside data
   diversity, and gives its two input channels different intensity transforms.
   Rebuilt with those faults removed, the 22-point penalty disappears, so we
   withdraw the measurement as well as the explanation. Tracing the missing
   nineteen points led to a mispaired feature cache — the composition of a
   process-salted random seed with a resume path, each harmless alone — and we
   reconstruct the published arm by corrupting a correct cache the same way.

4. **All per-stratum attribution is withdrawn.** A two-level bootstrap, a
   per-seed decomposition and a heterogeneity test agree that at these sample
   sizes no stratified attribution is stable. The multiplicity table and every
   argument resting on it are deleted.

5. **Six defects in our own code are reported, not just the two above.** Two
   cost us nothing once fixed; four cost us this paper's largest reported
   effect. Each is given with its mechanism, its fix, a deterministic test, and
   what it costs the claims that rested on it.

The paper therefore makes fewer positive claims than the version you received,
and we think each surviving one is better supported. No analysis remains
outstanding: every experiment the reviewers asked for has been run, including
those delayed by a hardware failure on the machine the experiments run on.

We are grateful for a review of unusual care. Four of its questions asked what a
reported number depended on rather than whether it was significant, and those
four are the ones that found our errors.

Yours sincerely,

**Xia Bui Van and Nga Tran Thi Quynh**
