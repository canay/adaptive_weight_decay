# Protocol F06-MC-010: does the noise advantage of adaptive weight-decay rules survive tuning and a common target decay?

This is the public version of the protocol of the main experiment (Part A), of the experiment with human labels (Part B), and of the repeats of the earlier experiments (Part C). The protocol was locked on 21 December 2026, before any data file of the 28 new data sets was downloaded and before any network was trained on them. On 22 December 2026 one dated amendment was locked, before the second run of Part C (Section 12). The checksums of the locked files were published before the runs in `preregistration/`, and `LOCKED_FILES.csv` lists them beside the checksums of the public files.

**What was left out.** Every rule, number, and decision that the runs and the analysis used is kept. The following parts of the locked text are not here:

- the history of the versions of the text and of the programs, and remarks on which version introduced a detail;
- the record of the internal checks of the protocol and the code;
- the job plan on the computing cluster: partitions, queues, submit commands, routes, waiting times, job numbers, and the dates after which unfinished work would have been cut;
- an index that connects the sections with internal planning items;
- the detailed record of development runs 5 to 11, whose cells were identical to those of the run before, byte for byte.

Sections 1, 3 to 11, and 13 and the appendices are the locked text without such remarks. Sections 2, 12, and 14 to 17 were shortened, and their rules were kept. The spelling was changed to American English.

**Names.** The protocol and the programs use some names that differ from those in the paper.

| Protocol, programs, and result files | Paper |
|---|---|
| published settings, published path, Γ_pub | preset settings (one fixed strength per rule; two of them are not the values of the sources) |
| baselines | the four published rules AdaDecay, AWD, SWD, and CWD |
| fixed | constant coefficient |
| constant replay, matched, program 3 | amount-matched constant |
| program 4, program 5 | simple ramp, fixed ramp |
| peak-norm variant of B | rule B with a release condition |
| rate, strength, joint | the searches over the learning rate, over the strength, and over both |
| P1, P2, P3, Loss, Levels, EQUIV | the two comparisons of the main family and the four tests of the second family |
| factorial experiment (MC007) | equal-budget factorial |
| search experiment (MC009) | validation search |
| MC008 | rate by strength grid |
| D7 | experiment with human labels (Part B, CIFAR-10N) |
| D4, D5, D6 | repeats of the two experiments above, repeats for calibration, repeats with the corrected scaling |

The protocol has three parts. Part A is the main experiment. Part B is CIFAR-10N. Part C repeats earlier ("archived") experiments for diagnosis. Appendix A contains all equations. Appendix B contains the screening of the data sets.

## 1. Question and falsifiable difference

Rules A and B adapt the weight-decay coefficient of AdamW during training, without validation data. In the archived experiments they gained on four published rules (AdaDecay, AWD, SWD, CWD) when 20% of the training labels were corrupted. This happened at the published settings of every rule. It did not happen after a validation search. The two results came from two experiments that also differed in learning rate, seeds, noise masks and machine.

**Falsifiable difference.** On 28 data sets that this project never used, the part of the advantage of A and B that exists only under 20% symmetric label noise becomes smaller by at least 0.5 accuracy points (observed mean)

- when every rule is searched jointly over learning rate and strength (P1), and
- when the strength of every rule is tuned toward the same target decay without validation-based selection, at both target levels (P2).

**Second questions.** If both hold: is the interaction also smaller with a loss that is made for noisy labels? And does it stay within 0.5 points of the published one when every rule is replaced, run by run, by the constant that delivers that run's own total decay (EQUIV, an amount-matched constant replay)?

No part of this protocol is called a new optimizer or a new method. The measure of total decay is taken from Bordt et al. (arXiv 2410.03249) and Arefin et al. (arXiv 2611.17876). The tuning procedure is a root search. The contribution is the tuning procedure toward a common target decay and the amount-matched control. The experiment cannot show that only the amount of decay matters, because a different strength changes the whole behavior of a rule. The paper never says that the amount is the only cause, that the feedback is useless, or that a rule is unnecessary; mediation is mentioned once, with one citation.

## 2. What was known before this protocol

- The nine development sets were used in every earlier experiment of this project.
- **Pilot.** In December 2026 the seven rules were tuned toward two target levels on the nine development sets (1,134 evaluation runs and 477 calibration runs). The interaction fell from +3.69 to +0.44 accuracy points. P2 and P3 were written after this result.
- **MC008.** An experiment of 3,564 runs finished in September 2026. It trained the seven rules on the nine development sets at three learning rates (.001, .003, .009) and at one third, once and three times the published strength. It also contributed to the idea that strength, not adaptivity, drives the interaction.
- **First development run** (Section 14). The complete software ran on the nine development sets. The form of P2 (both levels instead of their mean), the second family and the candidate lists were changed after it.
- **Second development run** (Section 14). After it, two further rates of symmetric noise (10% and 40%) and two more splits for the robustness settings were added to widen the scope. No result at these rates was known in this project at that time. No main test was changed.
- **Third development run** (Section 14). The software ran on the same sets with every label condition and setting.
- **EQUIV and the frozen constants** were added after the third run. The development value of this difference was known: 0.27 points (Γ_pub 3.22, constants with the same decay 2.94). The frozen constants were computed from the third run.
- **Fourth to eleventh development run** (Section 14). They equal the third run in all decisions and in the evaluation results that they share with it. No test, margin, arm, candidate list, seed or data set changed after the third run, except that EQUIV and the frozen constants were added, that EQUIV is tested only with real matches, and that it has no GCE split.
- **Loss pilot.** The seven rules were trained with generalized cross-entropy on the nine development sets. The interaction was 3.22 points with cross-entropy and 0.89 with the other loss. The loss test of Section 6 was written after this result.
- Target levels 1 and 3, the candidate lists, the largest strengths and the numerical settings of the tuning procedure were chosen with knowledge of the nine development sets.
- For the 28 new data sets only the OpenML metadata and descriptions were read. No data file was downloaded and no model was trained.

All of this is planning evidence, not confirmation.

## Part A. Main experiment



## 3. Data

### 3.1 Development sets (nine)

adult (1590), bank (1461), digits (scikit-learn), mfeat-karhunen (16), phoneme (1489), qsar-biodeg (1494), satimage (182), spambase (44), waveform-5000 (60). Numbers are OpenML ids. Index 0 to 8 in this order. They run first, with one outer split and with every label condition and setting, through the complete software. Their results are called development results and never enter a test of Section 6 or 8.

### 3.2 New data sets (28)

Source: the OpenML suites 99 (CC18), 337 (numerical features) and 334 (categorical features). A set is included if all of the following hold: never used in this project, also not in another encoding; 1,000 to 100,000 rows; at most 300 features and 20 classes; largest class at most 80%; no missing values; one set per source; no criminal records of persons; rows are not successive observations of one record. Two entries have the same source if they were built from the same original table. Appendix B gives the number of sets after every step. The last rule was added before any training. It removed JapaneseVowels (375), wall-robot-navigation (1497), GesturePhaseSegmentationProcessed (4538) and eye_movements (44130), because near-identical neighboring rows would fall into both the training and the test part.

| Index | OpenML id | Name | Rows | Features | Classes | License in OpenML |
|---|---|---|---:|---:|---:|---|
| 9 | 3 | kr-vs-kp | 3196 | 36 | 2 | Public |
| 10 | 23 | cmc | 1473 | 9 | 3 | Public |
| 11 | 31 | credit-g | 1000 | 20 | 2 | Public |
| 12 | 32 | pendigits * | 10992 | 16 | 10 | Public |
| 13 | 46 | splice | 3190 | 60 | 3 | Public |
| 14 | 1462 | banknote-authentication * | 1372 | 4 | 2 | Public |
| 15 | 1475 | first-order-theorem-proving | 6118 | 51 | 6 | Public |
| 16 | 1486 | nomao * | 34465 | 118 | 2 | Public |
| 17 | 1501 | semeion * | 1593 | 256 | 10 | Public |
| 18 | 4534 | PhishingWebsites | 11055 | 30 | 2 | Public |
| 19 | 23517 | numerai28.6 | 96320 | 21 | 2 | Public |
| 20 | 40499 | texture * | 5500 | 40 | 11 | Public |
| 21 | 40668 | connect-4 | 67557 | 42 | 3 | Public |
| 22 | 40975 | car | 1728 | 6 | 4 | Public |
| 23 | 40982 | steel-plates-fault | 1941 | 27 | 7 | Public |
| 24 | 40984 | segment * | 2310 | 16 | 7 | Public |
| 25 | 41027 | jungle_chess_2pcs_raw_endgame_complete | 44819 | 6 | 3 | Public |
| 26 | 44089 | credit | 16714 | 10 | 2 | See source |
| 27 | 44122 | pol | 10082 | 26 | 2 | Public |
| 28 | 44123 | house_16H † | 13488 | 16 | 2 | Public |
| 29 | 44125 | MagicTelescope | 13376 | 10 | 2 | Public |
| 30 | 44128 | MiniBooNE | 72998 | 50 | 2 | CC0 |
| 31 | 45020 | default-of-credit-card-clients | 13272 | 20 | 2 | CC0 |
| 32 | 45021 | jannis | 57580 | 54 | 2 | Public |
| 33 | 45022 | Diabetes130US * | 71090 | 7 | 2 | Public |
| 34 | 45026 | heloc | 10000 | 22 | 2 | See source |
| 35 | 45028 | california † | 20634 | 8 | 2 | See source |
| 36 | 45035 | albert | 58252 | 31 | 2 | Public |

\* **Related rows.** In these seven sets some rows come from the same writer, image, hospital stay or place, and no column shows the relation. They are split at random, named in the paper, and the main tests are repeated without them (S9a).

† **Census data.** house_16H and california were built from different tables of the same national census. They are counted as two sources. The main tests are repeated without each of them (S9c).

"See source" means that OpenML names no license. No data are redistributed by this project. The paper gives the OpenML ids.

Conclusions hold for these selected sets. The sets come from three suites and are not a random sample of all data sets.

### 3.3 Preparation

1. **Source.** The data file named in the OpenML description. Its MD5 checksum must equal the checksum in that description. It is measured twice: by scikit-learn and by the project's own program on the stored file. `digits` comes with scikit-learn. The preparation of the new data sets requires the lock record and its published digest (Section 17; `src/data.py --role new --freeze <lock record> --lock-sha256 <published digest>`): it checks the record against this digest before it downloads or opens any file of a new data set, refuses to start without them, and stores the digest and the time of the preparation in the prepared manifest. In a container without a writable home folder it also needs `--home <writable folder>` for the scikit-learn data folder.
2. **Columns.** The default target is the label. Every column that the OpenML description lists as row identifier or as "to be ignored" is dropped. This concerns two sets: splice (`Instance_name`) and segment (`region.centroid.col`, `region.centroid.row`, `region.pixel.count`). The names of the remaining columns are frozen as a hash.
3. **Size.** A set with more than 15,000 rows is reduced once to a simple random sample of 15,000 rows (ten new sets).
4. **Groups.** Rows with identical feature values form one group. A group is never divided between parts.
5. **Outer split.** 70% training and 30% test, three independent splits. A group belongs to the stratum of its most frequent label (tie: lower class index). Inside each stratum the groups are put in random order and enter the training part until it holds at least 70% of the rows of the stratum.
6. **Label noise** is added to the outer training rows only, before the inner split (Section 3.4).
7. **Inner split.** 80% inner training and 20% validation, by the same procedure, with the observed labels as strata. Under noise the validation labels are therefore corrupted at about the same rate. The realized rates in both inner parts are reported. Accuracy on the clean validation labels is stored for a diagnostic question only ("what would clean labels have selected?").
8. **Encoding.** Learned only from the rows on which a network is trained: the inner training rows for development runs, all outer training rows for evaluation runs. A numeric feature is centered and divided by its standard deviation, and the result is limited to the interval from −10 to 10; the number of limited values is reported. A nominal feature gives one 0/1 column per category seen in these rows; a category not seen there gives zeros. A column that is constant in these rows is removed. A missing nominal value is its own category (needed only for the old Adult set). Data are passed to the network in single precision.
9. **Loading check.** Checksum, version, target, row count, class count, number and names of the columns equal the frozen list; no missing value in a new set; every numeric value is finite, checked with `np.isfinite` before any sampling, and a value that is not a number and an infinite value are recorded with separate reasons (the missing nominal value of the old Adult set stays its own category, item 8); every class occurs in the inner training, validation and test part of every split and condition; at least two usable columns. A set that fails is excluded before any training on it. The program writes a record with the reason, and the paper names the set and the reason. After the preparation and before the first training, every exclusion is classified as caused by the data, by the program or by the frozen list. A fault of the program or of the frozen list is corrected by a dated amendment; the preparation is then repeated and the fingerprints are published again (Section 17). This is allowed only before the first training. The classification is a dated record, bound to the prepared folder: `{"classified_at": <time>, "manifest_sha256": <sha256 of MANIFEST.json of the prepared folder>, "exclusions": {<set>: {"reasons": [...], "class": "data" | "program" | "frozen list", "action": <text>}}}` (`"exclusions": {}` if there is none); the time is a date and time with its zone that has already passed, and every reason and the action are not empty. The run reads it (`src/run.py --exclusions <record>`) and refuses to start, with exit code 4, unless its exclusions equal the recorded ones set by set and reason by reason, it belongs to the prepared folder, and every exclusion is caused by the data (an exclusion caused by the program or by the frozen list must first be corrected as above); the start record names the exclusions and the checksum of the record. Whether this record is published with the fingerprints is the author's decision (it is outside the approval of 16 December 2026); the first publication of the fingerprints comes before the preparation, so it cannot hold the exclusions. The rule of Section 12 for software errors stays. If fewer than 20 new sets remain, no main test is made and the scope is decided again with the author.
10. **Completeness.** The prepared folder is closed with a manifest of all checksums. Before every start and before the analysis the programs compare it with the frozen list: every set needs either a recorded exclusion or exactly three splits; a file or a set that is not listed stops the program.

### 3.4 Label conditions

