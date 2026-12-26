# Corrections to the revised manuscript, JDIM-D-26-04244 (R1)

This sheet lists every change. No table, figure, section number or abstract
sentence changes. The checks quoted here were made after the errors were found
and are exploratory.

## 1. External negatives (Section 4.14, "How the cohort was assembled")

**Submitted text**

```latex
and added 600 images annotated
\texttt{No finding} as negatives, giving 1{,}426. The release is annotated
```

**Corrected text**

```latex
and added 600 images
without one as negatives, giving 1{,}426. The negatives are the first 600
nodule-free images in the order of the release's annotation file, not a random
draw, and they are not all normal: 315 were read as \texttt{No finding} by all
three radiologists, and 285 carry at least one other annotated abnormality, most
often aortic enlargement (208 images) or cardiomegaly (161). In the release as a
whole 74.8\% of nodule-free images are \texttt{No finding}, against 52.5\% here,
so abnormal negatives are over-represented. Redrawing the 600 negatives with
replacement from those 315 images gives a CPM of 17.0\% $[15.3,\,19.0]$ at the
21 px margin, in place of the 16.5\% reported below. The release is annotated
```

## 2. Lung mask (Section 3.4, "The bone-suppression network")

**Submitted text (end of the paragraph, kept unchanged)**

```latex
full soft-tissue reconstruction, and the same function is used for JSRT and for
VinDr-CXR.
```

**New paragraph after it**

```latex
The mask is a rough one: an Otsu threshold with morphological cleaning, keeping
the two largest bright regions, which may include air outside the body. We
checked it afterwards against a stricter automatic segmentation that discards
regions touching the image border. It covered less than half of at least one
lung in 16 of the 247 JSRT images (both lungs in one of them) and in 327 of the
1{,}426 VinDr-CXR images (both lungs in 89); a further 284 VinDr-CXR images
could not be checked, because the stricter segmentation failed on them. In a
lung the mask missed, the second channel is largely the unsuppressed original.
Every bone-suppression result in this paper uses this mask, including the
leakage control. Leaving the 16 JSRT images out of the evaluation, without
retraining, changes the five-seed gain from $+2.9$ to $+2.4$ CPM points
$[+0.2,\,+4.7]$. We have not measured the gain with a corrected mask.
```

## 3. External effect of the channel (Section 4.14)

**Added after "if anything marginally behind."**

```latex
The lung-mask failures described in
Section~\ref{sec:impl} do not account for this: on the 815 images where the mask
covered at least 80\% of each lung the difference is $+0.3$ $[-0.8,\,+1.4]$. That
check was chosen after the failures were found, and the detector itself was
trained on channels made with the same mask.
```

**In the same section, the sentence "The two heads differ in exactly one thing: both
are trained on single, unaugmented variants of the same images, by the same script,
for the same 60 epochs." becomes**

```latex
By design the two heads differ only in that channel: both are trained on single,
unaugmented variants of the same images, by the same script, for the same 60
epochs. Neither run was seeded, however, so they also differ in initialisation
and batch order, and each arm is a single training run. The interval below
describes the sampling of images only.
```

## 4. Response to Reviewer #3

- **Item 7, "Also addressed".** After "a partially suppressed image rather than a
  full soft-tissue reconstruction", add: "That mask is unreliable: it covers less
  than half of at least one lung in 16 of 247 JSRT images and in 327 of 1,426
  VinDr-CXR images, with 284 more that could not be checked. The leakage control
  used the same mask, so it does not address this."
- **Item 11(c).** Replace "plus 600 `No finding` images as negatives" with "plus
  the first 600 nodule-free images in the annotation file as negatives, of which
  315 were read as `No finding` by all three radiologists and 285 carry another
  annotated abnormality".
- **Item 11(d).** The two heads do not "differ in exactly one thing". Neither run was
  seeded, so initialisation and batch order also differ.

Some pointers in the same response are also out of date. The manuscript itself is
numbered correctly.

| Where in the response | Says | Should say |
|---|---|---|
| 11(a), both mentions; 11(c); minor comment 15 | Section 4.13 | Section 4.14 |
| 11(d), the new table | Table 13 | Table 15 |
| 11(e), the regression | Section 4.14, Table 14 | Section 4.15, Table 17 |
| 11(e), the cross-tabulation with intervals | Table 15 | Table 18 |
