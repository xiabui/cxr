# Cover letter — revised manuscript

**[DATE]**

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

Four things in this revision are substantive rather than editorial, and we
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
   test that reproduces the original mechanism. The cross-architecture
   conclusion that rested on them is withdrawn pending a corrected re-run.

3. **We audited the augmentation code** before letting its result stand, as
   Reviewer #3 asked. It varies optimiser budget eightfold alongside data
   diversity, and gives its two input channels different intensity transforms.
   We retain the measurement and withdraw the mechanistic explanation.

4. **All per-stratum attribution is withdrawn.** A two-level bootstrap, a
   per-seed decomposition and a heterogeneity test agree that at these sample
   sizes no stratified attribution is stable. The multiplicity table and every
   argument resting on it are deleted.

The paper therefore makes fewer positive claims than the version you received,
and we think each surviving one is better supported. Four analyses remain
outstanding because the machine on which the experiments run suffered a
hardware failure during the revision period; they are listed explicitly at the
end of the response, with what each would settle.

We are grateful for a review of unusual care. Four of its questions asked what a
reported number depended on rather than whether it was significant, and those
four are the ones that found our errors.

Yours sincerely,

**[AUTHORS]**