1. **Clean.**
2. **Symmetric, 20% (main noise condition).** The number of corrupted rows is the integer nearest to 20% of the training rows; a half is rounded up (this holds for every "integer nearest" in this section). The rows are drawn at random without replacement, and each gets a different class, chosen uniformly. The archived experiments corrupted each row independently with probability .2; here the rate is exact.
3. **Class-dependent, 20%.** The classes are put in random order. The first half (rounded down) forms group 1. The target error rate of group 1 is three times that of group 2. If h is the share of rows in group 1, the rates are 0.6/(1 + 2h) and 0.2/(1 + 2h). If h is below one sixth, the two groups change places. The total is the integer nearest to 20% of the rows. Every class first gets the whole part of its target number. The remaining rows go one by one to the class that is furthest below its target and still below its limit (tie: lower class index). The limit is 45% of the rows of the class, rounded down. The wrong label of a class is always the next class in the random order (cyclic); in a binary set this is the other class. The realized transition matrix is reported.
4. **Symmetric, 10%,** and 5. **Symmetric, 40%.** Made like condition 2, with nested masks. The rows of the 20% condition are in random order; the first of them, as many as the integer nearest to 10% of all rows, are corrupted at 10%. At 40% all rows of the 20% condition are corrupted together with further rows, drawn at random until the number is the integer nearest to 40% of all rows. A row has the same wrong label at every rate at which it is corrupted. The labels of condition 2 do not depend on the other two rates.

Conditions 1 and 2 are the **two main conditions**. Without a rate, "symmetric" and "noisy" always mean the 20% of condition 2. Conditions 3 to 5 are used in the secondary families S10 and S22 only.

There is one noise mask per data set, split and condition. All rules, paths and seeds share it.

### 3.5 Random numbers

i is the index of the data set, s the split (0, 1, 2), r the training seed (0, 1, 2 for evaluation, 9 for development).

| Purpose | Seed |
|---|---|
| Initial weights | 510000 + 100i + 10s + r |
| Mini-batch order | 520000 + 100i + 10s + r |
| Symmetric noise (one stream for the three rates); class-dependent noise | 530000 + 10i + s; 530000 + 10i + s + 5 |
| Outer split | 540000 + 10i + s |
| Sample of 15,000 rows | 550000 + i |
| Inner split | 560000 + 10i + s |
| Bootstrap over data sets | 580000 |

The block 510000 to 580000 does not overlap any seed used earlier in this project (`seed_disjointness.py`: 0 collisions, 0 formula hits; seven arguments that the tool cannot analyze were read by hand and use 930 or the archived development seed 30).

## 4. Training

### 4.1 Network and optimizer

Fully connected network with two hidden layers (64 and 32 units, ReLU) and PyTorch default initialization. Adam with β = (.9, .999) and ε = 1e-8. Mini-batches of 128 rows drawn with replacement. Training has 30 windows of S steps, where S is the number of outer training rows divided by 128, rounded up. Development runs use the same S. The loss is cross-entropy unless stated otherwise. The last network is evaluated unless stated otherwise. All rules share one Adam implementation; at zero strength they are identical bit by bit. Appendix A.2 gives the order of all operations in a step.

### 4.2 Rules

The decay is applied to all parameters of the network, as in the archived experiments. CPR is the exception: its native form leaves the biases out.

| Rule | Strength (native unit) | Published value |
|---|---|---|
| none | no decay | not applicable |
| fixed | constant coefficient λ | 1 |
| A | multiplier of the coefficient that the rule computes from weight-norm growth | 1 |
| B | multiplier of the coefficient that the rule computes from loss progress | 1 |
| AdaDecay | global strength, with slope α | 1, α = 4 |
| AWD | ratio constant | .022 |
| SWD | base coefficient | .0005 |
| CWD | coefficient on the weights whose sign agrees with the Adam momentum | 1 |
| CPR | share of the training after which the norm constraint starts | no single published value |

A and B keep their internal coefficient between 0 and 30, start at 0, hold it during the first two windows, and change it by at most 1 after each of the windows 2 to 29 (counted from 1). The multiplier acts on the applied coefficient only.

### 4.3 Total decay delivered by a run

In every step the value −log|1 − η·c| is taken for each parameter, where η is the learning rate and c the coefficient applied to that parameter. It is averaged over all parameters and summed over the steps. Parameters that a rule skips count as zero. The sum states how much the weights would have shrunk through decay alone. It is computed from the coefficients, not from the weights (Appendix A.4).

**Equivalent constant.** The constant coefficient with the same total decay in the same number of steps at the same learning rate. This unit is used in all reports.

**Target levels.** Level 1 and level 3 are the total decay of the constants 1 and 3 in the same number of steps at the same learning rate: T(L) = −30·S·log(1 − η·L).

### 4.4 Six ways to set a rule (paths)

| Path | Learning rate | Strength | Uses validation labels |
|---|---|---|---|
| published | .003 | published value | no |
| rate only | best of .001, .003, .009 | published value | yes |
| strength only | .003 | best of nine candidates | yes |
| joint | three rates × nine candidates (27) | | yes |
| target level 1 | .003 | tuned toward T(1), Section 4.7 | no |
| target level 3 | .003 | tuned toward T(3), Section 4.7 | no |

The seven rules fixed, A, B, AdaDecay, AWD, SWD and CWD take all six paths, in all five label conditions. CPR takes the strength-only and the joint path. The three searched paths use the same 27 development runs per rule.

**Joint path without zero decay ("positive").** The joint list of every rule contains the run without decay. If several rules choose it, they become the same network and their interaction is zero by construction. The joint search is therefore repeated without this candidate for the seven rules and CPR, in the two main conditions. It needs no new development run.

### 4.5 Candidate lists

| Rule | Candidates |
|---|---|
| fixed | 0, .01, .1, .3, 1, 3, 5, 10, 30 |
| A | 0, .03, .1, 1/3, 1, 10, 20, 30, 50 |
| B | 0, .03, .1, 1/3, 1, 3, 10, 30, 100 |
| AdaDecay | 0; .1, 1, 3, 10, 30 with α = 1; 1, 3, 10 with α = 4 |
| AWD | 0, .022, 3, 10, 30, 50, 70, 100, 150 |
| SWD | 0, .0005, .001, .003, .01, .02, .03, .05, .1 |
| CWD | 0, .1, .3, 1, 3, 10, 30, 100, 200 at the rates .001 and .003; 0, .1, .3, 1, 3, 10, 30, 60, 100 at .009 |
| CPR | start after 1, 3/4, 1/2, 1/4, 1/8, 1/16, 1/32, 1/64, 1/128 of the training |

**Rule for the lists.** Every list has nine entries: zero (for CPR a start after the end), the published strength and further values. Values are placed by the decay they deliver on the nine development sets and by validity (positive decay factors), never by accuracy. The aim is that every rule covers the range from about .1 to about 30 equivalent constants. Otherwise the search could favor a rule only because its list covers the useful range better.

**History.** The first draft of the lists ended too early: the strongest candidates delivered a median of only 3.5 (A), 6.0 (B), 9.8 (AdaDecay), 1.9 (AWD), 27.5 (SWD) and 7.6 (CWD). The lists of the first development run reached further. Four values were then changed for the reasons given in Section 14.

**What the final lists deliver** (third development run, 45 combinations of data set and label condition). Unit: equivalent constant. A run is not usable if a decay factor was not positive or a value was not finite. Such a run has no total decay in any report, and nothing is assumed about how much it delivered: in the third development run, 24 candidate runs were not usable and had delivered less decay before they failed than the strongest usable candidate of their list (for example Adult, clean, AWD at .003 with strength 150: a total decay of 45.9 against 50.9). Only the tuning of Section 4.7 treats such a run as lying above the target; this is an assumption of the search, not a measurement.

| Rule | Strongest candidate, median at .001 / .003 / .009 | Smallest combination at .003 | Runs that are not usable (of 405 per rate) at .001 / .003 / .009 |
|---|---|---:|---|
| fixed | 30.0 / 30.0 / 30.0 | 30.0 | 0 / 0 / 0 |
| A | 22.4 / 71.1 / 51.5 | 18.9 | 0 / 6 / 55 (at .003: 50: 6; at .009: 20: 6, 30: 15, 50: 34) |
| B | 32.7 / 32.8 / 32.3 | 3.9 | 0 / 0 / 4 (at .009: 100: 4) |
| AdaDecay | 29.3 / 29.7 / 30.0 | 29.0 | 0 / 0 / 0 |
| AWD | 15.0 / 15.4 / 24.9 | 6.0 | 10 / 17 / 35 (at .001: 150: 10; at .003: 70: 1, 150: 16; at .009: 70: 3, 100: 9, 150: 23) |
| SWD | 34.2 / 36.4 / 28.7 | 10.6 | 0 / 0 / 4 (at .009: 0.05: 1, 0.1: 3) |
| CWD | 35.5 / 38.2 / 24.5 | 25.6 | 0 / 0 / 0 |
| CPR | 1.3 / 1.5 / 1.2 | 0.5 | 0 / 0 / 0 |

**CPR** has no list that reaches constant 30. The start of the constraint is its only setting, and the earliest start delivers 1.2 to 1.5 equivalents (median). CPR is therefore outside the interaction Γ and is compared only as a searched reference (S15).

After the lock no list changes. A list end that is chosen in more than a quarter of the cells is named as a limit in the paper. Also reported: the number of usable candidates and the largest usable decay for every rule and rate (missing, with its reason and its denominator, where no candidate is usable), and how often the winner would be lost if only candidates counted that were observed usable at all three rates. A candidate that the list of a rate does not hold was not tried at that rate (CWD 60 at .001 and .003; CWD 200 at .009, where its factor 1 − .009 · 200 = −0.8 would be impossible); such a winner counts as lost, and the number of winners lost only because a rate did not try them is given apart. This is a description.

### 4.6 Selection

One development run per candidate, seed r = 9, on the inner training rows. The candidate with the most correct validation rows (observed labels) wins. Ties: smaller strength, then smaller α, then smaller learning rate; for CPR a later start counts as smaller strength. The winner is trained again on all outer training rows with the three evaluation seeds. Reported: ties, choices at a list end, choices of zero decay, and how often the clean validation labels would have chosen another candidate.

A run is **usable** if all its values are finite and every decay factor 1 − η·c was positive in every step. Candidates that are not usable are removed before the selection. Before the selection, every logit that is used (training, validation, averaged weights) and every input of a controller is checked for finiteness on the windows that ran; the entries of windows after an early end stay missing. Logits of a usable run that are not finite are a case outside the table of Section 4.12, so the program stops. A run that is finite but had a factor that was not positive can have such logits; its training counts are then missing, with the reason.

### 4.7 Tuning the strength toward a target

The procedure runs separately for every data set, split, condition, rule, level and evaluation seed, on all outer training rows. It makes no validation-based selection: it sees the training labels and the delivered decay, never validation or test data. All runs of one seed share initial weights, mini-batches and noise.

1. **Known runs.** The published run of the same seed, and every earlier trial of the same rule and seed at either level. Level 1 is tuned first. Runs that were selected with validation labels are not used. A run that is not usable has no total decay and counts as lying above the target.
2. **First trial.** For seed 0 it follows from steps 3 to 5; with the published run alone this is the published strength times T divided by the decay of that run. For seeds 1 and 2 it is the strength that was found for seed 0 at this level, if it is not already known.
3. **Target enclosed.** If known runs lie on both sides of T, take the pair (one below, one above) with the smallest strength ratio (ties: smaller strength below, then above) and interpolate on logarithmic scales. The new strength stays at least 10% of the logarithmic distance away from both. If the last two enclosed trials ended on the same side, or if the upper run is not usable, the geometric middle is used. If the two strengths differ by less than 1e-9 on the logarithmic scale, the procedure ends ("interval closed").
4. **Only runs below T.** Start from the largest strength tried so far and extrapolate on logarithmic scales. The slope is taken between this run and the known run with the nearest strength and is kept between .2 and 2; with a single run it is 1. With two or more runs below T one step multiplies the strength by at most 5. The strength never exceeds 100 (A, B, AWD, CWD), 30 (AdaDecay) or 1 (SWD). If the run at this limit is still below T, the procedure ends ("strength limit").
5. **Only runs above T.** The same in the other direction from the smallest strength tried so far, divided by at most 20 per step; by 5 if this run is not usable.
6. **Stop** when a known run is within 5% of T ("reached") or after 8 trials ("trial limit"). The usable run closest to T is the result (tie: smaller strength). It is called a hit if it is within 10% of T. No known strength is tried twice.
7. If the published run of a rule delivers no decay at all (for A or B: the internal coefficient stays at 0), no strength can change the run, because every tuned rule is multiplicative in its strength. The procedure ends without a trial ("stays at zero") and the published run is the result. This holds for every tuned rule, not only for A and B.
8. A run without decay gives no slope. A proposal never takes the logarithm of zero: the next strength is then the middle of the interval, or the largest step up.

The distances to T are compared as exact fractions of the stored double-precision numbers. For the rule `fixed` the constants 1 and 3 are exact and need no trial. No run is excluded because it missed the target. The reports therefore say "tuned toward the same target decay", never "at equal decay".

**Transfer.** For seeds 1 and 2 the strength found for seed 0 is always evaluated, also if the tuning of these seeds needed no trial. This shows how well one setting carries over to another seed. These runs do not enter the tuning.

### 4.8 Exact-match arm (A and B only)

The coefficient path of the result of Section 4.7 is multiplied by one number k and run without feedback at the same seed. k solves Σ over the 30 windows of −S·log(1 − k·η·c_w) = T. The left side rises strictly from 0 to infinity below k = 1/max(η·c_w), so there is one solution if any c_w is positive. It is found by bisection. The total decay that the replayed run actually delivers must lie strictly within a relative 1e-6 of T; otherwise the program stops, because this is an arithmetic error and not a result. The arm runs in all five label conditions. It is not Rule A or Rule B. It is an open-loop program made from them.

### 4.9 Programs without a training signal (D2)

Programs 1, 2, 4 and 5 are run for A and B, program 3 for all six tuned rules. Each uses the published setting, every evaluation seed and the two main conditions.

