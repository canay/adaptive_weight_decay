# Second analysis of the CIFAR-10N experiment: definitions

These definitions were written before any result of the experiment existed. Files: `analyze_b.py` (networks, roles, summaries, comparison with the choices of the run folder), `plan_b.py` (searches, tuning, exact-match arm), `measures_b.py` (measures of one network, total decay), `read_b.py` (reading and checks), `report_b.py` (tables), `selftest_b.py` (invented numbers).

## Sources

The program was written from the protocol (Sections 4 to 4.12, 5, 10, and 15 and Appendix A.1 to A.7) and, for the formats of the files, from `cifar_data.py`, `cifar_train.py`, `cifar_run.py`, `cifar_score.py`, `configs/cifar.json`, and `jobs/cifar5.slurm`. The locked analysis `cifar_analyze.py`, the plan `cifar_plan.py`, `src/tuning.py`, and `src/verify.py` were not opened before the program was finished.

## Input and checks

1. Input: the run records, the published scores (arrays, labels, and choices; of `scores.json` only its two checksums), and the labels of the data. The stored networks are not read, so the logits themselves are not computed again. The arrays are not in this repository, because they hold the labels of CIFAR-10N.
2. A folder without published scores is refused: a publication record beside the scores must name exactly their files with their checksums.
3. If one check fails, the output is `TOOL FAULT` with the list of faults and without any number. Checks: self-test; chain of checksums (start record, decisions, scores, every run record); labels equal to the data, shares of wrong labels, held-out tenth of every observed class; steps per epoch; known sums of the learning rates; the total decay of every record against its closed formula (constant, path, no decay, A and B); the internal coefficient of A and B, computed again from the recorded norms and losses; runs, roles, and attempts add up; reference and exact-match runs deliver the target. For a folder with a lock record also: settings of Section 15, 50,000 and 10,000 images, published shares of wrong labels.
4. Another choice of the run folder is not a fault. It is listed, and the numbers follow the choice of this program. The measures of every stored network stand in `networks`, whatever was chosen.

## Values

1. Accuracy: correct test images / test images; largest logit, tie: lower class. Calibration error: 15 bins, bin b holds the confidences in ((b - 1)/15, b/15]; sum of share of the bin x |accuracy - mean confidence|. Negative log-likelihood, confidence, logit scale (root mean square after the mean of each image is removed), and share of the most frequent prediction as in Section 10. Double precision from the stored single-precision logits.
2. Learned wrong labels: of the training images with a wrong label, the share for which the network predicts exactly this label (no augmentation). `marked_share`: the same images and labels, predicted by the network of the same arm, rule, and seed trained on clean labels; `excess` is the difference (Section 5). It exists only if both conditions stand in one folder.
3. Total decay: sum over the epochs of the record. Target: sum of -log(1 - (learning rate of the step) x c) with the reference constant c over all steps of an evaluation run, by formula. Equivalent constant: the constant with the same total decay under the same changing rate.
4. Mean and standard deviation (divisor n - 1) over the three seeds; both are missing if a seed has no result.
5. Range: highest minus lowest of the seven rules, of the means over the seeds (main) and seed by seed. It shrinks by published minus target, in points and as a share of the published range. If a rule lacks a result the range is not available, the missing roles are named, and the range of the rules with three seeds on both paths (at least two rules) stands beside it.
6. Tunings: six rules x three seeds per condition; the constant is exact and not counted. Hit: within 10% of the target. Largest deviation: largest |total decay / target - 1| of the results. A rule that stays at zero has the ratio 0 and is a miss.
7. A run that is not finite, or whose test logits are not finite, has an empty result. A finite run with a factor that was not positive is scored, has no total decay, and is listed.
8. Trainings: every run once, by purpose; a run with two purposes names both.

## Unclear points of the text and their reading

The comments of the programs refer to these points as U1 to U10.

| No. | Text | Reading |
|---|---|---|
| U1 | Step 2: with the published run alone the first trial is strength x target / decay. Step 5: at most 20 times smaller per step. Step 4: at most 5 times larger "with two or more runs below" | The limit of step 5 holds for every step down, also the first; the limit of step 4 only from the second run below on. The formula of step 2 is the case without a limit |
| U2 | Pair with "the smallest strength ratio" if the run above the target is weaker than the run below it | Nearest pair on the logarithmic scale, whichever is stronger |
| U3 | Seeds 1 and 2 start with the strength found for seed 0 | The stop at 5% is asked first: if the published run is that near, there is no trial. If seed 0 has no usable run, or its strength is the published one, steps 3 to 5 give the first trial |
| U4 | Slope to "the known run with the nearest strength" if that run is not usable and so has no decay | Nearest usable run; without one the slope is 1 |
| U5 | Eight trials in Section 4.7, three in Section 15 | Three; the other steps are unchanged |
| U6 | Section 4.12 puts class shares in the place of missing results, Section 15 leaves them empty | Empty. Kept from Section 4.12: if the path for the exact match is zero everywhere, or its run is not usable, the tuning result stands in, with the reason |
| U7 | Which epoch selects the constants | The last one, as the last network is evaluated. The stopping epoch is the first epoch with the most correct held-out images of the search run without decay |
| U8 | Zero as a candidate | Never the reference (best positive constant); allowed for GCE. Ties: smaller constant |
| U9 | Reference constant equal to the published 1 | One run serves both paths and is counted once, with both purposes |
| U10 | "Choice at a list end" if candidates at the end are not usable | End of the list of candidates, usable or not |

U1: the text allows two readings of the first step down. This one was taken after a test with invented runs had shown that the programs of the experiment limit this step too. All other readings come from the text alone.

## Not computed

No test, no p-value, no interval, no comparison between the two run folders.
