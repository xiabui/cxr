Subject: JDIM-D-26-04244 (R1): two corrections to the manuscript text

[DATE]

Dear Editor,

While reanalysing the data behind our revised manuscript JDIM-D-26-04244,
submitted on 20 December 2026, we found two passages that are wrong or
incomplete. No reported result has been miscalculated and no table changes,
but both passages bear on how the external validation and the bone-suppression
channel should be read, so we are reporting them now.

1. The external negatives are not all "No finding" images.
We wrote that the 600 negative VinDr-CXR images were annotated "No finding".
All 600 are free of nodule annotations, but only 315 were read as "No finding"
by all three radiologists. The other 285 carry another annotated abnormality.
The 600 were also the first nodule-free images in the annotation file, not a
random sample. If the negatives are redrawn from the 315 images alone, the
external CPM is 17.0% [15.3, 19.0] instead of the reported 16.5%. The
conclusion that the detector transfers poorly is unchanged. The same wrong
description appears in our response to Reviewer #3, item 11(c).

2. The lung mask used for bone suppression often misses a lung.
We wrote that the suppressed output is used only inside an estimated lung mask.
We did not say how often that mask fails, because we had not checked. An
automatic check shows that it covers less than half of at least one lung in 16
of 247 JSRT images and in 327 of 1,426 VinDr-CXR images. A further 284
VinDr-CXR images could not be checked. In a missed lung, the second input
channel is largely the unsuppressed original.

   - Internal result: leaving those 16 images out of the evaluation changes the
     gain from +2.9 to +2.4 CPM points [+0.2, +4.7]. We have not retrained with
     a corrected mask, so we do not know what the gain would then be. The
     leakage control used the same mask and does not settle this.
   - External result: on the 815 images where the mask covered both lungs, bone
     suppression still shows no benefit, +0.3 [-0.8, +1.4].

These checks were made after the errors were found and are exploratory.

The attached sheet also corrects one sentence about the external comparison:
the two detection heads were trained without a fixed random seed, so they
differ in initialisation as well as in the bone-suppression channel.

The sheet gives the replacement wording and carries no author names,
so it can be passed to the reviewers. We have not changed the submitted files.
Please let us know whether you would like a corrected manuscript now, or would
prefer that we make these changes at the next revision or in proof.

We apologise for the additional work.

Yours sincerely,

Xia Bui Van and Nga Tran Thi Quynh