1. **Other seed:** the path of the next seed (0→1→2→0), scaled to the total decay of the online run.
2. **Reversed:** the scaled path of program 1 in reverse order.
3. **Constant:** the constant with the total decay of the online run of the same rule.
4. **Simple ramp:** rises linearly from 0 and stays flat after window τ: c_w = h·min(w/τ, 1) for w = 0 to 29. h between 0 and 30 and τ between 1 and 29 are fitted by least squares to the mean path of the two other seeds (tie: smaller τ).
5. **Fixed ramp:** the same form with two fixed numbers per rule: h = 1.29 and τ = 4 for A, h = 2.69 and τ = 7 for B. They are the least-squares fit to the mean path over the nine development sets in both conditions. Their verifiable source is the third development run, which gives 1.285158 and 4 for A and 2.692242 and 7 for B (file `configs/ramps.json`, written by `tools/make_ramps.py`; the cells it was computed from: `configs/ramps_source.json`). This program uses nothing from the data set at hand.

Programs 1 to 3 take the total decay from the online run; the run that a program delivers must match it strictly within a relative 1e-6, otherwise the program stops (a relative error of 1e-6 or more is rejected). A path that is zero everywhere is excluded as a donor before anything else is checked. If the total decay of the online run is zero, the delivered run must deliver no decay; this case is checked separately, because a relative error is not defined for it. Program 4 uses nothing from it, but needs two other seeds of the same data set. Programs 1 and 2 take the first other seed (r + 1, then r + 2) whose path is usable and not zero everywhere; only if neither exists, the online run takes their place, with the reason. Program 3 for all six tuned rules is the "amount-matched constant replay" of the test EQUIV (Section 6).

### 4.10 Further arms

These arms run in the two main conditions only, except "none", which runs in all five.

- **None:** no decay, learning rate .003.
- **Generalized cross-entropy (GCE, arXiv 1805.07836):** loss (1 − p^q)/q with q = .7. At the rate .003: the seven rules at their published settings, no decay, and the constant 3. One further version searches the constant and the rate with its own 27 development runs. Every rule reads the loss with which it is trained: B uses the progress of the GCE training loss, and the gradients in AWD, AdaDecay and the Adam state are those of the GCE loss.
- **Averaged weights.** The mean of the weights at the ends of the windows 21 to 30. It does not change the training. It is evaluated in addition to the last network for: no decay; the constant 1, A and B at published settings; the jointly searched constant; the constant 1 with GCE; and a constant that was searched with the averaged weights on the validation rows (27 candidates from the same development runs).
- **Early stopping:** training without decay. In the development runs at three rates, the validation accuracy (observed labels) is stored after every window. The best pair of rate and window is chosen (ties: earlier window, then smaller rate), and the evaluation network of that window is used.
- **Twin reference** (arXiv 2403.05532): among the 24 positive candidates of the fixed rule, taken from the same development runs. If any has training accuracy above 99%, the one with the smallest parameter norm among these is chosen; otherwise the one with the smallest mean training loss. No validation label is used. The source applies the rule to the full training set; here it sees the inner 80%.
- **Peak-norm variant of B (D8):** as B, but after a window in which the norm is below .7 of its highest value so far and the loss improved by less than 1%, the coefficient goes down by 1.
- **Frozen constants** (descriptive). One constant per tuned rule, frozen before the new data from the third development run: the median over the nine sets and the two main conditions of the seed mean of the equivalent constant of the published run, with three significant digits. A 0.849, B 1.92, AdaDecay 0.787, AWD 0.000924, SWD 0.109, CWD 0.427 (file `configs/ramps.json`; the cells it was computed from: `configs/ramps_source.json`). The same number in clean and noisy training, learning rate .003, three seeds: 18 runs per cell of the two main conditions.

### 4.11 Robustness settings

Learning rate .001 with the standard network, and the network [256, 128] with the learning rate .003. All three splits and the two main conditions. Seven rules on the published path and at both target levels. No search, no exact-match arm, no transfer.

### 4.12 If a run or a choice fails

Nothing is dropped. Every assignment of an arm, rule and seed gets a result, and every result that is not the intended one is listed with its reason.

| Case | What is used |
|---|---|
| Evaluation run is not finite | the identical run once more; its record and trace are those of this second attempt. If it fails again, the class shares of the observed training labels are predicted for every test row |
| Logits on the test rows are not finite | the class shares of the observed training labels, with the reason; nothing is trained at scoring time |
| Averaged weights: their run was replaced, ended early, or gives test logits that are not finite | the class shares, with the reason |
| No candidate of a list is usable | class shares |
| No run of a tuning is usable | class shares |
| Seed 0 has no strength to transfer | class shares |
| The path for the exact match is zero everywhere | the result of Section 4.7 |
| The exact-match run is not usable | the result of Section 4.7 |
| The online run is not usable (programs 1 to 4) | the online run itself |
| The path of the next seed is zero or not usable (programs 1 and 2) | the third seed; if that fails too, the online run |
| One of the two other seeds is not usable (program 4) | the fit uses the other one; if both are not usable, the online run |

An evaluation run that is finite is always evaluated as it is, also if a decay factor was not positive. Such runs are counted in the report. All selections, tunings and assignments of a cell are written and closed (`selection.json`) before the test file is opened; its checksum is kept and checked again after scoring, and nothing that happens at scoring time changes them. The training records (`runs.jsonl`, `development.jsonl`) are written after scoring; the check of a cell repeats every decision from them (Section 10). A replaced score is stored with its reason. If the program meets a case that is not in this table, it stops and no result is written. The report counts trained networks, their attempts and assigned scores apart, for the main setting and for each robustness setting: the record of the class shares is no network, however many assignments use it (Section 8).

**Real matches (programs 3 and 4).** An assignment in which the online run takes the place of program 3 or 4 (row "The online run is not usable" and the last row) is a substitute. A pair whose online score or program score was replaced by the class shares has a replaced score; a successful ordinary repeat of a run (first row) counts as that run's own network. For the analyzed sets of the two main conditions (cross-entropy, main setting), the numbers of real matches, substitutes and replaced scores are always printed. EQUIV (Section 6) is tested only if every assignment of program 3 is a real match and both scores of every pair come from their own networks; S11a (Section 8) follows the same rule for program 4. Otherwise the claim is "not tested: k of n pairs without a match", and its estimate is printed with and without the affected sets as a description.

## 5. Outcomes

- **Main outcome:** accuracy on the clean test labels.
- **Secondary:** balanced accuracy (mean recall of the classes in the test part); expected calibration error with 15 equal-width confidence bins, from 0 to 1, lower is better; negative log-likelihood; mean confidence; centered logit scale; share of the most frequent prediction; training accuracy, separately for correct and corrupted training labels; total decay, its share before window 16 (for a run that ended earlier: the windows that ran), its distribution over the layers and the smallest decay factor.
- **Wrong labels that were learned.** The rows that get a wrong label in the symmetric condition are marked in both conditions. Counted is how often the network predicts exactly that wrong label on its training rows. The excess is the share in the noisy run minus the share in the run on clean labels, on the same rows.
- **Unit of analysis:** the data set. The value of a data set is the mean over its three splits and three seeds.

**Interaction Γ.** For one path, Γ = mean over the eight pairs (A or B, one of AdaDecay, AWD, SWD, CWD) of [accuracy difference under symmetric noise − accuracy difference on clean labels], in accuracy points. Γ is one number per data set and path. Γ_pub, Γ_joint, Γ_1, Γ_3 and Γ_GCE belong to the published settings, the joint search, the two target levels and the published settings with GCE. In S10 another noise condition takes the place of symmetric noise at 20%.

## 6. Main tests

**Test.** Exact two-sided sign-flip test of the mean over data sets. All 2^n sign patterns are counted. Data sets with the value zero stay in the test.

**Start.** Γ_pub is *established* if its mean is at least 0.5 points and p < .05.

**Main family (Holm over two).**

| No | Quantity per data set | p-value | "Smaller" if |
|---|---|---|---|
| P1 | Γ_pub − Γ_joint | sign-flip test | Holm p < .05 and observed mean ≥ 0.5 points |
| P2 | Γ_pub − Γ_1 and Γ_pub − Γ_3 | the larger of the two p-values; 1 if the two observed means have different signs | Holm p < .05 and both observed means ≥ 0.5 points |

**Second family (Holm over four).** It is opened only if the start is established and P1 and P2 are both "smaller". Otherwise the estimates and intervals are printed and called "not tested", and no p-value is printed for any of its members.

| No | Quantity per data set | p-value | Result if Holm p < .05 |
|---|---|---|---|
| P3 | ½Γ_pub − Γ_1, ½Γ_pub + Γ_1, ½Γ_pub − Γ_3, ½Γ_pub + Γ_3 | the largest of the four p-values; 1 if any observed mean is not positive | at both levels less than half of the published interaction is left, in both directions |
| Loss | Γ_pub − Γ_GCE | sign-flip test | smaller with GCE (observed mean ≥ 0.5 points) |
| Levels | Γ_1 − Γ_3 | sign-flip test | the two levels differ (observed mean ≥ 0.5 points in size) |
| EQUIV | Γ_pub − Γ_matched. Γ_matched is the interaction when every one of the six tuned rules is replaced, run by run, by the constant that delivers that run's own total decay (program 3, Section 4.9); cross-entropy, main setting | exact sign-flip test of equivalence: the larger of the two one-sided p-values of "mean > −0.5" and "mean < 0.5", each counted over all 2^n sign patterns | the interaction stayed within 0.5 points of the published one |

- **Order of the second family: Holm over the four tests.** No fixed sequence is used. Reason: the two orders give the same error guarantee, EQUIV is no logical precondition of the other three tests, and the expected power of both orders (below; the table of the alternative order stays as the record of this reason) shows that EQUIV first would add almost no power to EQUIV and would remove much of the power of P3, the loss test and the level test.
- **When EQUIV is tested.** Only if, in the analyzed data sets, every assignment of program 3 is a real match and both scores of every pair come from their own networks (Section 4.12). Otherwise EQUIV is "not tested: k of n pairs without a match", it enters Holm over four with p = 1, and Γ_pub − Γ_matched is printed with and without the affected sets as a description. The numbers of real matches, substitutes and replaced scores are printed in every case. The test, the margin of 0.5 points and the family stay as they are.
- **What EQUIV covers.** Cross-entropy and accuracy in the main setting. EQUIV has no GCE split: the matched constants are made from the published runs with cross-entropy only. The calibration split is printed from the existing records as Γ_matched and Γ_pub − Γ_matched with intervals, without a p-value. In the repetition with balanced accuracy (S7a) EQUIV is repeated as part of Section 6, without a claim of its own.
- **Error guarantee.** Under the model of the next item, the chance of rejecting at least one true null hypothesis in the two families together (the main family: P1 and P2, Holm over two; the second family: P3, Loss, Levels and EQUIV, Holm over four) is at most .05, because the second family is tested only after the whole first family has passed. The guarantee covers false rejections of true null hypotheses; it is not a separate guarantee for the sign of a reported direction. The start test is a condition and has its own p-value. It is not part of this guarantee, and neither are the raw p-values of the interactions against zero and the secondary claims.
- **Direction.** Every test is two-sided except the two one-sided tests of EQUIV. A significant effect in the opposite direction is reported as an increase ("larger"), never as a pass.
- **Below the limit.** If p < .05 and an observed mean is below 0.5 points, the result is called "smaller, but the observed mean is below the limit of 0.50 points".
- **0.5 points** is an observed practical filter, not the tested value, except in EQUIV, where it is the tested margin. The paper also says whether the lower end of the 95% interval exceeds 0.5.
- **What P2 tests.** A procedure: published settings against strength tuned toward a common target. Runs that missed the target stay in.
- **Assumptions (model of the error guarantee).** For every contrast, the differences of the data sets are independent and symmetric about one common value of that contrast, and the claim concerns this value. Under this model the sign-flip tests keep their level at the border of each null hypothesis (zero; for the two one-sided tests of EQUIV, −0.5 and +0.5) and inside it. Symmetry at the border alone is not enough: if the centres differ between the data sets, only the null hypothesis that every centre lies on its null side is protected (for EQUIV: every centre at or below −0.5, or every centre at or above +0.5), and the mean over the data sets has no finite-sample guarantee. For example, independent differences that are 0 with probability .99 and 60 with probability .01 have a mean of 0.60 points, yet all 28 are zero with probability .755, and then both one-sided p-values of EQUIV are 2^-28. The same limit holds for the directional claims of P1, P2, P3, Loss and Levels. The model and its limit are stated in the paper for every contrast, and the statements are about the data sets that were analyzed. No test and no margin changes. Next to every main test stand the sign test (without zeros) and a 95% percentile interval from 20,000 bootstrap samples of data sets. The printed main result gives, beside the estimate of P1 and the conditional guarantee, the values that the analysis computes already: the number of data sets with a positive difference out of all, the smallest and the largest per-set difference, the Holm p, the sign test without zeros, and the raw sign-flip p (with its Holm p) after leaving out the data sets with a one-class network (the result-dependent sensitivity analysis of Section 8), or the reason why that p was not computed; and beside EQUIV the origin of its margin, fixed after the pilot (Section 7, Rules for the Amount clause, first rule). No test, statistic or margin is added. Every table labels its p-values as raw or Holm-adjusted. In the main result table the interactions themselves (Γ_joint, Γ_1, Γ_3 and Γ_GCE) are printed with a raw sign-flip p-value against zero, which carries no claim; only that of Γ_pub is a test (the start). Γ_matched (S18) and Γ_frozen are printed without a p-value. The raw p-value of Γ_GCE is printed only while the second family is open; when it is closed, Γ_GCE is printed without a p-value. The raw p-values of Γ_1 and Γ_3 have one secondary use, outside the guarantee: the Reversal clause of Section 7 is decided from them, with Holm over the two. Beside the generated main result table the program prints this model, its limit and what the guarantee covers in one fixed statement. This statement names the two protected families (the main family: P1 and P2, Holm over two; the second family: P3, Loss, Levels and EQUIV, Holm over four, opened only after the whole main family passed) and their joint level of .05, and says that the start test, the raw p-values of the interactions against zero (Γ_pub, Γ_joint, Γ_1, Γ_3 and Γ_GCE) and the secondary claims (the Reversal and Exact-match clauses, the sign tests, the shifted sign tests, the intervals, the per-set contrasts and every secondary analysis) are outside the guarantee. The table of per-set contrasts also prints Γ_pub itself, per data set, as its first row, and every row with its spread (largest minus smallest value over the data sets), without a p-value; a note under the table says that no row is covered by the guarantee.
- **Companions of EQUIV** (descriptive, never a condition of success). Next to EQUIV stand: the numbers of data sets with a difference above +0.5 and below −0.5, with sets exactly at +0.5 or −0.5 counted apart; as a descriptive sensitivity of the median, the exact p-values of the two shifted sign tests ("median > −0.5" and "median < 0.5", Appendix A.8), which take the place of the sign test and are printed, with the sentence on their conditional assumption, only while the second family is open and EQUIV is tested (not when EQUIV is "not tested" or "not tested: k of n pairs without a match"); each leaves out the data sets that lie exactly at its bound and is therefore conditional on the remaining sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; the Amount clause says so; next to the 95% bootstrap interval, the 90% interval obtained by inverting the sign-flip test, which agrees with the raw p-value of EQUIV; and the Holm decision, shown separately, because the 90% interval does not include the Holm adjustment. The Amount clause states the model of EQUIV and its limit in every case, not only when a companion disagrees (Section 7).

