# Cover letter — second revision

**1 January 2027**

To the Editor-in-Chief  
Journal of Imaging Informatics in Medicine

Dear Editor,

Please find enclosed the second revision of **JDIM-D-26-04244**, now titled *"Bone
Suppression for Nodule Detection in Chest Radiographs: A Reproducible Gain Explained by
an Unmatched Detection Head"*, with a point-by-point response to Reviewer #3.

**The main conclusion has changed, because we found an error in our own experiment.** In
R1 we reported that bone suppression raises detection performance on the RAD-DINO
backbone by +2.9 CPM points. While checking the Methods against the code for this revision,
we found that the two arms of that comparison had been trained by different scripts, and that
only the bone-suppressed arm had dropout in its detection head. With the heads matched the
difference is −0.7 [−2.2, +0.8] over sixteen seeds. The gain came from the
dropout.

We have withdrawn the claim, repeated the experiment, and rewritten the title, Abstract,
Results, Discussion and Conclusion. The paper now reports no evidence of a benefit, and
documents how the initial result passed every statistical check we applied to it. The
comparisons on the second architecture and on the external cohort are not affected.

The reviewer recommended a minor revision on the basis of the earlier conclusion. We
recognise that the changes go beyond that and that you may wish to send the paper out again.

The other changes are these.

1. **The main text is shorter**, 33 pages against 42. The record of how the
   augmentation result was found to be an artefact is in Online Resource 2.
2. **The missing scores and scripts have been recovered and released.**
3. **The second architecture is reported with the same two-level interval as the first.**
4. **Further errors of our own are corrected.** The response letter lists each of them.

As the reviewer asked, we supply a clean version of the manuscript together with the
version showing tracked changes.

Yours sincerely,

**Xia Bui Van and Nga Tran Thi Quynh**
