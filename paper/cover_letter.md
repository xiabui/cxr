16 September 2026

To the Editor-in-Chief  
Journal of Imaging Informatics in Medicine

Dear Editor,

We submit for your consideration the manuscript "Subtlety-Stratified Evaluation
of Nodule Detection in Chest Radiographs: Aggregate Gains Replicate, Their
Stratified Attribution Does Not" as an Original Research article.

The manuscript is a study of evaluation methodology rather than a proposed
clinical system. Using pulmonary nodule detection on JSRT as a case study, it
asks what a reproducible improvement in an aggregate detection metric actually
buys, and answers by decomposing that improvement across the five-level
radiologist subtlety scale with an interval on every figure.

Three findings seem to us worth the journal's attention. First, bone
suppression raises aggregate CPM reproducibly — +2.9 [+0.7, +5.1] points across
five seeds — yet the entire gain sits on strata a radiologist was already least
likely to miss, while the most subtle stratum stays between 0% and 8% under
every configuration we tested, including one built on a chest-radiograph
foundation model. Second, establishing even that aggregate effect required
separating training from sampling uncertainty: a single-run bootstrap of the
same data returns an interval containing zero, not because the effect is absent
but because roughly four CPM points of initialisation spread are absorbed into
what that interval presents as sampling error. Third, the attribution of the
gain to any particular stratum does not survive a change of cross-validation
protocol, even though the aggregate effect does.

We report two checks that returned nothing. The bone-suppression effect could
not be demonstrated on a second architecture, whose run-to-run spread proved
four times larger than the arm it was compared against — our seed budget was
adequate for one arm and badly inadequate for the other, and we state the
calculation that shows this. And of two competing stratified attributions, only
one survived adjustment for multiplicity. We include both because a reader
cannot weigh the surviving claims without knowing which results were exposed to
a test that could have removed them.

The work claims no novelty for stratified evaluation itself, which Horry et al.
performed on this dataset, nor for the observation that frozen backbones lose
small-lesion signal, which has been reported independently. It tests the
specific remedy Horry et al. proposed but left unevaluated, and it supplies the
uncertainty quantification that would let such a proposal be judged.

External validation on 1,426 VinDr-CXR images is included. Transfer is poor in
absolute terms, but the difficulty ordering replicates on 1,795 lesions using
inter-reader agreement as a conspicuity index constructed independently of the
JSRT annotation.

All analysis code and the per-image raw detection scores are publicly
available, so every confidence interval in the paper can be recomputed without
retraining.

The manuscript is original, has not been published elsewhere, and is not under
consideration by another journal. Both authors have read and approved the
submitted version. We declare no competing interests and received no funding.
The study used only publicly available, fully de-identified imaging datasets
and involved no human participants.

We believe the work fits the Scientific Imaging Informatics section of the
journal. Its subject is not a new detection architecture but the evidentiary
standard by which such architectures are judged: what an aggregate metric
conceals about which cases improved, how much of a reported gain is
initialisation noise, and what a per-stratum attribution is worth at the sample
sizes these datasets provide. Those questions bear on how the journal's readers
should read every detection paper they encounter, including ones with better
absolute numbers than ours.

We would be grateful for your consideration.

Yours sincerely,

Xia Bui Van  
Corresponding Author  
Thu Dau Mot University  
No. 06 Tran Van On Street, Phu Hoa Ward, Thu Dau Mot City, Binh Duong Province, Vietnam  
Email: buivanxia10@gmail.com  
Phone: +84 989 242 781

Nga Tran Thi Quynh  
Thu Dau Mot University, Vietnam