**Expected power.** A simulation with the nine values of the fourth development run (Section 14). 28 sets are drawn from the nine with replacement, always all six values of a set together (published, joint, both levels, GCE, constants with the decay of each run), 2,000 times; then the rules of this section are applied (`tools/power.py`, seed 590000). Share of samples in which a claim passes, with the second family in the order of this version (Holm over four):

| Assumption | Start | P1 | P2 | P3 | Loss | Levels | EQUIV |
|---|---:|---:|---:|---:|---:|---:|---:|
| as in the fourth run | 1.00 | 1.00 | 1.00 | 0.98 | 1.00 | 0.87 | 0.61 |
| every reduction (P1, P2, loss, EQUIV) half as large | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.03 | 1.00 |
| all values half as large | 1.00 | > .99 | 1.00 | 0.98 | > .99 | 0.03 | > .99 |
| all values a quarter as large | > .99 | 0.90 | 0.98 | 0.89 | 0.83 | 0.00 | 0.89 |

The same samples with the alternative order (EQUIV first at .05; P3, loss and levels only after EQUIV passed, with Holm over three):

| Assumption | EQUIV | P3 | Loss | Levels |
|---|---:|---:|---:|---:|
| as in the fourth run | 0.61 | 0.60 | 0.61 | 0.52 |
| every reduction half as large | 1.00 | 0.00 | 1.00 | 0.03 |
| all values half as large | > .99 | 0.98 | > .99 | 0.03 |
| all values a quarter as large | 0.89 | 0.89 | 0.83 | 0.00 |

The first row is optimistic, because the rules were written with knowledge of these nine sets. In the second row P3 passed in none of the samples. This is an observed zero crossing, not a necessity: about half of the interaction is left, so the parts ½Γ_pub − Γ_1 and ½Γ_pub − Γ_3 equal −½Γ_1 and −½Γ_3 of the sampled sets, and P3 could pass only if both levels were significantly negative. The experiment is well equipped for P1, P2 and the loss test, also if the effects are much smaller than in the development sets. EQUIV is the weakest test: with the values of the fourth run (a difference of 0.27 points against a margin of 0.5) it passes in about 61% of the samples; when the interactions shrink, the difference shrinks with them and EQUIV passes more often. Under the first assumption the alternative order raises the power of EQUIV from 0.613 to 0.615 and lowers that of P3 from 0.98 to 0.60, of the loss test from 1.00 to 0.61 and of the level test from 0.87 to 0.52; under the other three assumptions both orders give the same shares. Every share of the two tables is rounded once, to two decimals, from the number of the 2,000 samples in which the claim passed. The simulation rounds every value to a multiple of 1e-6 points before the exact test, and its fast counts use a common scale of 2,000,000, so that the halves in the parts of P3 stay exact. On the same 2,000 samples of each of the four assumptions it was compared with an exact computation that starts from the decimal values of the table of data-set values (`tools/power.py`, `tools/power_compare.py`; the generator makes 200 preliminary draws for a self-check of the fast test before the samples, which a reproduction must make too): the rounding changed the result of no claim in any sample (0 of 96,000 sample results), and no share in the two tables changed. The power of EQUIV does not include the risk that a single pair without a real match leaves EQUIV not tested ("When EQUIV is tested").

## 7. Statements of the paper

The result is a fixed list of clauses. Every clause is printed in every case, and no clause replaces another one. The program writes them (file `judge.py`); the paper uses the same content.

| Clause | Content |
|---|---|
| Start | Γ_pub with its result: established; above zero, but below the limit; negative; not shown |
| P1 | after joint search the interaction was smaller / smaller, but below the limit / not shown to differ / larger, but below the limit / larger; difference and remaining value. Added as observed and not tested: if the observed means of the remaining value and of Γ_pub have opposite signs, that the sign changed, and whether in absolute size the remaining value is larger than the published interaction |
| P2 | with every rule tuned toward the same target decay: the same five results, for level 1 and level 3 together; both differences and both remaining values, with the same observed addition for each level. If the two levels point in opposite directions, this is said and no common direction is claimed |
| Condition | if the start is not established and P1 or P2 is "smaller" or "smaller, but the observed mean is below the limit" (both): "There was no established interaction at the published settings, so a smaller value is not called a reduction of it." |
| P3 | less than half is left at both levels in both directions / not shown, which is no evidence that half or more of the published interaction is left / not tested. The four parts (½Γ_pub − Γ_1, ½Γ_pub + Γ_1, ½Γ_pub − Γ_3, ½Γ_pub + Γ_3) are given as estimates with intervals, without inference |
| Loss | with generalized cross-entropy: one of its six coded outcomes, in the fixed sentence of the table below; difference and remaining value, with the same observed addition as P1 |
| Levels | the interaction differed between the two levels / differed, but the observed mean is below the limit / a difference was not shown, which is no evidence that the interaction was the same at both levels / not tested; difference |
| Amount (EQUIV) | with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.5 points of the published one / it was not shown that it stays within 0.5 points; this is no evidence that it differs from the published one by more than 0.5 points / not tested / not tested: k of n pairs without a match. Always in the same clause: the mean of Γ_pub − Γ_matched over the data sets and Γ_matched alone; the per-set differences; the numbers of sets above +0.5 and below −0.5, ties counted apart; the numbers of real matches, substitutes and replaced scores; Γ_frozen; the companions of EQUIV (Section 6), with the conditional assumption of the shifted sign tests, of which the exact p-values of the two shifted sign tests and the sentence on their conditional assumption are printed only while the second family is open and EQUIV is tested, not when EQUIV is "not tested" or "not tested: k of n pairs without a match"; the symmetry assumption. Further rules below |
| Reversal (secondary) | added if Γ_1 or Γ_3 has a mean ≤ −0.5 with p < .05 (Holm over the two): "at level … the interaction was negative" |

The main result table of the paper also holds S18 (the matched constants, their interaction and its share of Γ_pub) and S19 (the published interaction split into A and B against the constants 1 and 3, and these constants against the four baselines). The amount-matched control is called "amount-matched constant replay".

**Fixed sentences for the loss.** The Loss clause uses exactly one sentence of this table, chosen by the coded outcome of `judge.py`; the table is binding for the program and for the paper. The below-limit results of both directions and "not tested" are kept apart. The program holds these six sentences word for word, the test of the clauses compares the printed sentences with the six sentences typed into the test from this table (not read from the program), and the lock tool refuses to write the lock record unless this table maps the six coded outcomes one to one to the sentences of `judge.py` (a missing, repeated or changed row blocks the lock).

| Coded outcome | Fixed sentence |
|---|---|
| smaller | "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy." |
| smaller, below the limit | "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy, but the observed mean is below the limit of 0.50 points." |
| not shown | "At the published settings, the paired comparison did not show that generalized cross-entropy reduces the interaction between the weight-decay rules and 20% symmetric label noise. This is no evidence that the interaction stayed the same." |
| larger, below the limit | "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with generalized cross-entropy than with cross-entropy, but the observed mean is below the limit of 0.50 points." |
| larger | "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with generalized cross-entropy than with cross-entropy." |
| not tested | "At the published settings, the comparison of the two losses was not tested, because the start, P1 and P2 were not all shown." |

Every sentence is followed by the difference and the remaining value. Always added: the clean part and the noise part of the contrast, the interaction as a share of the noise loss of the network without decay under each loss, the total decay of A and B with GCE relative to cross-entropy, and the excess of learned wrong labels. If these numbers agree with the contrast, this is called an association.

**Rules for the Amount clause.**

- The clause says where the margin comes from: the same practical limit of 0.5 points as in P1 and P2. It also says that the development difference of 0.27 points was known when the margin was chosen, and how the differences spread over the data sets. It claims no independent justification of the margin; the margin stays.
- It gives the numbers of sets above +0.5 and below −0.5; sets exactly at +0.5 or −0.5 are counted apart.
- It says that the frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback.
- The share Γ_matched / Γ_pub is given with its paired bootstrap interval only if the start is established.
- The sentence "the margin is more than half of the published interaction" is added only if the start is established and 0.5 ≤ mean Γ_pub < 1.0.
- The clause is never written without Γ_frozen in the same paragraph, and never with "explains" or "accounts for".
- It states the model of EQUIV and its limit in every case (Section 6, Assumptions), next to the companions of EQUIV. It also states, after the shifted sign tests, that each of them is conditional on the data sets that do not lie exactly at its bound and is a description outside the error guarantee.
- If EQUIV is "not tested: k of n pairs without a match", the clause gives Γ_pub − Γ_matched with and without the affected sets as a description; if every set is affected, it says that no reduced estimate exists. If the second family is closed as well, both reasons are named.
- The claim names the mean over the data sets ("the mean interaction over the data sets stayed within 0.5 points of the published one"). The program prints the sentences of the first and the third rule in fixed words ("The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed." and "The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback."), and the test checks them.

**Rules for every result.**

- "Not shown" is never written as "there is no difference". The sentence says that this is no evidence that the interaction stayed the same.
- A sentence such as "A and B are better under noise" is never derived from the interaction. It needs the test of noisy accuracy itself (S2).
- The share that is left is given as a ratio only if the start is established. Amount, sign and interval are always given.
- Hit rates and the largest deviation from the target stand next to every target result.
- The exact-match arm never changes a clause. If Γ at a level differs between the exact-match arm and the main path by at least 0.5 points with p < .05 (paired, uncorrected), the program adds a clause of its own: "Exact match (secondary): at level …, the interaction differed between A and B tuned toward the target decay and their open-loop replay scaled exactly to it; only A and B change, and this is no test of P2." (The level is 1, 3 or "1 and 3". The rule and the sentence are in `src/judge.py` and tested with invented differences. The rule uses the size of the difference, so a difference of −0.5 points or less with p < .05 adds the clause as well; a difference of at least 0.5 points with p ≥ .05 adds no clause. The report prints, per level, the numbers of assignments, actual replays, substitutes with their reasons and replaced scores of the exact-match arm. In `results.json` the rule is stored under the key `exact_match_differs` at each level. The exact-match clause is appended after every other clause, exactly when one level meets the rule, and replaces none.)
- Beside the main result table the paper states once the model of the error guarantee and its limit (Section 6, Assumptions), including that the guarantee covers false rejections of true null hypotheses and is no separate guarantee for the sign of a reported direction, and which two families it protects at a joint level of .05 and that the start test, the raw p-values of the interactions and the secondary claims lie outside it. The Amount clause states it in every case (above).
- The paper never says that the amount of decay is the only cause, that the feedback is useless, or that a rule is unnecessary, also if EQUIV holds. It never says that the rules were compared at equal decay.
- A gain in accuracy of GCE or of the reference without validation (S17) is never written without the calibration error of both arms on clean labels, after clean and after noisy training, in the same paragraph and in the same table.
- The sentences of this section and the threshold indicators are tested automatically (`tests/test_judge.py`).

## 8. Secondary analyses

They support the main result and are outside its error guarantee. Families with "Holm" have their own correction over all their members. All tests are exact two-sided sign-flip tests over data sets unless stated otherwise. Differences are accuracy points of the data-set means. "Clean" and "noisy" are the clean and the symmetric condition. "Target" is the mean of the two levels. A descriptive family prints estimates and intervals and no p-value; this holds for S6, S16, S19, S22, the frozen constants and Γ after the rate-only and the strength-only search.

| Family | Members | Tests |
|---|---|---|
| S1 pairs of rules | interaction of each of the eight pairs at the published settings, after joint search and at the target. CWD is named in advance as a possible exception | 24, Holm |
| S2 which side moves | four baselines, and A and B: joint − published, target − published, clean and noisy (8); Γ if only the baselines or only A and B are tuned, joint and target (4); A and B minus baselines at the published settings, after joint search and at the target, clean and noisy (6) | 18, Holm |
| S3 cost of the target | each baseline: target − published and target − strength only, clean and noisy | 16, Holm |
| S4 A and B against constants | A and B (published) minus constant 1 and constant 3, clean and noisy | 8, Holm |
| S5 spread | range (largest − smallest) of the seven rules inside a data set: level 1 − published, level 3 − published, clean and noisy | 4, Holm |
| S6 parts of the loss contrast | A and B minus baselines with each loss and their difference, clean and noisy; noise loss of the network without decay under each loss; Γ as a share of it; learned wrong labels and their excess for every rule (only pairs of runs of the same set, split and seed in which both runs are finite; a set without such a pair is left out and counted); total decay of A and B with GCE relative to cross-entropy (usable pairs only); calibration error of every rule and of the network without decay, GCE minus cross-entropy, clean and noisy | descriptive |
| S7a balanced accuracy | Sections 6 and 7 with balanced accuracy | as Section 6 |
| S7b calibration error | Sections 6 and 7 with calibration error. Orientation as for accuracy: a positive value means that the calibration error of A and B rises more under noise than that of the baselines. No limit of 0.5. EQUIV is not tested with the calibration error: Γ_matched and Γ_pub − Γ_matched are printed with intervals, without a p-value (Section 6) | as Section 6, but the second family is Holm over three (P3, Loss, Levels), because EQUIV is not tested here |
| S8 robustness | P2 for the learning rate .001 and for the network [256, 128], three splits | 2, Holm over two, also if one setting is incomplete |
| S9a related rows | Sections 6 and 7 without the seven sets with related rows | as Section 6 |
| S9b one set left out | smallest and largest mean and largest p of Γ_pub, P1, P2 at each level and P2 with both levels together, when each set is left out once | descriptive |
| S9c census data | Sections 6 and 7 without house_16H, and without california | as Section 6 |
| S10 other label noise | Sections 6 and 7 with another condition instead of symmetric noise at 20%, without the loss clause: S10a class-dependent, S10b symmetric 10%, S10c symmetric 40% | each as Section 6, with a second family of two; in addition P2 of the three conditions, Holm over three, also if one is incomplete; raw and Holm p of this family are printed in each of the three sections |
| S11a simple ramp | A and B minus program 4, clean and noisy: equivalence, see below | one claim, four intervals |
| S11b other programs | A and B minus programs 1, 2, 3 and 5, clean and noisy | 16, Holm |
| S12 robust references | searched GCE, GCE with constant 1, GCE with constant 3, and early stopping, each minus the jointly searched constant, clean and noisy; every row with the calibration error of both arms on the clean test labels and their difference, after clean and after noisy training | 8, Holm |
| S13 peak norm | peak-norm variant minus B: accuracy and calibration error, clean and noisy | 4, Holm |
| S14 constants | Twin constant, constant 1 and constant 3, each minus the jointly searched constant; Twin constant minus constant 1; clean and noisy | 8, Holm |
| S15 CPR | A and B minus CPR after joint search: clean, noisy, noisy − clean | 6, Holm |
| S16 search without zero decay | Γ on the positive path; P1 with it; accuracy of the six searched rules without and with the zero candidate | descriptive |
| S17 reference without validation | GCE with constant 1 and averaged weights: four conditions, see below; calibration error beside the constant 1, the searched constant and the searched and averaged constant; every comparison of R with the calibration error of both arms and their difference, after clean and after noisy training | one claim, four one-sided t tests (their one-sided t p-values are shown, no sign-flip p); calibration descriptive; the ten rows "averaged minus last weights" and the six rows of calibration differences are descriptive, without p-values |
| S18 constants with the decay of each rule | the quantities of EQUIV: Γ after every one of the six rules is replaced by a constant with its own total decay (program 3); Γ_pub minus this, without a p-value of its own; share of Γ_pub, given only if the start is established. In the main result table | tested as EQUIV, Section 6; the interaction of these constants is printed without a p-value |
| S19 split of Γ_pub | A and B against the constants 1 and 3; these constants against the four baselines; both parts also for each constant alone. In the main result table | descriptive |
| Frozen constants | Γ when every tuned rule is replaced by its frozen constant (Section 4.10); the constants with the decay of each run (S18) minus this; Γ_pub minus this. In the main result table | descriptive |
| S20 error of the target | signed deviation from the target in percent: A and B minus baselines, noisy minus clean, per level. A set without a usable deviation in one of the four groups is left out and counted; a failed tuning is never a deviation of zero | 2, not corrected |
| S21 delivered decay | equivalent constant of every rule at the published settings, after joint search, at both levels and with GCE: median, smallest, largest; usable runs only | descriptive |
| S22 noise rate | A and B minus baselines at 0%, 10%, 20% and 40% symmetric noise, at the published settings, after joint search and at both levels; accuracy of every rule. One figure; its data are written to `s22_noise_rates.csv` | descriptive |

**Equivalence (S11a).** Two one-sided tests at .05 each: the 90% t interval of the paired difference over data sets must lie completely between −0.5 and 0.5 points. S11a is tested only if every assignment of program 4 in the analyzed sets is a real match and both scores of every pair come from their own networks (Section 4.12); otherwise it is "not tested: k of n pairs without a match", the four rows carry no test or decision field (no t p-value, no "within ±0.5"), and the four differences are printed with and without the affected sets as a description; if every set is affected, the report says so. Only if all four intervals pass, the paper says: "mean accuracy stayed within 0.5 points of this ramp", for A and B, clean and noisy. No wider sentence is allowed: the four intervals concern mean accuracy only, and the ramp comes from other seeds of the same data set. Otherwise the direction and the interval are reported.

**Reference without validation (S17).** R is the network with GCE, the constant 1, the rate .003 and averaged weights. Nothing in R was chosen with validation labels of the data set. R is recommended as a simple reference only if all four conditions hold (lower end of the 90% t interval):

1. noisy: R minus the last network of the same training is above 0 (averaging helps);
2. noisy: R minus the averaged network with the constant 1 and cross-entropy is above 0 (the loss helps);
3. clean: R minus the constant that was searched with averaged weights is above −0.5;
4. noisy: the same difference is above −0.5.

The comparisons of R with the jointly searched constant without averaging and with the last networks of A and B are printed with intervals and p-values, without a claim.

**Also reported, without claims:** Γ after the rate-only and the strength-only search (the two steps between published and joint); noisy accuracy and clean-validation diagnosis; the transfer runs (share of hits, counted as exact fractions; accuracy minus the tuned run); the exact-match arm (Γ at both levels, difference from the main path, P2 and the two halves of P3 with uncorrected p); how often the peak-norm condition held, was followed by an update, and lowered the coefficient, counted as networks and as windows; the share of wrong labels in the inner parts; accuracy on the correctly labeled training rows and on the corrupted ones; the decay of each layer relative to the total, the share before window 16 and the smallest decay factor; number of repeated runs, replaced runs and scores, failed factors and substitutes, each with its reason; the realized transition matrix of the class-dependent noise of every split. A family that is not tested shows estimates and intervals only. The run report of Part A counts, for the main setting and for each robustness setting apart, the trained networks (the record of the class shares is no network), their training attempts, the assigned scores by their source (the assignment's own network; also a substitute network, that is another network that stands in for an assignment listed among the substitutes, such as the closest tuned network for an exact replay that is not usable; each with or without test scores replaced by the class shares; the class shares without a network), reconciled with the substitute records (the scores from substitute networks and from the class shares together equal the number of substitute records; the analysis refuses if they do not agree) and the cells that hold the record of the class shares, and it states these denominators once.

**Networks that predict one class.** Strong decay can make a network predict a single class. Reported for every path, for all cells and for the thirds with the shortest and the longest training: share of the most frequent prediction, share of runs that predict one class only, accuracy minus the share of the largest class, and agreement between the predictions of the six rules. The share of runs that predict one class only is given in three parts: the share of assignments that predict one class (replacements by the class shares included), the share of genuine one-class networks among the assignments scored by their own network (never a substitute network), and the share of assignments scored by the class shares. Sections 6 and 7 are repeated without every data set in which any evaluation run of the six rules after joint search or at a target level predicts one class only (two main conditions). The same repetition is made for each condition of S10. Which sets leave depends on the results, so this repetition is called a result-dependent sensitivity analysis. An assignment that got a substitute and a score that was replaced by the class shares never cause an exclusion. The thirds are cut in the order of the number of steps, then the data set index, then the split; never by an outcome.

## 9. How close the runs came to the target

For each level and label condition: the share of hits of every rule (denominator: all assigned runs); the share of blocks in which all four baselines hit, and in which all six tuned rules hit (block: same set, split, seed, condition and level); the share of runs that deviate by more than 25% (a tuning without a usable run counts here); the largest deviation; the mean number of trials and of known runs; the reasons why the tuning ended. These numbers are reports, not conditions.

## 10. Thresholds, attainable values and ties

| Comparison | Arithmetic | Tie |
|---|---|---|
| p-value of a sign-flip test against .05 | exact: count of sign patterns divided by 2^n; with n = 28, multiples of 2^-27 for a two-sided test and of 2^-28 for the one-sided tests of EQUIV | p = .05 does not pass |
| \|sum of a sign pattern\| ≥ \|observed sum\| | exact rational numbers; accuracies are kept as counts of correct rows | equality counts as extreme |
| observed mean ≥ 0.5 points; mean ≤ −0.5; difference ≥ 0.5 | exact rational numbers | equality passes |
| within 5%, within 10%, more than 25% of the target | exact fractions of the stored double-precision numbers | 5% stops, 10% is a hit, 25% is not "more than" |
| validation accuracy | integer counts on the same rows | Section 4.6 |
| 90% intervals against ±0.5 or 0 | t quantile in double precision | an end exactly at the bound fails |

With 28 data sets the smallest possible p is 2^-27 for a two-sided test and 2^-28 for a one-sided test of EQUIV, so no Holm family is limited by the resolution of the test. Calibration error is a double-precision number and enters the exact test as the rational number that it represents.

**Fields that the analysis reads.** All come from the project's own program. Each has a second source. The analysis repeats all of these checks for every cell before it computes anything. In addition, `nonpositive` must equal `factor_min` ≤ 0, every counter must be an integer within its limits, and the last entry of `val_by_window` must equal `val_correct`; every logit and controller input that the selection uses is checked for finiteness on the windows that ran (Section 4.6).

| Field | Meaning | Second source |
|---|---|---|
| `test.correct`, `test.n` | test rows whose largest logit belongs to the true class (tie: lower class index); test rows | recomputed from the stored logits and labels |
| `test.class_correct`, `test.class_n` | the same per true class | recomputed from the stored logits and labels |
| `test.ece` | Σ over 15 bins of (rows in the bin / all rows) × \|accuracy − mean confidence\|; bin b holds confidences in ((b − 1)/15, b/15] | recomputed from the stored logits |
| `test.nll`, `test.confidence`, `test.logit_scale`, `test.top_share` | mean negative log probability of the true class; mean largest probability; root mean square of the logits after the mean of each row is removed; share of the most frequent prediction | recomputed from the stored logits |
| `test_average.*` | the same for the averaged weights | recomputed from the stored logits |
| `dose` | total decay of Section 4.3 | sum of the stored window values. A second, closed formula for the constant, the open-loop paths and the run without decay (from the setting alone); for the other rules the doses of the layers, weighted by their sizes |
| `dose_early` | total decay of the windows 1 to 15 (of the windows that ran, if the run ended earlier) | sum of the stored window values |
| coefficient trace | coefficient applied in every window | from the setting: the constant, the path, zero without decay; for A and B the strength times the stored internal coefficient |
| `usable`, `attempts`, counters | usability, number of attempts, numbers of correct and marked rows, releases of the peak-norm variant | usability follows from the record; every count lies within its limits |
| run lists of `selection.json` | evaluation runs, development runs and averaged runs of the cell | recomputed from the stored records and the repeated decisions |
| replaced scores | class shares of the observed training labels | recomputed from the training labels of the cell |
| arrays | identifiers, logits, traces, averaged identifiers and logits | number, full shape, type and finiteness are checked before anything is paired; no list may end early |
| `ratio`, `hit`, `far`, `state`, `trials` | total decay / target; within 10%; more than 25% off; why the tuning ended; number of trainings | the whole tuning is repeated from the stored runs |
| choices | winner of every search | the selection is repeated from the stored development runs |
| `val_correct`, `val_correct_average`, `val_by_window` | correct validation rows, observed labels | independent repeat of one cell |
| `train_correct`, `wrong_reproduced`, `marked_predicted` | correct training rows, observed labels; corrupted rows whose corrupted label is predicted; marked rows for which the wrong label is predicted | independent repeat of one cell |

**Another computer.** Logarithm and exponential can differ in the last digit between two computers. When the decisions of a cell are repeated from its stored runs, only the calculated fields (target, ratio, ramp height and its error, strength, path) are compared with a relative tolerance of 1e-9. Everything else must be equal, with equal types: counts, choices, hits, states, number of trials, fixed settings such as the learning rate, identifiers, checksums. A setting that was computed on another computer must match exactly one stored run.

## 11. Which random parts are shared

| Comparison | Data, split, noise mask | Initial weights and mini-batches | Selection |
|---|---|---|---|
| two rules on one path | same | same | same development seed (r = 9) |
| two paths of one rule | same | same | published and target need none |
| noisy minus clean | same outer rows, same random order inside the strata. The labels differ. The inner parts differ, because their strata are the observed labels | evaluation runs: same initial weights and same stream of row numbers on the same rows. Development runs share only the seeds: their inner rows differ between the conditions, and with them the number of inputs (for example 107 and 106 in Adult) and the number of rows, so neither the initial weights nor the rows drawn are guaranteed to be the same | made separately in each condition |
| cross-entropy minus GCE | same | same | none at the published settings |
| averaged minus last weights | same | same training run | same |
| online run and its programs | same | same | none; program 1 uses the path of another seed, program 4 of two other seeds, program 5 two fixed numbers |
| two splits, or two data sets | different | different | different |

## 12. Stopping and amendments

- The main tests are computed only when all cells of the two main conditions exist for all sets that passed the loading check. Partial results are not analyzed and not reported. A missing cell of a further condition or setting removes only the analyses that need it, and the paper names it.
- A finished cell is checked completely before it is accepted: file list, checksums, code, data, the start record of the run and its environment, all assignments, all decisions, all scores (Section 10). A cell that fails the check stops the program: it is not repeated as if it were a system error, no further unit starts, and the exit code is 2. The failure is kept on disk (`failed_checks/`) before any other step. Every start, resume and dry run first completes what an interruption left behind and checks every finished cell completely before any unit starts; a finished cell that fails is moved, never deleted, to `failed_cells/`. Every later start and the analysis refuse until a dated note beside the record names the cause. After the note the same command goes on: the unit runs as a new attempt, and the failed one stays. A failed arithmetic or invariant check inside a worker (exit code 65) is a failure of the method, not of the system, and is treated in the same way. The paper counts such attempts and their notes. The analysis repeats the same checks.
- A system, memory or file error is never hidden as a failed method. The cell is repeated as a new attempt; the broken attempt is kept.
- If a software error is found after the lock, a dated amendment is written, all affected runs are repeated, and the paper says so.
- After the first result on a new data set, no data set, seed, candidate, level or interval is added.
- **Lack of time.** Part A and Part C are complete experiments of a few hours each. If a part cannot be finished in time, work is cut in this order: worst-label condition of CIFAR-10N; Section 4.11; the noise rates 10% and 40%; secondary families. Part C is not cut. The main tests, the strength-only path, the loss contrast and the calibration evidence are not cut.
- **Part B.** The conditions clean and random1 are one run folder (208 planned runs), the worst-label condition is a second one (104), which starts after the first. A run folder is finished when its scores and tables are published with exit code 0. Every finished run folder is reported, and a partial result of Part B is never reported. A report of Part B requires the first run folder. All runs, the check of the graphics processor and the scoring use one type of graphics processor. A move to another type is a change of method: it needs an amended protocol and a check of determinism, continuation and speed on that type, for all of Part B.
- All results are reported, also if they contradict the hypothesis.
- No confirmatory test is added if a main test fails. A new question after the results needs its own protocol.

### Amendment 1 (22 December 2026)

- **What happened.** The first run of Part C started on 21 December 2026. All 54 units of D4 finished, and the comparison of D4 ended with exit code 0; this comparison is no verification on its own (Section 16). Of the 11 later units, 9 finished. The two Adult units (`adult__old`, `adult__safe`) failed in both of their attempts, because the Python package `adamp` was missing. In each unit the failure came at the 73rd of the 195 runs of the first table, the first run of the baseline `adamp_proj`. No Adult unit was completed and no Adult record was written, so the comparison of all units did not run. The archive was unchanged at the end.
- **Cause.** The pinned container does not contain the package `adamp`. The earlier experiments ran with it (`adamp==0.3.0`). In Part C it concerns the five `adamp_proj` runs of the first table of each Adult unit (seeds 0 to 4), 10 trainings in all. Parts A and B do not use the package. The failure is an error of the software environment found after the lock, not a failed method.
- **Change.** The three program files and the license of adamp 0.3.0 were added to the code (`vendor/adamp/`), byte-identical to the official source distribution on PyPI (`adamp-0.3.0.tar.gz`, sha256 f9cf4b1b641624f4e74a9afb2bb71e698c0b821000a74e0eb1c3a8a5a9793f5d). The job file of Part C passes this folder to the programs and refuses to start if a file differs. The packing tool takes the four files. Nothing else changed.
- **Trial.** Before the lock of the amendment, both Adult units ran complete outside the run folder: 300 runs per unit, 5 of them `adamp_proj`, each with a passed check. No accuracy was printed or read.
- **Rerun.** The whole of Part C (65 units) was run again in a new run folder, under one start record and in one software environment, as Section 16 requires. The first run folder stays unchanged.
- **Reporting.** All numbers of Part C come from the second run folder. None of the numbers of the first execution enters a table or a statement. The rules of Section 16, the stop rule included, apply to the new run folder from its start. No comparison between the two executions is added.
- **Not changed.** No method, test, margin, tolerance, arm, candidate list, seed or data set changes.

## 13. Threats to validity and what is done about them

| Threat | Answer |
|---|---|
| The tests were written after pilots | The pilots used only the nine development sets; the tests use 28 untouched sets |
| Constants reproduce the interaction of A and B | Constants with each run's own decay (tested: EQUIV, Section 6, only with real matches) and frozen constants (descriptive), reported openly together with S4, S18 and S19, all in the main result table. The contribution is limited to the tuning procedure and the amount-matched control |
| Same hands wrote rules, code and hypothesis | The analysis is written a second time from this protocol alone; clauses are fixed in advance |
| Tuned rules miss the target | All runs stay in; hit rates are reported; exact-match arm; S20 tests whether the misses favor one side |
| Strength and amount are not the same thing | No causal sentence about the amount; programs (4.9) test timing separately |
| Strong decay leaves a network that predicts one class, also after a search with noisy validation labels | Reported; main tests repeated without such sets (Section 8) |
| The search makes rules identical by choosing zero decay | Joint search repeated without zero (S16); number of zero choices reported |
| Noisy validation labels weaken the search | Stated; clean-label diagnosis stored; the target path does not use them |
| Duplicate or related rows | Duplicates stay in one part; seven sets with related rows are named and removed in S9a |
| Small networks, tabular data, artificial noise | Robustness settings, class-dependent noise, three noise rates, CIFAR-10N with real annotation errors; the rest is a stated limit |
| The rates 10% and 40% were added late | They were added before any result at these rates was known. They enter secondary families only |
| Data sets from three suites | Conclusion limited to the selected sets; leave-one-out |
| The data sets differ, so the common centre of the error model may not hold (development: Γ_pub from 0.30 to 9.04 points over the nine sets; Γ_pub − Γ_matched from −0.49 to 1.30, four of nine above +0.5) | The guarantee is stated under the model, with its limit (Section 6); the paper gives the values of every set and their spread beside every main result, together with the S9 sensitivities; EQUIV and every other claim are about the mean over the data sets and are never extended to single data sets; the table of per-set contrasts also prints Γ_pub per data set and every row with its spread, and the fixed statement names the two protected families and what lies outside the guarantee |
| The 0.5-point limit of the D4 stop rule is also the limit of the Adult control with the old scaling (Part C) | It is a practical limit, not an independent statistical justification; the mean per source can hide large run differences in opposite directions, so the largest difference of a single run is reported beside it (Section 16) |
| Floating-point differences between machines | One kind of host and one software environment for all runs of Part A; every job measures the sha256 of its container and compares it with the pinned digest (Section 17); every cell names its processor model, instruction set and the measured container digest, and a cell from another environment is refused. The second development run was made on two different computers; the size of the differences is reported (Section 14) |

## 14. Development runs

The complete software ran on the nine development sets (one split) before the lock. After the first run only three things were allowed to change: errors in the code, the ends of the candidate lists, and the numerical settings of Section 4.7. Further changes needed a new decision, and the complete run had to be repeated with the final code.

**First run** (17 December 2026, 36 units, all complete). Results, exploratory: Γ_pub 3.08 points [1.66, 4.86], p = .004, positive in 9 of 9 sets; Γ_joint 0.04; Γ_1 0.63; Γ_3 −0.13. Hits within 10%: 96% to 100% of the tunings; mean number of trials 1.0 to 3.1.

**Changes after it.**

| Change | Reason |
|---|---|
| A: candidate 3 replaced by 30 | 3 delivered almost the same as 1 (medians 1.14 and .92 equivalents at the rate .003); between 20 and 50 the list jumped from 9.9 to 67.9 |
| SWD: .2 replaced by .03 | .2 delivered 85 to 90 equivalents; .1 already delivers 27 |
| CWD at the rate .009: 200 replaced by 60 | 200 is impossible there: 1 − .009 · 200 is negative |
| P2 at both levels instead of the mean of the levels | the mean can hide two different levels |
| P3 at both levels; second family with loss contrast and level difference | one rule for all further claims |
| Nine-row table of main sentences replaced by clauses | one significant side result could replace the main sentence |
| GCE with all seven rules, without decay and with constant 3 | asks whether the interaction belongs to the weak handling of noisy labels by cross-entropy |
| Averaged weights and the reference without validation | a practical recommendation that needs no validation labels |
| Program 3 for all six rules | tests whether constants with the same total decay show the same interaction |
| Program 5: two fixed numbers per rule | the old program read paths from other new data sets |
| Joint search without zero decay; transfer runs; report of networks that predict one class | gaps found while checking the design |
| Random-mask twin of CWD removed | imprecise decay |
| Substitutes for every failed case | nothing is dropped |
| segment: 16 instead of 19 columns | OpenML lists three columns as "to be ignored" |
| Total decay summed in double precision from the coefficients | up to 1e-6 relative error before |

**Second run** (clean and symmetric, on two computers: Linux with an Intel Xeon Platinum 8480+, and Windows with an Intel Core i7-7700HQ and the same package versions). All 18 units finished on both. In 5,022 assignments, first minus second computer: mean accuracy difference −0.026 points (standard error 0.012), mean size 0.21, largest 28.9 points (spambase, symmetric noise). Another candidate won in 154 of 630 selections; 2 of 648 tunings had another hit status. Mean interaction over the nine sets on the two computers: published 3.22 and 3.07, joint 0.55 and 0.16, level 1 0.51 and 0.65, level 3 −0.17 and −0.12. For a single set the largest difference was 1.38 points at the published settings and 4.08 after joint search (both spambase), and 0.48 and 0.43 at the two levels. Single searched results therefore depend on the computer, and so does the mean over nine sets after joint search (0.39 points); at the published settings and at the two levels the means differ by 0.15, 0.14 and 0.05 points. All runs of Part A are therefore made on one kind of processor, and a cell from another environment is refused (Section 17).

**Changes after the second run.**

| Change | Reason |
|---|---|
| Symmetric noise at 10% and 40% | every earlier experiment used 20% only |
| Robustness settings on three splits instead of one | the same weight as in the main experiment; the computing time allows it |
| Development sets with all conditions and settings | the complete software runs before the lock |
| Calibration error beside every accuracy gain of GCE and of the reference without validation | on clean labels this loss raised the calibration error |
| Comparison of repeated decisions with a tolerance of 1e-9 | last digit of logarithm and exponential on another computer |
| Repetition without one-class networks covers the joint path and the conditions of S10 as well (decided after the third run; analysis only) | in the third run the searched rule B predicted one class only on one set (spambase, class-dependent noise), which moved the mean Γ_joint of nine sets by about 3 points |
| Part C: the Electricity stream | a search over all archived experiments found the unsafe scaling there as well |
| Part B: all three label conditions are run, always with 100 epochs | a speed test on the type of graphics processor of the experiment |

**Third run** (every condition and setting; 81 units, 20,624 trainings). Every cell passed the check. The 18 main units of this run equal those of the second run on the same computer byte for byte. Tunings: 2,902 of 2,916 within 10% of the target, largest deviation 46%; mean number of trials 1.6 to 1.7 per condition. No run had to be replaced; three evaluation runs had a factor that was not positive. Results, exploratory, in points; interval: 95% bootstrap over nine sets:

| Noise or setting | Γ_pub | Γ_joint | Γ_1 | Γ_3 | p of P1 | p of P2 |
|---|---|---:|---:|---:|---:|---:|
| symmetric 20% (main) | 3.22 [1.64, 5.09] | 0.55 | 0.51 | −0.17 | 0.031 | 0.004 |
| class-dependent 20% | 3.39 [1.61, 5.70] | −2.92 | 0.35 | 0.19 | 0.008 | 0.008 |
| symmetric 10% | 1.48 [0.78, 2.36] | −0.01 | 0.08 | −0.38 | 0.004 | 0.004 |
| symmetric 40% | 6.02 [3.13, 9.56] | 1.68 | 1.80 | 0.55 | 0.059 | 0.008 |
| symmetric 20%, learning rate .001 | 1.69 [1.00, 2.46] | not made | 0.19 | 0.07 | not made | 0.004 |
| symmetric 20%, network [256, 128] | 3.65 [2.31, 4.95] | not made | 0.41 | 0.42 | not made | 0.004 |

With nine sets the smallest possible p is 1/256. Second family: Γ_GCE 0.72 [0.34, 1.08], reduction 2.50 [1.07, 4.21] (p = 0.008); level difference 0.68 [0.15, 1.28] (p = 0.055); P3 was not shown (p = 0.055). After class-dependent noise the joint search left −2.92 because one searched network of one set (spambase) predicted one class only; this is why the repetition without such sets also covers the joint path and the conditions of S10. Without the two sets that have such a network in the main conditions (phoneme and spambase), Γ_pub was 3.11, Γ_joint 0.08, Γ_1 0.39 and Γ_3 0.11. The same repetition left Γ_joint at −0.02 for class-dependent noise (7 sets), 0.10 at 10% (8 sets) and 1.20 at 40% (5 sets: at this rate bank, phoneme, qsar and spambase had such a network). The reference without validation (S17) met conditions 1 and 2, but not 3 and 4.

**Changes after the third run.** EQUIV entered the second family, with Holm over four, and S18 and S19 the main result table, because the most likely objection is that ordinary constants with the same total decay leave most of the interaction (development: 2.94 of 3.22 points). One frozen constant per rule was added (Section 4.10), which asks the same question with constants that know nothing of the data set at hand. The other changes concern checks, the treatment of failures, and the wording of the clauses; they are part of Sections 4 to 10.

**Fourth run** (18 December 2026; 81 units). In all 11,907 assignments that it shares with the third run, the run, its accuracy and its total decay are identical, and so are the 1,251 choices and the 2,916 tunings. New quantities, in points:

| Quantity | Mean | 95% interval | Note |
|---|---:|---:|---|
| Γ_matched: every tuned rule replaced, run by run, by the constant with that run's total decay | 2.94 | [1.60, 4.62] | 9 of 9 sets positive |
| EQUIV value Γ_pub − Γ_matched | 0.27 | [−0.11, 0.68] | equivalence p = 0.156 (raw), 0.164 (Holm over four): not shown |
| Γ_frozen: one frozen constant per rule | 2.30 | [0.99, 3.60] | 7 of 9 sets positive |
| Γ_matched − Γ_frozen | 0.65 | [−0.12, 1.56] | |
| Γ_pub − Γ_frozen | 0.92 | [0.05, 1.94] | |

With Holm over four, the second family of this run gives: loss 0.031 (smaller), P3 0.164, levels 0.164, EQUIV 0.164. EQUIV per data set: 0.58, −0.17, 0.05, 0.61, −0.23, 1.06, −0.49, 1.30, −0.27; four above +0.5, none below −0.5.

**Fifth to eleventh run.** Each ran the complete software again after changes of checks, reports, or wording. In each of them all four result files of every cell are identical, byte for byte, to those of the run before. The eleventh run used the locked programs of Part A.

**Checks before the lock.** All passed.

| No | Check |
|---|---|
| 1 | the fixed rule equals PyTorch AdamW (`tests/test_core.py`) |
| 2 | at zero strength all rules equal the run without decay bit by bit (`tests/test_core.py`) |
| 3 | the factorial results that the paper reports are reproduced with the archived seeds (252 runs, `tests/check_archive.py`). Accepted if the mean accuracy differs by at most .1 points and the interaction by at most .5 points. The first value was set after the result was known, the second before. Result with the locked programs: mean difference −.0118 points, interaction 3.3001 against 3.2124 in the archive |
| 4 | the order of operations of every rule agrees with the archived code: A and B equal the archived programs bit for bit over whole runs; AdaDecay, AWD, SWD and CWD (against the archived programs) and CPR (against the official code) agree over the first 60 steps within a tolerance, because the order of the arithmetic differs (`tests/test_core.py`) |
| 5 | no decision changes if the test file is missing or its labels are permuted; target runs do not change if the validation labels change (`tests/test_cell.py`) |
| 6 | an interrupted run continues; changed inputs are refused (`tests/test_run.py`, `tests/test_lock.py`, `cifar/test_cifar.py`, `repeats/test_run_repeats.py`) |
| 7 | the development run is complete and every cell passes the check |
| 8 | in the exact-match arm the total decay equals the target within 1e-6 (540 assignments, largest relative distance 7e-16) |
| 9 | the analysis is tested on artificial data with known answers against a separate calculation, and is frozen before any new result is opened (`tests/test_analyze.py`, `tests/test_judge.py`) |
| 10 | every test of the version passes, and the test job ends with a failure code if one fails |
| 11 | the data preparation gives the same prepared folder on two computers: 171 of 171 arrays and 9 of 9 info files of the nine development sets are equal (`jobs/devprep6.slurm`, `tools/compare_prep.py`) |
| 12 | the graphics container is the pinned one, the job computes on the assigned graphics processor only, and the training program repeats and continues trainings bit by bit (`jobs/gpucheck7.slurm`, Section 15) |

## Part B. CIFAR-10N with ResNet-18 (D7)



## 15. Design

- **Data.** CIFAR-10 (official Python version) and the official CIFAR-10N labels (CC BY-NC 4.0; the labels are not redistributed). Conditions: clean; random1 (first label of every image, 17.23% wrong); worst (a wrong label if any of three is wrong, 40.21% wrong). The order of the images is checked in two ways: the clean labels inside the CIFAR-10N file must equal the CIFAR-10 labels exactly, image by image, and the error rates of the other two conditions must equal the published ones (published with two decimals in percent; tolerance half a unit of the last digit, .00005 as a share). The images are scaled per channel to (x/255 − mean)/sd, with the mean and the population standard deviation of all pixels of the 50,000 training images, taken before any split (the held-out search images are included, the test images are not, and no label enters); these values are stored in the manifest of the preparation and used for the training, held-out and test images alike. The preparation requires the lock record and its published digest before either file is opened (Section 17); `--trial`, without a lock record, is for tests only. Both files are downloaded only after the lock, from the official sources, and their sha256 is recorded.
- **Training.** ResNet-18 for 32 × 32 images (first convolution 3 × 3, no pooling after it). AdamW, learning rate .001 with cosine decay over all steps (η_t = .001·(1 + cos(πt/T))/2 for the steps t = 0 to T − 1, T = epochs × batches per epoch, so the last step is still above zero), batch 128 without replacement (the smaller last batch of an epoch is used), 100 epochs, random shift by up to 4 pixels with zero padding, and horizontal flip. Decay acts on weight matrices only, not on biases or batch normalization; norms, masks and the total decay refer to these weights. One window is one epoch. The last network is evaluated.
- **Numerical precision.** Forward and backward pass in half precision with a loss scale; weights, optimizer state and decay in single precision; the same mode for all runs. If a gradient is not finite, the same mini-batch is computed again with half the loss scale and with the statistics of the batch normalization from before the attempt. No step is lost, so the total decay of a constant stays exact. If this does not help down to scale 1, the run ends and is not usable.
- **Rules under a changing rate.** The total decay is Σ −log|1 − η_t·c_t|. Rule A divides the norm growth of an epoch by the sum of the learning rates of that epoch; its change stays limited to ±1. The strength of AWD is limited to 10,000 instead of 100, because its unit depends on the size of the gradients, which are much smaller here. Everything else is as in Part A.
- **Reference constant.** Candidates 0, .01, .03, .1, .3, 1, 3. One run per candidate and condition on 90% of the training images; the held-out 10% (observed labels, stratified) selects. The reference is the best positive constant (tie: smaller). The target of a condition is the total decay of its reference constant in the evaluation runs.
- **Runs.** Seven rules at the published strength and tuned toward the target, three seeds. At most three trials per rule, condition and seed, with the procedure of Section 4.7; its stop at zero (step 7) holds for every tuned rule, as in Part A. Exact-match arm for A and B, with the bound of Section 4.8 (a relative error of 1e-6 or more is rejected). No decay: three seeds; the stopping epoch is read from the held-out part of the search run. If that search run is not usable, the condition has no early-stopping network, and the assignment gets the reason. The network of the stopping epoch and the last network are stored separately; if the network of the stopping epoch is missing, the early-stopping result is empty, with the reason. GCE (q = .7): own search over the seven constants and three seeds.

| Part | Runs |
|---|---:|
| Search of the constant (7 × 3 conditions) | 21 |
| Seven rules, published | 63 |
| Seven rules, tuned toward the target (first trial; the constant is exact) | 63 |
| Further trials (at most two per cell) | at most 108 |
| Exact-match arm | 18 |
| No decay | 9 |
| GCE | 30 |
| Total | at most 312 (no smaller number is promised) |

- **Failures** (as Section 4.12 where it applies). The held-out logits of a search run are checked for finiteness before they are counted; logits that are not finite end the run as not finite, and nothing of that epoch is counted. A positive decay factor is required for the selection and the tuning (a run that is not usable is never chosen). A finite evaluation run with a decay factor that was not positive is scored as it is, as in Part A, and counted in the report by condition and role. A run that is not finite is repeated once, with the same settings and the same seed, in a fresh folder; the first attempt is kept and named in the record with its reason; if the repeat is not finite either, the run has an empty result, with its reason. A network whose test logits are not finite at scoring has an empty result, with its reason; if its logits on the training images are not finite, the counts of learned wrong labels are empty, with the reason. If a search of the constant has no usable candidate, every result that depends on it (the target path, the exact-match arm, or the searched GCE constant) is empty, with the reason. If a rule lacks a result, the range of the seven rules is "not available", with the missing roles named, and the range over the rules that are complete with three seeds on both paths (at least two) stands beside it. Without a reference constant every ratio to the target is missing, the hit rate is "not available, because there is no target", and the tables are still written to the end. At most 312 runs are planned; a repeat after a failure is not one of them. The report counts every physical training once, by condition and purpose, and apart from them the scoring roles whose run was repeated. After every epoch every parameter, both moments of Adam and the statistics of the batch normalization are checked for finiteness; predictions from training logits that are not finite are stored as 255 and never as a class.
- **Interruptions.** The checkpoints, the kept result and the record of each attempt are bound to the run, its settings, the start of the run folder and the attempt; a continuation or a publication with another binding, or with a changed, missing or added network, is refused. An interruption at any point of a repeat neither trains a third time nor loses the count. One worker works in a run folder at a time (`--single`); a claim that was not renewed for 20 minutes is taken over, and the new worker goes on from the last checkpoint.
- **Container and start record.** The job measures the sha256 of its container and compares it with the pinned digest (Section 17). The first start, every resume and the scoring refuse an empty or different value. The start record binds the whole data manifest, including the mean and standard deviation of the images, the checkpoints and the run; a filled run folder without its start record is refused. A job refuses to start unless exactly one graphics processor of the planned type is visible and it is the one assigned to the job.
- **Scoring.** Every evaluation run stores its last network; a run without decay also stores the network of its stopping epoch. The test images are in a separate file that the training program never opens. A separate program computes all test results of a run folder after the last training of this folder. It refuses a folder whose start record differs from its own programs, settings, data, versions, processor, graphics processor or lock record, and it opens the test images only after every decision is written with its checksum. Scoring and tables work in numbered attempts, keep every interrupted attempt, check what they wrote and publish it once. A later scoring call and the analysis accept published scores only if they match their manifest and can be computed again from the saved arrays; counts are compared exactly and decimal values within a relative 1e-9.
- **Tests before the lock.** The programs were tested with artificial images. Speed, memory and repeatability were measured with random images on the type of graphics processor of the experiment (Tesla V100, PyTorch 2.11.0 with CUDA 12.6). A repeated training gave the same weights and traces bit by bit, and so did a training that was stopped and continued. The settings of `configs/cifar.json` (deterministic mode, half precision, channels last) stay as they are. No file of CIFAR-10 or CIFAR-10N was downloaded before the lock.
- **Length.** Every run uses 100 epochs.
- **Reading.** One benchmark, descriptive, no p-values. Main quantity: how much the range of the seven rules shrinks from the published to the target path in each condition. It is not a repeat of P2, because the common level is chosen with corrupted held-out labels. Hit rates are reported; with three trials A and B may miss often.
- **Seeds.** Initial weights 515000 + r, order and augmentation 525000 + r, held-out part 565000, with r = 0, 1, 2 for evaluation and 9 for the search.

## Part C. Repeats of archived experiments (D4, D5, D6)



## 16. Design

The predeclared results of the archived experiments stay as they are. The repeats answer three other questions: how large are numerical differences between software environments; why does the calibration error rise; what changes when an unsafe scaling is corrected.

The archived programs, data files and lists of checksums are used unchanged and read-only. The logits are recorded by a wrapper around the archived evaluation function. All repeats run in one software environment: 65 units; 8,434 runs plus three times the number of changed choices are stored as records, and 8,504 networks plus three times the number of changed choices are trained, at most 540 more runs (the 70 development trainings inside the two Adult units of D6 are not stored).

- **D4, 7,488 runs.** All 2,520 runs of the factorial experiment that the paper reports and all 4,968 runs of the search experiment, with logits stored. If a different candidate wins, it is trained as well (at most 540 runs), and the number of changed selections is reported; the archived choice is always trained too. If the mean interaction differs from the archive by more than 0.5 points, the work stops until the cause is known: the comparison program writes the file STOP into the run folder, so that no further unit starts, and ends with exit code 3. After a STOP, a dated amendment names its cause; the repeats are then made again in a new run folder with its own start record, and the stopped run folder is kept unchanged. Only a run with an own choice that differs from the archived choice may lack its archived run; the complete search experiment must hold all 4,428 archived development runs and all 540 archived runs with the archived choice.
- **D5, 306 runs.** Six tasks (Adult, Bank, Digits, each complete and with a small noisy training part) × eight arms (the constants 0, .01, .1, 1, 3, 10, 30 and Rule A from zero) × five seeds: 240 runs. Fashion-MNIST: the 48 runs of the archived table and the 18 archived runs with the constants .01, .1 and 10. With logits stored. The 18 archived runs with the constants .01, .1 and 10 scaled the images with the sample standard deviation; the repeat uses the stored copy of the data for all Fashion-MNIST runs (population standard deviation), so these 18 runs are a diagnosis with another preprocessing: the report gives them a line of their own, and they are left out of every statement that ties a difference to the software environment alone. Reported: centered logit scale, confidence minus accuracy, negative log-likelihood, calibration error before and after temperature scaling, training accuracy on correct and on corrupted labels, and the gap that would be expected without memorization. The temperature minimizes the negative log-likelihood on the held-out 20% of a development run (observed labels; clean labels as a diagnosis). Where no held-out part exists, the two halves of the test set are used crosswise and the result is called a diagnosis.
- **D6.** An unsafe scaling divides a column that is constant in the training rows by 1e-8, so that another value in a later row becomes extremely large. A search over all archived experiments found two places where reported results contain such rows:
  - *Adult with a small noisy training part* (six columns; 31 of 4,500 test rows). 300 archived runs (195 from the first table, 60 from the breadth experiment, 45 from the experiment with strong baselines) and their 35 development runs are repeated. 40 of them also serve D5.
  - *Electricity stream* (three columns that are constant in the first 1,000 rows, from which the scaling was learned; 27,888 of 45,312 rows, 61.5%, also used for training). 40 archived runs are repeated.

  Both are run twice in the same software: with the old scaling, to show that the archive is met, and with the corrected scaling, in which every such column is zero in all rows. For both, this control is mandatory. The archived statistics programs are run with the archived rows (control: they must give the archived numbers), with the rows of the repeat with the old scaling and with the corrected rows, so that "old scaling minus archive" and "corrected minus old scaling" (the same software) are reported apart. Each archived row of Adult with a small noisy training part is matched one to one to a repeated run and replaced completely, so that no archived value survives in a corrected row. A diverged run of the strong baselines is refused before their program runs. The corrected values replace the archived ones only after a full comparison of all units ends with exit code 0. Otherwise they stand beside the archived values, marked as not verified. The archived values are kept in every case. If a predeclared verdict changes, the paper says so. The factorial experiment had this error in an earlier execution (168 of 2,520 runs), which was held back and is named in the paper; the search confirmed that the reported execution and the search experiment contain no such row.
- **Order and controls.** D4 runs first, and the comparison program compares the complete D4 with the archive before D5 and D6 start; if this comparison does not end with exit code 0, no unit of D5 or D6 starts and the supervisor ends with exit code 6. A control that is missing or not met and archived statistics that cannot be reproduced end the work with a failing exit code after the report is written. What "meets the archive" means for each control (the tolerances of `repeats/compare.py`):
  - *Mean interaction of D4 (stop rule).* For the factorial experiment, and for the search experiment both with the archived choices and with the choices of the repeat, the mean interaction of the repeat lies within 0.5 points of the mean interaction computed from the archived runs; a difference of exactly 0.5 points meets it. The difference is computed in double precision and rounded to 1e-9 points before it is compared with 0.5. Otherwise the report is written, the file STOP is written into the run folder, and the program ends with exit code 3. Every version is computed and guarded one by one from the six online arms that the interaction needs, so that a missing result of another arm makes only its own comparison unavailable (a fault, exit code 4) and never hides a stop.
  - *Archived comparisons of D4.* The predeclared comparisons of the factorial experiment (E1 and E2) and of the search experiment (E4), computed again from the archived runs, equal the archived decision files: the same number of comparisons, the mean and the raw p-value within 1e-12 (equality meets it) with the raw p-value on the same side of .05, and the ends of the bootstrap interval within 1e-12 plus 1e-5 times their size. Otherwise exit code 4 after the report. Every run must have the identity of its archived run, each once, and every choice of the search experiment holds exactly the evaluation seeds 31, 32 and 33.
  - *Electricity stream (D6).* Every repeated run with the old scaling equals its archived prequential accuracy within 1e-9 (accuracy on the scale from 0 to 1); the report gives the number of equal runs and the largest difference. A missing repeat with the old scaling, or one run outside this bound, gives exit code 4 after the report. Both scalings must hold exactly the archived runs, matched by stream, method, strength and seed, each once.
  - *Archived statistics programs (D6).* Run with the archived rows, each of the three programs (first table, breadth experiment, strong baselines) gives its archived file again: the same keys and the same kind of value at every key, and every value equal or, for a decimal number, within a relative 1e-9 or an absolute 1e-12. Decisions (a p-value below .05, a pass) are compared on every key before any numeric closeness, a value of one side only is a change, and an empty list or dictionary is a value of its own. A missing control, one value outside this bound, or an archived program that fails or a file that is missing gives exit code 4 after the report, which names it.
  - *Adult with the old scaling (D6).* Per source (first table 195 runs, breadth experiment 60, strong baselines 45), the mean test accuracy of the repeat with the old scaling lies within 0.5 points of the archived mean of the same runs, every run matched one to one by task, method, rate, strength and seed; exactly 0.5 meets it, and the largest difference of a single run is reported beside it. Otherwise exit code 4 after the report.
  - *Production comparison.* A comparison is a verification only if it covers every unit, was started with the lock record, its published digest and the file of pinned container digests, finds the programs, the archived inputs, the container and the environment of the start record unchanged, and ends without a fault and without STOP. A unit whose fields, arrays, choices or logits do not have the expected form, or whose runs do not have distinct keys, fails its check (exit code 2). Every run keeps exactly the logits of its source and completion state; the calibration uses no array of a run that failed or diverged. The calibration interaction is computed only if every group holds its expected runs (1,080 in the factorial experiment, 324 in the search experiment). The order of the exit codes is 3 (stop), then 4 (any fault or unmet control), then 0, always after the report. The report of every comparison is written beside the run folder, never into it.
- **Known gap.** The program of the first table (`run_experiments_audit.py`) was changed after its run; the recorded checksum belongs to a version that no longer exists. The repeat with the old scaling is therefore first compared with the archived rows. The differences are reported.
- **Trials before the lock.** The program was tested with one complete unit (70 runs of the factorial experiment) and with the first runs of five other units. These experiments were known before. All units are trained again after the lock. Amendment 1 added a full trial of both Adult units before its lock (Section 12).

## 17. Computing and records

- **Host.** Parts A and C run on nodes with one kind of processor (Intel Xeon Platinum 8480+), in one container with fixed versions of Python, PyTorch, NumPy, SciPy and scikit-learn, with one thread per worker. If the run has to continue on another node, it is a node of the same kind. The data are prepared in the same container, and the prepared folder is checked against its manifest.
- **Unit of work.** One cell: data set, split and condition. Its results appear at once in a final folder after all files are written and checked. A finished cell is skipped when the run is continued.
- **Barrier.** Test rows and labels are stored in a separate file. A cell opens it only after its selections, tunings and assignments are written to disk with a hash.
- **First start.** The run folder records the role, the checksums of code, configuration, lock record and data, and the environment: versions of Python, NumPy and PyTorch, machine, operating system, processor model, instruction set and the measured container digest. A later start with anything else is refused, and so is a filled run folder without this record. Every cell stores the checksum of this record and its own environment; resuming and the analysis accept only cells of the same start and environment.
- **Container.** The digests of the two containers are pinned in `configs/container.sha256` (the CPU container of Parts A and C and the graphics container of Part B), which the lock record lists. Every job computes the sha256 of the container file that it starts, refuses to start if it differs from the pinned digest, and passes the measured value to the program (`F06_IMAGE`). The programs read the pinned digests with `--image-digest configs/container.sha256`.
- **Lock record.** It is accepted only with its published digest (SHA-256), with the change ID and with the locked protocol listed inside it (`--freeze <lock record> --lock-sha256 <published digest>`). The record lists every program of `src/`, `cifar/` and `repeats/`, the configuration, the pinned containers, four tools, every job file, the protocol and the stored suite listings. The lock tool (`tools/make_lock.py`) checks the protocol, the table of fixed loss sentences of Section 7 against `src/judge.py`, the stored suite listings and the run folder against the version list, file by file, before it writes the record; it never writes over an existing record. The data preparation of Parts A and B requires the record and its published digest before the first download or opening of the new data (Sections 3.3 and 15). Every split, sample, noise mask and inner split is drawn again from its recorded seed and compared before a run starts; identical splits, files that are not listed and exclusions without a reason are refused.
- **Saved for every run:** settings, seed, losses, norm, total decay, smallest factor, counts of correct rows. For evaluation runs also the trace per window, the logits, row numbers and labels.
- **Two analyses.** The analysis script is frozen at the lock. The same analysis is written a second time from this protocol and the raw records, without sight of the first program. Numbers must agree: counts and p-values exactly, double-precision values within 1e-9, bootstrap intervals within .05 points.
- **Fingerprints.** After the lock and before the first download of a new data set (Parts A and B), the SHA-256 values of the lock record, this protocol, the analysis script and the configuration files are published in the public repository of the paper. The published digest of the lock record is the one that the data preparation, the run and the analysis require.
- **Known limits.** (1) A malformed archived input of Part C can end the comparison with an exception before the report; the exception is visible, never a number. (2) That two groups of nodes of the same kind compute the same numbers is expected from the same processor model, container and one thread per worker, not measured. (3) A record of Part B that was changed together with its kept result and its digest passes the reconciliation, because the digest lies in the same run folder; no locked program writes into a published run.

Lock inputs: code version list sha256 `6dffc42d573dcb779f1c1eb065bf36e6c3f0d5c6a8c8637fcc7e24066c92e55d`; stored suite listings sha256 `ca08648f020816053affb12e1e07a6ffd8a8c7ccd8735793fd84cd43f52dae8c`.

## Appendix A. Equations and order of operations

### A.1 Symbols

θ: vector of all N parameters, in the order weight matrix, bias, layer by layer. g: gradient of the mean mini-batch loss. Precision, as in the published rules: θ, g, m and v are single precision, and so is every quantity that is computed from them as a tensor: the norms of A.2 and A.3 (squares summed per tensor in single precision, then over the tensors), the inner products of AWD, the sum of v in SWD, the standardization and the factors of AdaDecay, and the square sums of CPR. These results are then converted to double precision. The coefficient of the rules with one coefficient, the products with η, the internal coefficient of A and B and every decision are double precision. η: learning rate. t = 1, …, 30S: step. w = 0, …, 29: window. j: one tensor (weight matrix or bias) with n_j entries. s: strength of the rule. ‖·‖: Euclidean norm over all parameters. m and v start at 0.

### A.2 One step

1. g is computed at θ. If the loss is not finite, the run ends and is not usable. At the end of every window θ, m and v are checked: if any entry is not finite, the run ends and is not usable.
2. AWD only: a = s·‖g‖ / max(‖θ‖, 1e-12); e ← .1·e + .9·a (e starts at 0); c = e.
3. m ← m + .1·(g − m); v ← .999·v + .001·g².
4. SWD only: c = s / max(√(Σᵢ vᵢ / (1 − .999^t) / N), 1e-12).
5. Decay before the Adam move, with f = 1 − η·c:
   - none: c = 0; fixed: c = s; A, B and the peak-norm variant: c = s·λ_w; open-loop programs: c = c_w; AWD and SWD: c as above. θ ← f·θ.
   - CWD: c = s; θᵢ ← f·θᵢ for every i with mᵢ·θᵢ ≥ 0 (m after line 3); the other entries stay.
   - AdaDecay and CPR: nothing here.
6. θ ← θ − (η / (1 − .9^t)) · m / (√v / √(1 − .999^t) + 1e-8).
7. AdaDecay only: zᵢ = (|gᵢ| − mean_j|g|) / (sd_j|g| + 1e-12) with mean and population standard deviation inside the tensor j of entry i; xᵢ = η·s·2/(1 + exp(−α·zᵢ)); θᵢ ← (1 − xᵢ)·θᵢ.
8. CPR only, for every weight matrix j, with t₀ = ⌈start · 30S⌉: at t = t₀, κ_j = Σθᵢ²; for t > t₀, μ_j ← max(0, μ_j + (Σθᵢ² − κ_j)/n_j) (μ_j starts at 0) and θᵢ ← (1 − 2μ_j)·θᵢ.

The smallest factor f, 1 − xᵢ or 1 − 2μ_j of the whole run is stored. A run with a factor ≤ 0 is not usable.

### A.3 Internal coefficient of A and B

After window w: n_w = ‖θ‖; G ← .5·G + .5·(n_w − n_{w−1})/(n_{w−1} + 1e-12), where n_{−1} is the norm of the initial weights and G starts at 0; ℓ_w = mean of the S mini-batch losses; r_w = (ℓ_{w−1} − ℓ_w)/(ℓ_{w−1} + 1e-8), r_0 = 0.

λ_0 = λ_1 = 0. For w = 1, …, 28: λ_{w+1} = min(30, max(0, λ_w + min(1, max(−1, u_w)))) with

- A: u_w = G/(η·S);
- B: u_w = 10·r_w;
- peak-norm variant of B: u_w = −1 if n_w < .7·max(n_{−1}, …, n_w) and r_w < .01; otherwise 10·r_w.

### A.4 Total decay

Per step: rules with one coefficient for all weights: −log|1 − η·c|, in double precision. CWD: −log|1 − η·s| times the share of decayed entries (counted as integers). AdaDecay: mean over all entries of −log(1 − xᵢ); each logarithm is taken in single precision from the single-precision xᵢ and added in double precision. CPR: Σ_j n_j·(−log|1 − 2μ_j|)/N, with μ_j in double precision from single-precision square sums. Summed over the steps in double precision. A factor of exactly 0 gives an infinite total decay: the run is not usable, its total decay is stored as missing, and no check needs it. Equivalent constant of a total decay D: (1 − exp(−D/(30S)))/η.

### A.5 Loss

Cross-entropy: mean of −log p_y. GCE: mean of (1 − p_y^q)/q, with p_y^q computed as exp(q·log p_y) from the log-softmax.

### A.6 Averaged weights

Mean of θ after the windows 21 to 30 (counted from 1), summed in double precision, stored in single precision. Not available if the training ended early.

### A.7 Selection of open-loop paths

The path of a run is its coefficient c per window; for A and B this is s·λ_w. Scaling to a total decay D: bisection for k on (0, 1/(η·max c_w)), 200 halvings, lower end of the last interval. Least-squares ramp: for every τ from 1 to 29, b_w = min(w/τ, 1), h = min(30, max(0, Σy_w·b_w/Σb_w²)); the pair with the smallest sum of squares wins (tie: smaller τ).

### A.8 Statistics

Sign-flip p-value: all values are brought to integers with a common denominator; the number of sign patterns with |sum| ≥ |observed sum| is counted by splitting the sample into two halves; p = count / 2^n; p = 1 if the observed sum is 0. One-sided sign-flip p-value of "mean > 0": the number of sign patterns whose sum is at least the observed sum, divided by 2^n ("mean < 0": the same for the negated values). EQUIV: the larger of the one-sided p-values of "mean > 0" for the values plus 0.5 and of "mean < 0" for the values minus 0.5. S11a uses two one-sided t tests (TOST), S17 one-sided t tests; their sign-flip p-values are not shown. Companions of EQUIV (descriptive): the shifted sign test of "median > −0.5" leaves out the sets whose difference is exactly −0.5, and its p is the probability that a binomial variable with the remaining number of sets and probability one half is at least the number of sets above −0.5; the test of "median < 0.5" is the same with the sets below 0.5, leaving out those exactly at 0.5; both p-values are exact fractions (`judge.sign_one`; p = 1 if no set is left); each is therefore a sign test conditional on the sets that are not at its bound (Section 6). The 90% interval of EQUIV contains every shift δ for which neither one-sided sign-flip p-value of the values minus δ ("mean > 0" and "mean < 0") is below .05; its ends are the (K + 1)-th smallest and the (K + 1)-th largest mean of a non-empty subset of the values, with K = ⌈.05·2^n⌉ − 2, found by bisection in double precision (`judge.flip_interval`); with fewer than five data sets no shift is rejected and the interval is unbounded. It agrees with the raw p-value of EQUIV, not with the Holm-adjusted one. The counts above +0.5 and below −0.5 leave out the sets exactly at a bound, which are counted apart. Holm: the sorted p-values are multiplied by m, m − 1, …, 1, limited to 1 and made non-decreasing. Bootstrap: one fixed table of 20,000 resamples of the data sets (seed 580000), 2.5% and 97.5% percentiles. 90% interval: mean ± t(.95, n − 1)·sd/√n.

## Appendix B. Screening of the data sets

Start: 73 entries of suite 99, 7 of suite 334 and 16 of suite 337 (listings of 15 December 2026). Before the lock, the three suite listings are measured again from the OpenML metadata and stored with the lock record (date, data set ids, counts); "73" changes only if that listing says so. Measured again on 18 December 2026 (OpenML API `study/99`, `study/334` and `study/337`; `docs/suite_listings.json`, sha256 ca08648f020816053affb12e1e07a6ffd8a8c7ccd8735793fd84cd43f52dae8c): 72 data sets in suite 99, 7 in suite 334 and 16 in suite 337. Of the 32 sets that passed every rule but the last, 31 are still listed: JapaneseVowels (data set 375), one of the four sets that the last rule leaves out, is no longer in suite 99. The 28 sets of the design do not change. The full listing of suite 99 of 15 December was not stored, so a change among the sets that an earlier rule removed is not excluded; the table below is the screening of 15 December. The stored listings of 18 December are part of the lock record (`docs/suite_listings.json`, Section 17).

| Step | Sets left |
|---|---:|
| All entries | 96 |
| Not used in this project, nor another encoding of it | 76 |
| 1,000 to 100,000 rows | 55 |
| At most 300 features | 47 |
| At most 20 classes | 46 |
| Largest class at most 80% | 37 |
| No missing values | 36 |
| One entry per source (splice kept, dna dropped; numerical version kept) | 33 |
| No criminal records of persons | 32 |
| Rows are not successive observations of one record | 28 |
