# F06-MC-010 results (new data sets, n = 28)

Start record 2736b40caad1d570148f9bcfc1ea1d4ae3dd29ddf426d5e1cfca047fd62abdfd (first start 2026-12-21T18:02:16+03:00); lock record 6d77de3cb58b26b3fec661c421bebea3b68cc0201cf32eaf64a15363031eaa05, published digest 6d77de3cb58b26b3fec661c421bebea3b68cc0201cf32eaf64a15363031eaa05; environment of every cell: {"cpu": "Intel(R) Xeon(R) Platinum 8480+", "image": "69f008909c3d2105e8779e2aac5ab65b4d93975a7070aaeb17af1ac9109cda82", "instructions": "AVX512", "machine": "x86_64", "numpy": "2.3.5", "python": "3.12.12", "system": "Linux", "torch": "2.11.0+cpu"}.

Excluded: none. Absent cells: 0.

## Main result

> Start: at the published settings the interaction was 1.64 points (established).
> P1: after joint search the interaction was smaller (difference 1.46, left 0.17).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.57 and 1.86, left 0.07 and -0.22). Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Loss: At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy. Difference 1.34, left 0.30.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.29.
> Amount: with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.50 points of the published one. Published minus matched constants, mean over the data sets: 0.23 points (95% bootstrap interval 0.10 to 0.35; 90% interval from inverting the sign-flip test 0.12 to 0.34). Per data set: -0.03, 0.69, 0.50, -0.16, 0.87, 0.09, 0.21, 0.06, 0.59, 0.17, -0.43, -0.12, 0.69, 0.75, 0.33, 0.24, 0.15, 0.01, -0.11, -0.04, 0.08, -0.35, 0.29, 0.52, 0.28, 0.69, 0.14, 0.27. Data sets above +0.50: 7; below -0.50: 0; exactly +0.50: 1; exactly -0.50: 0. The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed. Matched constants alone: 1.41 points. Frozen constants, one per rule, alone: 0.76 points; published minus frozen constants: 0.88 points. The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback. Pairs of a constant with its published run: 3024; real matches: 3024; substitutes: 0; pairs with a score replaced by the class shares: 0; pairs without a match: 0. Matched constants as a share of the published interaction: 0.86 (paired 95% bootstrap interval 0.77 to 0.92). Holm decision over the four tests of the second family: within the margin (Holm p 0.000419). Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests 3.73e-09 (median above -0.50) and 0.00958 (median below +0.50). Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error guarantee. The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at or beyond the same end of the margin (-0.50 or +0.50), and the mean over the data sets has no finite-sample guarantee.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.636 | [0.8601, 2.562] | 1.22e-05 | — | 0.00372 | 22/28 |
| joint | 0.1709 | [-0.01257, 0.3862] | 0.104 | — | 0.185 | 18/28 |
| level1 | 0.06589 | [-0.1471, 0.2976] | 0.586 | — | 0.851 | 15/28 |
| level3 | -0.2197 | [-0.6348, 0.2154] | 0.336 | — | 0.185 | 10/28 |
| P1 | 1.465 | [0.696, 2.363] | 0.000154 | 0.000154 | 0.0125 | 21/28 |
| P2_level1 | 1.57 | [0.9284, 2.335] | 1.56e-06 | — | 0.00018 | 24/28 |
| P2_level3 | 1.855 | [1.19, 2.613] | 6.71e-07 | — | 2.74e-05 | 25/28 |
| P3 level 1, upper | 0.752 | [0.4713, 1.084] | — | — | — | 24/28 |
| P3 level 1, lower | 0.8838 | [0.3267, 1.535] | — | — | — | 20/28 |
| P3 level 3, upper | 1.038 | [0.6617, 1.469] | — | — | — | 24/28 |
| P3 level 3, lower | 0.5982 | [-0.08473, 1.403] | — | — | — | 18/28 |
| LEVELS | 0.2855 | [-0.02869, 0.597] | 0.0875 | 0.175 | 0.185 | 18/28 |
| gce | 0.3004 | [0.0817, 0.5132] | 0.0122 | — | 0.00372 | 22/28 |
| LOSS | 1.335 | [0.6096, 2.2] | 7.2e-05 | 0.000288 | 0.00372 | 22/28 |
| matched | 1.409 | [0.6976, 2.261] | — | — | — | 23/28 |
| EQUIV | 0.2271 | [0.1037, 0.351] | 0.00014 (equivalence, sign-flip) | 0.000419 | 3.73e-09 and 0.00958 (shifted to -0.5 and +0.5; conditional, sets at the bound left out) | 21/28 |
| frozen | 0.7602 | [0.3359, 1.215] | — | — | — | 20/28 |

- EQUIV: 90% interval from inverting the sign-flip test 0.1186 to 0.3355 (next to the 95% bootstrap interval)
P1 beside its main estimate (values of this analysis; the conditional guarantee stated below covers the Holm p only): positive in 21 of 28 data sets; per-set differences from -0.6742 to 7.468 points; Holm p 0.000154; sign test without zeros, raw p 0.0125; without the data sets with a one-class network (left out: d23517, d31, d44089, d45022, d45026; a result-dependent sensitivity analysis): raw sign-flip p 6.01e-05, Holm p 6.01e-05, 23 data sets.
EQUIV margin of 0.50 points, fixed after the pilot (the development runs): The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed.

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 1.56e-06 | 3.13e-06 | smaller of the two means 1.57; the two directions agree: True |
| P3: the four parts together | 0.15 | 0.175 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown; LOSS: smaller; EQUIV: within the margin.
Share left of the published interaction (given only if the start is established): {"joint": 0.10445094539018422, "level1": 0.04027899709333904, "level3": -0.1342804076792581, "gce": 0.1836516662068603, "matched": 0.8611955432483103}

Model of the error guarantee, for every contrast of the main result (protocol Section 6, Assumptions): the differences of the data sets are independent and symmetric about one common value of that contrast, and the claim concerns this value. Under this model the guarantee covers two families together: the main family (P1 and P2, Holm over two) and the second family (P3, Loss, Levels and EQUIV, Holm over four, opened only after the whole main family passed); the chance of rejecting at least one true null hypothesis in the two families together is at most .05. It does not cover the start test (a condition with its own p value), the raw p values of the interactions themselves against zero (Gamma_pub, Gamma_joint, Gamma_1, Gamma_3 and Gamma_GCE), or the secondary claims (the Reversal and Exact-match clauses, the sign tests, the shifted sign tests, the intervals, the per-set contrasts and every secondary analysis). If the centres differ between the data sets, only the null hypothesis that every centre lies on its null side is protected, and the mean over the data sets has no finite-sample guarantee; the same limit holds for the directional claims of P1, P2, P3, Loss and Levels and for EQUIV. The guarantee covers false rejections of true null hypotheses and is no separate guarantee for the sign of a reported direction. The statements are about the data sets that were analysed.

Hits within 10% of the target, next to the target results (protocol Section 7):

- clean, level 1: all six rules hit in 97.2% of the blocks, all four baselines in 100.0%; hits by rule: A 97.2%, B 100.0%, AdaDecay 100.0%, AWD 100.0%, SWD 100.0%, CWD 100.0%; largest deviation 22% (A).
- clean, level 3: all six rules hit in 94.4% of the blocks, all four baselines in 100.0%; hits by rule: A 96.0%, B 96.4%, AdaDecay 100.0%, AWD 100.0%, SWD 100.0%, CWD 100.0%; largest deviation 44% (B).
- noisy, level 1: all six rules hit in 92.5% of the blocks, all four baselines in 100.0%; hits by rule: A 92.5%, B 100.0%, AdaDecay 100.0%, AWD 100.0%, SWD 100.0%, CWD 100.0%; largest deviation 32% (A).
- noisy, level 3: all six rules hit in 92.1% of the blocks, all four baselines in 97.6%; hits by rule: A 94.4%, B 96.4%, AdaDecay 100.0%, AWD 97.6%, SWD 100.0%, CWD 100.0%; largest deviation 60% (B).

### S18 constants with the decay of each rule (descriptive; its test is EQUIV above)

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| interaction of these constants | 1.409 | [0.6976, 2.261] | — | — | — | 23/28 |
| published minus this | 0.2271 | [0.1037, 0.351] | — | — | — | 21/28 |

- share of the published interaction: {"ratio": 0.8611955432483102, "interval": [0.7681666434702898, 0.9214046422533946]}

### S19 split of the published interaction with the constants 1 and 3 (descriptive)

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A and B against the two constants | 0.629 | [0.1081, 1.217] | — | — | — | 20/28 |
| the two constants against the baselines | 1.007 | [0.4509, 1.608] | — | — | — | 21/28 |
| constant 1 against the baselines | 0.6331 | [0.3188, 0.9802] | — | — | — | 22/28 |
| constant 3 against the baselines | 1.381 | [0.5391, 2.307] | — | — | — | 21/28 |
| A and B against constant 1 | 1.003 | [0.3476, 1.793] | — | — | — | 20/28 |
| A and B against constant 3 | 0.2552 | [-0.3037, 0.7954] | — | — | — | 16/28 |


### Frozen constants, one per rule (descriptive)

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| interaction with the frozen constants | 0.7602 | [0.3359, 1.215] | — | — | — | 20/28 |
| own decay minus frozen constants | 0.6485 | [0.06386, 1.309] | — | — | — | 19/28 |
| published minus frozen constants | 0.8756 | [0.2616, 1.584] | — | — | — | 18/28 |

- frozen constants: {"A": 0.849, "AWD": 0.000924, "AdaDecay": 0.787, "B": 1.92, "CWD": 0.427, "SWD": 0.109}

## Other searched paths

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| rate | 1.054 | [0.397, 1.819] | — | — | — | 18/28 |
| strength | 0.001865 | [-0.2864, 0.2703] | — | — | — | 12/28 |


## By the rate of symmetric noise (data of the S22 figure: s22_noise_rates.csv)

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A and B minus baselines, published, 0% | -0.8247 | [-1.682, -0.1049] | — | — | — | 9/28 |
| A and B minus baselines, published, 10% | -0.1889 | [-0.9622, 0.6002] | — | — | — | 10/28 |
| A and B minus baselines, published, 20% | 0.8111 | [-0.05442, 1.855] | — | — | — | 16/28 |
| A and B minus baselines, published, 40% | 1.714 | [0.4968, 3.356] | — | — | — | 21/28 |
| A and B minus baselines, joint, 0% | -0.06595 | [-0.273, 0.07279] | — | — | — | 15/28 |
| A and B minus baselines, joint, 10% | 0.09573 | [-0.03637, 0.2538] | — | — | — | 16/28 |
| A and B minus baselines, joint, 20% | 0.1049 | [-0.148, 0.3563] | — | — | — | 18/28 |
| A and B minus baselines, joint, 40% | -0.06324 | [-0.9317, 0.6669] | — | — | — | 17/28 |
| A and B minus baselines, target1, 0% | -0.09229 | [-0.1832, -0.004449] | — | — | — | 7/28 |
| A and B minus baselines, target1, 10% | -0.05641 | [-0.1746, 0.06306] | — | — | — | 11/28 |
| A and B minus baselines, target1, 20% | -0.02641 | [-0.2697, 0.2239] | — | — | — | 11/28 |
| A and B minus baselines, target1, 40% | -0.2631 | [-0.9289, 0.3266] | — | — | — | 15/28 |
| A and B minus baselines, target3, 0% | -0.8073 | [-1.334, -0.3824] | — | — | — | 3/28 |
| A and B minus baselines, target3, 10% | -0.7909 | [-1.395, -0.307] | — | — | — | 4/28 |
| A and B minus baselines, target3, 20% | -1.027 | [-1.849, -0.2927] | — | — | — | 5/28 |
| A and B minus baselines, target3, 40% | -4.001 | [-6.173, -1.933] | — | — | — | 5/28 |


## Exact match, level 1

Exact-match arm (A and B, clean and noisy training, all seeds): 1008 assignments, 1008 actual replays, 0 substitutes (none), 0 scores replaced by the class shares.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| interaction | 0.04918 | [-0.1291, 0.2416] | 0.629 | — | 0.572 | 12/28 |
| exact minus tuned | -0.01671 | [-0.07722, 0.04861] | 0.624 | — | 0.851 | 15/28 |
| P2 | 1.587 | [0.9243, 2.371] | 3.47e-06 | — | 0.000912 | 23/28 |
| half minus rest | 0.7687 | [0.4758, 1.108] | 2.6e-06 | — | 0.000912 | 23/28 |
| half plus rest | 0.8671 | [0.3414, 1.493] | 0.0014 | — | 0.0872 | 19/28 |

- exact_match_differs: {"result": false, "mean": -0.016705121961577116, "p": 0.6239823028445244, "p_exact": "83749487/134217728", "rule": "exact minus tuned: paired sign-flip test without correction; the sentence is added if |mean| >= 0.5 points and p < .05"}
- assignments_without_exact_match: 0

## Exact match, level 3

Exact-match arm (A and B, clean and noisy training, all seeds): 1008 assignments, 1008 actual replays, 0 substitutes (none), 0 scores replaced by the class shares.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| interaction | -0.3055 | [-0.8656, 0.1838] | 0.306 | — | 0.185 | 10/28 |
| exact minus tuned | -0.08584 | [-0.2861, 0.03509] | 0.56 | — | 1 | 13/28 |
| P2 | 1.941 | [1.227, 2.758] | 6.63e-07 | — | 2.74e-05 | 25/28 |
| half minus rest | 1.123 | [0.6775, 1.67] | 1.39e-06 | — | 2.74e-05 | 25/28 |
| half plus rest | 0.5124 | [-0.2794, 1.357] | 0.247 | — | 0.185 | 18/28 |

- exact_match_differs: {"result": false, "mean": -0.08583854101992013, "p": 0.5601157248020172, "p_exact": "18794365/33554432", "rule": "exact minus tuned: paired sign-flip test without correction; the sentence is added if |mean| >= 0.5 points and p < .05"}
- assignments_without_exact_match: 0

## Per-set contrasts of the main tests and their spread (descriptive, no p value; next to the sensitivity analyses below)

| Contrast | Data sets | Smallest | Largest | Spread | Above +0.5 | Below -0.5 |
|---|---:|---:|---:|---:|---:|---:|
| Gamma_pub | 28 | -0.7105 | 8.319 | 9.03 | 19 | 2 |
| P1 | 28 | -0.6742 | 7.468 | 8.142 | 17 | 3 |
| P2 level 1 | 28 | -0.5341 | 7.223 | 7.758 | 21 | 2 |
| P2 level 3 | 28 | -0.4599 | 7.855 | 8.315 | 22 | 0 |
| P3 level 1, upper | 28 | -0.2357 | 3.189 | 3.424 | 14 | 0 |
| P3 level 1, lower | 28 | -0.8937 | 6.144 | 7.038 | 14 | 3 |
| P3 level 3, upper | 28 | -0.4537 | 4.494 | 4.948 | 20 | 0 |
| P3 level 3, lower | 28 | -3.239 | 7.309 | 10.55 | 11 | 7 |
| Loss | 28 | -0.9447 | 7.253 | 8.198 | 13 | 1 |
| Levels | 28 | -2.085 | 2.345 | 4.43 | 8 | 3 |
| EQUIV | 28 | -0.4322 | 0.8734 | 1.306 | 7 | 0 |

Gamma_pub is the published interaction itself (the quantity of the start); the other rows are the contrasts of the main tests. Spread is the largest minus the smallest value over the data sets. No row carries a p value, and none is covered by the error guarantee.

Per data set, in the order d3, d23, d31, d32, d46, d1462, d1475, d1486, d1501, d4534, d23517, d40499, d40668, d40975, d40982, d40984, d41027, d44089, d44122, d44123, d44125, d44128, d45020, d45021, d45022, d45026, d45028, d45035:
- Gamma_pub: 3.192, -0.01248, 1.398, -0.7105, 8.319, 0.6285, 1.147, 0.9923, 8.298, 1.625, -0.2797, -0.5892, 2.088, 6.721, 1.578, 1.337, 2.278, 0.3217, 0.2333, 0.6419, 0.7374, 1.172, 0.4152, 2.392, -0.1445, 1.339, 0.8557, -0.1747
- P1: 3.535, -0.3531, -0.6667, -0.6742, 7.468, 0.4731, 1.244, 1.462, 7.176, 1.687, 0.01544, -0.399, 1.766, 7.468, 1.535, 0.7954, 1.991, -0.1142, 0.2251, 0.5788, 1.148, 1.385, 0.367, 2.218, -0.6513, 0.9818, 0.7236, -0.3674
- P2 level 1: 2.407, -0.1898, 0.8704, -0.5341, 6.335, 0.5948, 1.068, 0.9781, 7.223, 1.584, -0.1618, -0.5303, 2.006, 6.55, 1.799, 1.292, 2.425, 1.376, 0.632, 0.6337, 1.572, 1.421, 0.4808, 1.248, 0.4081, 1.035, 1.276, 0.1593
- P2 level 3: 4.242, -0.4599, 0.537, 0.2025, 6.147, 0.7097, 1.29, 1.108, 5.139, 1.408, -0.3291, 0.2441, 2.393, 7.855, 2.25, 2.768, 1.682, 3.721, 1.318, 0.7827, 1.916, 1.082, 0.725, 2.112, 0.3009, 1.508, 1.745, -0.447
- P3 level 1, upper: 0.8104, -0.1835, 0.1713, -0.1789, 2.175, 0.2805, 0.4944, 0.4819, 3.074, 0.7715, -0.02192, -0.2357, 0.9619, 3.189, 1.01, 0.6231, 1.286, 1.215, 0.5153, 0.3127, 1.203, 0.8344, 0.2732, 0.05248, 0.4803, 0.3649, 0.8483, 0.2467
- P3 level 1, lower: 2.382, 0.171, 1.227, -0.5316, 6.144, 0.3481, 0.6529, 0.5104, 5.224, 0.8539, -0.2578, -0.3535, 1.126, 3.533, 0.5685, 0.7139, 0.9919, -0.8937, -0.282, 0.3292, -0.4656, 0.338, 0.142, 2.339, -0.6248, 0.9744, 0.007409, -0.4214
- P3 level 3, upper: 2.646, -0.4537, -0.162, 0.5577, 1.987, 0.3954, 0.7166, 0.6122, 0.9895, 0.5956, -0.1892, 0.5387, 1.349, 4.494, 1.461, 2.1, 0.5436, 3.56, 1.201, 0.4617, 1.548, 0.4955, 0.5174, 0.9163, 0.3731, 0.8382, 1.318, -0.3596
- P3 level 3, lower: 0.5466, 0.4412, 1.56, -1.268, 6.332, 0.2332, 0.4307, 0.3801, 7.309, 1.03, -0.09045, -1.128, 0.7391, 2.227, 0.1175, -0.7626, 1.734, -3.239, -0.9682, 0.1802, -0.8104, 0.677, -0.1022, 1.476, -0.5176, 0.5011, -0.4618, 0.1849
- Loss: 2.836, 0.486, 1.111, -0.09029, 7.125, 0.4123, 0.4345, 0.5885, 7.059, 1.194, -0.06236, -0.4192, 1.235, 7.253, 2.687, 1.242, 1.75, 0.2433, 0.1617, 0.3199, 0.4341, 0.9897, -0.02024, 1.047, -0.1587, 0.0954, 0.3816, -0.9447
- Levels: 1.835, -0.2702, -0.3333, 0.7366, -0.1882, 0.1149, 0.2222, 0.1303, -2.085, -0.1759, -0.1673, 0.7744, 0.3871, 1.306, 0.451, 1.476, -0.7421, 2.345, 0.6862, 0.149, 0.3448, -0.339, 0.2442, 0.8638, -0.1072, 0.4733, 0.4692, -0.6063
- EQUIV: -0.029, 0.6877, 0.5, -0.1629, 0.8734, 0.08786, 0.2096, 0.05556, 0.5931, 0.1678, -0.4322, -0.1212, 0.6872, 0.7522, 0.331, 0.2398, 0.1537, 0.01111, -0.1056, -0.04051, 0.07755, -0.3507, 0.2868, 0.5168, 0.2779, 0.6873, 0.1352, 0.268

## S7a balanced accuracy

> Start: at the published settings the interaction was 2.24 points (established).
> P1: after joint search the interaction was smaller (difference 2.21, left 0.03).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 2.17 and 2.31, left 0.06 and -0.07). Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Loss: At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy. Difference 2.50, left -0.26. Observed, not tested: the remaining value and the published interaction had opposite signs.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.14.
> Amount: with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.50 points of the published one. Published minus matched constants, mean over the data sets: 0.27 points (95% bootstrap interval 0.11 to 0.44; 90% interval from inverting the sign-flip test 0.13 to 0.41). Per data set: -0.02, 0.56, 0.78, -0.16, 0.90, 0.11, -0.25, -0.14, 0.59, 0.17, -0.47, -0.12, 0.50, 1.13, 0.70, 0.24, 1.36, 0.01, -0.11, -0.04, 0.08, -0.35, 0.29, 0.52, 0.28, 0.59, 0.13, 0.31. Data sets above +0.50: 9; below -0.50: 0; exactly +0.50: 0; exactly -0.50: 0. The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed. Matched constants alone: 1.97 points. Frozen constants, one per rule, alone: 0.69 points; published minus frozen constants: 1.55 points. The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback. Pairs of a constant with its published run: 3024; real matches: 3024; substitutes: 0; pairs with a score replaced by the class shares: 0; pairs without a match: 0. Matched constants as a share of the published interaction: 0.88 (paired 95% bootstrap interval 0.79 to 0.93). Holm decision over the four tests of the second family: within the margin (Holm p 0.0185). Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests 3.73e-09 (median above -0.50) and 0.0436 (median below +0.50). Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error guarantee. The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at or beyond the same end of the margin (-0.50 or +0.50), and the mean over the data sets has no finite-sample guarantee.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 2.238 | [1.043, 3.818] | 2.19e-05 | — | 0.00372 | 22/28 |
| joint | 0.02691 | [-0.3339, 0.3248] | 0.902 | — | 0.345 | 17/28 |
| level1 | 0.06413 | [-0.2149, 0.3716] | 0.68 | — | 0.851 | 13/28 |
| level3 | -0.07262 | [-0.5225, 0.4103] | 0.77 | — | 0.345 | 11/28 |
| P1 | 2.211 | [0.9408, 4.019] | 3.99e-05 | 3.99e-05 | 0.0125 | 21/28 |
| P2_level1 | 2.174 | [1.044, 3.785] | 3.26e-06 | — | 0.00018 | 24/28 |
| P2_level3 | 2.31 | [1.297, 3.713] | 7.53e-07 | — | 2.74e-05 | 25/28 |
| P3 level 1, upper | 1.055 | [0.4949, 1.904] | — | — | — | 25/28 |
| P3 level 1, lower | 1.183 | [0.4648, 2.028] | — | — | — | 20/28 |
| P3 level 3, upper | 1.192 | [0.6697, 1.892] | — | — | — | 24/28 |
| P3 level 3, lower | 1.046 | [0.1211, 2.145] | — | — | — | 18/28 |
| LEVELS | 0.1368 | [-0.2113, 0.4753] | 0.453 | 0.453 | 0.345 | 17/28 |
| gce | -0.2596 | [-1.379, 0.5246] | 0.66 | — | 0.0125 | 21/28 |
| LOSS | 2.497 | [0.8405, 4.955] | 5.36e-05 | 0.000215 | 0.00372 | 22/28 |
| matched | 1.967 | [0.8581, 3.432] | — | — | — | 22/28 |
| EQUIV | 0.2713 | [0.1141, 0.4372] | 0.00616 (equivalence, sign-flip) | 0.0185 | 3.73e-09 and 0.0436 (shifted to -0.5 and +0.5; conditional, sets at the bound left out) | 19/28 |
| frozen | 0.6855 | [0.1269, 1.22] | — | — | — | 20/28 |

- EQUIV: 90% interval from inverting the sign-flip test 0.1278 to 0.4148 (next to the 95% bootstrap interval)
| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 3.26e-06 | 6.53e-06 | smaller of the two means 2.174; the two directions agree: True |
| P3: the four parts together | 0.0604 | 0.121 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown; LOSS: smaller; EQUIV: within the margin.
Share left of the published interaction (given only if the start is established): {"joint": 0.012026559210867194, "level1": 0.02865593656349756, "level3": -0.03245262528662044, "gce": -0.11600702878155271, "matched": 0.8787649050823693}

## S7b calibration error

> Start: at the published settings the interaction was 0.014 (error from 0 to 1) (established).
> P1: after joint search the interaction was not shown to differ, which is no evidence that it stayed the same (difference 0.013, left 0.001).
> P2: with every rule tuned toward the same target decay the interaction was not shown to differ, which is no evidence that it stayed the same at level 1 and level 3 together (differences 0.011 and 0.012, left 0.003 and 0.002).
> P3: not tested, because the start, P1 and P2 were not all shown.
> Loss: At the published settings, the comparison of the two losses was not tested, because the start, P1 and P2 were not all shown. Difference 0.019, left -0.005. Observed, not tested: the remaining value and the published interaction had opposite signs.
> Levels: not tested; level 1 minus level 3: 0.001.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 0.01396 | [0.002748, 0.02789] | 0.0224 | — | 0.0357 | 20/28 |
| joint | 0.001387 | [-0.004466, 0.008062] | 0.689 | — | 0.851 | 13/28 |
| level1 | 0.003311 | [-6.709e-05, 0.006962] | 0.0837 | — | 0.345 | 17/28 |
| level3 | 0.002421 | [-0.005448, 0.01141] | 0.61 | — | 0.572 | 16/28 |
| P1 | 0.01257 | [0.0009012, 0.02611] | 0.0421 | 0.0841 | 0.00372 | 22/28 |
| P2_level1 | 0.01065 | [0.0001169, 0.02346] | 0.0849 | — | 0.185 | 18/28 |
| P2_level3 | 0.01154 | [0.002324, 0.02108] | 0.0254 | — | 0.185 | 18/28 |
| P3 level 1, upper | 0.003668 | [-0.001996, 0.009924] | — | — | — | 15/28 |
| P3 level 1, lower | 0.01029 | [0.002623, 0.01928] | — | — | — | 21/28 |
| P3 level 3, upper | 0.004558 | [-0.001691, 0.01097] | — | — | — | 17/28 |
| P3 level 3, lower | 0.0094 | [-0.002549, 0.0243] | — | — | — | 19/28 |
| LEVELS | 0.0008902 | [-0.007772, 0.009062] | — | — | — | 17/28 |
| gce | -0.004743 | [-0.01087, 0.0005324] | — | — | — | 14/28 |
| LOSS | 0.0187 | [0.006487, 0.03395] | — | — | — | 18/28 |
| matched | 0.01154 | [0.002775, 0.02273] | — | — | — | 20/28 |
| published minus matched constants | 0.002421 | [-0.0009087, 0.005731] | — | — | — | 18/28 |
| frozen | 0.01661 | [0.009943, 0.02322] | — | — | — | 23/28 |

| Threshold of 0 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | True | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.0849 | 0.0849 | smaller of the two means 0.01065; the two directions agree: True |
| P3: the four parts together | — | — | not tested: the second family is closed |

Verdicts: start: established; P1: not shown; P2: not shown; P3: not tested; LEVELS: not tested; LOSS: not tested.
Share left of the published interaction (given only if the start is established): {"joint": 0.09934276756017482, "level1": 0.2372087314805445, "level3": 0.17343236692287592, "gce": -0.3398201080189721, "matched": 0.8265789262167689}

## main tests, without data sets with a one-class network (result-dependent sensitivity analysis)

> Start: at the published settings the interaction was 1.88 points (established).
> P1: after joint search the interaction was smaller (difference 1.80, left 0.07).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.76 and 2.01, left 0.12 and -0.13). Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Loss: At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy. Difference 1.57, left 0.30.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.25.
> Amount: with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.50 points of the published one. Published minus matched constants, mean over the data sets: 0.23 points (95% bootstrap interval 0.10 to 0.36; 90% interval from inverting the sign-flip test 0.12 to 0.35). Per data set: -0.03, 0.69, -0.16, 0.87, 0.09, 0.21, 0.06, 0.59, 0.17, -0.12, 0.69, 0.75, 0.33, 0.24, 0.15, -0.11, -0.04, 0.08, -0.35, 0.29, 0.52, 0.14, 0.27. Data sets above +0.50: 6; below -0.50: 0; exactly +0.50: 0; exactly -0.50: 0. The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed. Matched constants alone: 1.65 points. Frozen constants, one per rule, alone: 0.80 points; published minus frozen constants: 1.07 points. The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback. Pairs of a constant with its published run: 2484; real matches: 2484; substitutes: 0; pairs with a score replaced by the class shares: 0; pairs without a match: 0. Matched constants as a share of the published interaction: 0.88 (paired 95% bootstrap interval 0.80 to 0.93). Holm decision over the four tests of the second family: within the margin (Holm p 0.00139). Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests 1.19e-07 (median above -0.50) and 0.0173 (median below +0.50). Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error guarantee. The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at or beyond the same end of the margin (-0.50 or +0.50), and the mean over the data sets has no finite-sample guarantee.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.877 | [0.9658, 2.976] | 3.89e-05 | — | 0.0026 | 19/23 |
| joint | 0.07453 | [-0.08572, 0.2446] | 0.401 | — | 0.405 | 14/23 |
| level1 | 0.119 | [-0.1037, 0.3793] | 0.376 | — | 0.678 | 13/23 |
| level3 | -0.1325 | [-0.5221, 0.3227] | 0.569 | — | 0.21 | 8/23 |
| P1 | 1.802 | [0.9301, 2.833] | 6.01e-05 | 6.01e-05 | 0.0026 | 19/23 |
| P2_level1 | 1.758 | [0.9869, 2.67] | 1.31e-05 | — | 0.000488 | 20/23 |
| P2_level3 | 2.009 | [1.252, 2.886] | 3.81e-06 | — | 6.6e-05 | 21/23 |
| P3 level 1, upper | 0.8194 | [0.4849, 1.208] | — | — | — | 20/23 |
| P3 level 1, lower | 1.057 | [0.4239, 1.826] | — | — | — | 18/23 |
| P3 level 3, upper | 1.071 | [0.686, 1.519] | — | — | — | 21/23 |
| P3 level 3, lower | 0.8059 | [0.06761, 1.723] | — | — | — | 16/23 |
| LEVELS | 0.2515 | [-0.08441, 0.5626] | 0.154 | 0.154 | 0.0931 | 16/23 |
| gce | 0.3046 | [0.06405, 0.5431] | 0.0257 | — | 0.0106 | 18/23 |
| LOSS | 1.572 | [0.7156, 2.59] | 0.000156 | 0.000624 | 0.0026 | 19/23 |
| matched | 1.646 | [0.7987, 2.661] | — | — | — | 19/23 |
| EQUIV | 0.231 | [0.1034, 0.3628] | 0.000463 (equivalence, sign-flip) | 0.00139 | 1.19e-07 and 0.0173 (shifted to -0.5 and +0.5; conditional, sets at the bound left out) | 17/23 |
| frozen | 0.8031 | [0.3324, 1.328] | — | — | — | 17/23 |

- EQUIV: 90% interval from inverting the sign-flip test 0.1153 to 0.3466 (next to the 95% bootstrap interval)
| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 1.31e-05 | 2.62e-05 | smaller of the two means 1.758; the two directions agree: True |
| P3: the four parts together | 0.0662 | 0.132 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown; LOSS: smaller; EQUIV: within the margin.
Share left of the published interaction (given only if the start is established): {"joint": 0.03970876246650925, "level1": 0.06341480045261819, "level3": -0.07059374805552061, "gce": 0.1622856638225152, "matched": 0.8769102188423491}

Left out: ['d23517', 'd31', 'd44089', 'd45022', 'd45026']

## S8 other learning rate and wider network


Setting lr001

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.465 | [0.8607, 2.156] | 2.13e-06 | — | 0.00018 | 24/28 |
| level1 | 0.1384 | [0.03579, 0.246] | 0.0167 | — | 0.0872 | 19/28 |
| level3 | -0.1733 | [-0.516, 0.1445] | 0.328 | — | 0.345 | 11/28 |
| P2_level1 | 1.327 | [0.7465, 1.984] | 1.72e-05 | — | 0.00372 | 22/28 |
| P2_level3 | 1.639 | [1.054, 2.257] | 1.49e-06 | — | 0.00018 | 24/28 |

- holm_p: 1.7181038856506348e-05
- verdict: "smaller"

Setting wide

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.208 | [0.7132, 1.848] | 1.57e-06 | — | 0.000912 | 23/28 |
| level1 | -0.003112 | [-0.1977, 0.1832] | 0.975 | — | 0.851 | 15/28 |
| level3 | -0.09421 | [-0.4346, 0.227] | 0.597 | — | 0.572 | 12/28 |
| P2_level1 | 1.211 | [0.7147, 1.797] | 8.41e-06 | — | 0.00372 | 22/28 |
| P2_level3 | 1.302 | [0.7647, 1.996] | 5.99e-06 | — | 2.74e-05 | 25/28 |

- holm_p: 1.6823410987854004e-05
- verdict: "smaller"

## S9a without data sets with related rows

> Start: at the published settings the interaction was 1.71 points (established).
> P1: after joint search the interaction was smaller (difference 1.56, left 0.15).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.64 and 1.98, left 0.07 and -0.26). Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Loss: At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy. Difference 1.37, left 0.34.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.33.
> Amount: with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.50 points of the published one. Published minus matched constants, mean over the data sets: 0.26 points (95% bootstrap interval 0.11 to 0.40; 90% interval from inverting the sign-flip test 0.12 to 0.39). Per data set: -0.03, 0.69, 0.50, 0.87, 0.21, 0.17, -0.43, 0.69, 0.75, 0.33, 0.15, 0.01, -0.11, -0.04, 0.08, -0.35, 0.29, 0.52, 0.69, 0.14, 0.27. Data sets above +0.50: 6; below -0.50: 0; exactly +0.50: 1; exactly -0.50: 0. The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed. Matched constants alone: 1.46 points. Frozen constants, one per rule, alone: 0.89 points; published minus frozen constants: 0.83 points. The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback. Pairs of a constant with its published run: 2268; real matches: 2268; substitutes: 0; pairs with a score replaced by the class shares: 0; pairs without a match: 0. Matched constants as a share of the published interaction: 0.85 (paired 95% bootstrap interval 0.74 to 0.92). Holm decision over the four tests of the second family: within the margin (Holm p 0.00893). Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests 4.77e-07 (median above -0.50) and 0.0577 (median below +0.50). Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error guarantee. The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at or beyond the same end of the margin (-0.50 or +0.50), and the mean over the data sets has no finite-sample guarantee.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.714 | [0.9203, 2.689] | 1.53e-05 | — | 0.00149 | 18/21 |
| joint | 0.1502 | [-0.05572, 0.4096] | 0.251 | — | 0.189 | 14/21 |
| level1 | 0.06975 | [-0.1902, 0.361] | 0.649 | — | 1 | 11/21 |
| level3 | -0.2614 | [-0.7197, 0.1687] | 0.293 | — | 0.664 | 9/21 |
| P1 | 1.564 | [0.7373, 2.568] | 0.000224 | 0.000224 | 0.0072 | 17/21 |
| P2_level1 | 1.644 | [0.9955, 2.433] | 6.68e-06 | — | 0.000221 | 19/21 |
| P2_level3 | 1.975 | [1.184, 2.886] | 1.91e-05 | — | 0.00149 | 18/21 |
| P3 level 1, upper | 0.7872 | [0.4943, 1.134] | — | — | — | 19/21 |
| P3 level 1, lower | 0.9267 | [0.3297, 1.655] | — | — | — | 16/21 |
| P3 level 3, upper | 1.118 | [0.6369, 1.652] | — | — | — | 17/21 |
| P3 level 3, lower | 0.5955 | [-0.0833, 1.367] | — | — | — | 15/21 |
| LEVELS | 0.3312 | [0.03062, 0.6663] | 0.0601 | 0.12 | 0.383 | 13/21 |
| gce | 0.3445 | [0.08702, 0.5885] | 0.0172 | — | 0.0072 | 17/21 |
| LOSS | 1.369 | [0.5811, 2.328] | 0.000284 | 0.00114 | 0.00149 | 18/21 |
| matched | 1.457 | [0.7217, 2.356] | — | — | — | 19/21 |
| EQUIV | 0.2565 | [0.1055, 0.4049] | 0.00298 (equivalence, sign-flip) | 0.00893 | 4.77e-07 and 0.0577 (shifted to -0.5 and +0.5; conditional, sets at the bound left out) | 16/21 |
| frozen | 0.8878 | [0.3878, 1.437] | — | — | — | 15/21 |

- EQUIV: 90% interval from inverting the sign-flip test 0.121 to 0.392 (next to the 95% bootstrap interval)
| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 1.91e-05 | 3.81e-05 | smaller of the two means 1.644; the two directions agree: True |
| P3: the four parts together | 0.13 | 0.13 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown; LOSS: smaller; EQUIV: within the margin.
Share left of the published interaction (given only if the start is established): {"joint": 0.08764703816032725, "level1": 0.04069572031651452, "level3": -0.15253668487255598, "gce": 0.20099478568500756, "matched": 0.8503112350015843}

## S9b one data set left out at a time

- published: {"smallest_mean": 1.3882467391962159, "largest_mean": 1.7226845704100555, "largest_p": 2.4497509002685547e-05}
- P1: {"smallest_mean": 1.2425794033238526, "largest_mean": 1.5441532311803228, "largest_p": 0.00030885636806488037}
- P2 level 1: {"smallest_mean": 1.3605093024745076, "largest_mean": 1.6478248537727465, "largest_p": 3.129243850708008e-06}
- P2 level 3: {"smallest_mean": 1.6332285835918814, "largest_mean": 1.9411938050857531, "largest_p": 1.341104507446289e-06}
- P2 together (smaller of the two means): {"smallest_mean": 1.3605093024745076, "largest_mean": 1.6478248537727465, "largest_p": 3.129243850708008e-06}

## S9c without d44123

> Start: at the published settings the interaction was 1.67 points (established).
> P1: after joint search the interaction was smaller (difference 1.50, left 0.17).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.60 and 1.90, left 0.07 and -0.22). Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Loss: At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy. Difference 1.37, left 0.30.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.29.
> Amount: with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.50 points of the published one. Published minus matched constants, mean over the data sets: 0.24 points (95% bootstrap interval 0.11 to 0.36; 90% interval from inverting the sign-flip test 0.13 to 0.35). Per data set: -0.03, 0.69, 0.50, -0.16, 0.87, 0.09, 0.21, 0.06, 0.59, 0.17, -0.43, -0.12, 0.69, 0.75, 0.33, 0.24, 0.15, 0.01, -0.11, 0.08, -0.35, 0.29, 0.52, 0.28, 0.69, 0.14, 0.27. Data sets above +0.50: 7; below -0.50: 0; exactly +0.50: 1; exactly -0.50: 0. The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed. Matched constants alone: 1.44 points. Frozen constants, one per rule, alone: 0.77 points; published minus frozen constants: 0.90 points. The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback. Pairs of a constant with its published run: 2916; real matches: 2916; substitutes: 0; pairs with a score replaced by the class shares: 0; pairs without a match: 0. Matched constants as a share of the published interaction: 0.86 (paired 95% bootstrap interval 0.76 to 0.92). Holm decision over the four tests of the second family: within the margin (Holm p 0.000793). Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests 7.45e-09 (median above -0.50) and 0.0145 (median below +0.50). Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error guarantee. The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at or beyond the same end of the margin (-0.50 or +0.50), and the mean over the data sets has no finite-sample guarantee.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.673 | [0.8696, 2.636] | 2e-05 | — | 0.00592 | 21/27 |
| joint | 0.1748 | [-0.01709, 0.394] | 0.11 | — | 0.248 | 17/27 |
| level1 | 0.06802 | [-0.1494, 0.3108] | 0.588 | — | 1 | 14/27 |
| level3 | -0.2226 | [-0.6584, 0.2359] | 0.347 | — | 0.248 | 10/27 |
| P1 | 1.498 | [0.7125, 2.433] | 0.000221 | 0.000221 | 0.0192 | 20/27 |
| P2_level1 | 1.605 | [0.9412, 2.406] | 2.67e-06 | — | 0.000311 | 23/27 |
| P2_level3 | 1.895 | [1.206, 2.684] | 1.24e-06 | — | 4.92e-05 | 24/27 |
| P3 level 1, upper | 0.7683 | [0.4753, 1.112] | — | — | — | 23/27 |
| P3 level 1, lower | 0.9043 | [0.3332, 1.585] | — | — | — | 19/27 |
| P3 level 3, upper | 1.059 | [0.672, 1.504] | — | — | — | 23/27 |
| P3 level 3, lower | 0.6137 | [-0.09838, 1.467] | — | — | — | 17/27 |
| LEVELS | 0.2906 | [-0.03578, 0.6091] | 0.0939 | 0.188 | 0.248 | 17/27 |
| gce | 0.2996 | [0.07754, 0.5229] | 0.0159 | — | 0.00592 | 21/27 |
| LOSS | 1.373 | [0.6291, 2.28] | 9.94e-05 | 0.000397 | 0.00592 | 21/27 |
| matched | 1.436 | [0.6931, 2.321] | — | — | — | 22/27 |
| EQUIV | 0.237 | [0.112, 0.3613] | 0.000264 (equivalence, sign-flip) | 0.000793 | 7.45e-09 and 0.0145 (shifted to -0.5 and +0.5; conditional, sets at the bound left out) | 21/27 |
| frozen | 0.7747 | [0.3435, 1.244] | — | — | — | 19/27 |

- EQUIV: 90% interval from inverting the sign-flip test 0.1256 to 0.3483 (next to the 95% bootstrap interval)
| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 2.67e-06 | 5.33e-06 | smaller of the two means 1.605; the two directions agree: True |
| P3: the four parts together | 0.156 | 0.188 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown; LOSS: smaller; EQUIV: within the margin.
Share left of the published interaction (given only if the start is established): {"joint": 0.10453701675146174, "level1": 0.04066910803510356, "level3": -0.13307259700321633, "gce": 0.1791321609758518, "matched": 0.8583255699726223}

## S9c without d45028

> Start: at the published settings the interaction was 1.66 points (established).
> P1: after joint search the interaction was smaller (difference 1.49, left 0.17).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.58 and 1.86, left 0.08 and -0.19). Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Loss: At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy. Difference 1.37, left 0.29.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.28.
> Amount: with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within 0.50 points of the published one. Published minus matched constants, mean over the data sets: 0.23 points (95% bootstrap interval 0.10 to 0.36; 90% interval from inverting the sign-flip test 0.12 to 0.34). Per data set: -0.03, 0.69, 0.50, -0.16, 0.87, 0.09, 0.21, 0.06, 0.59, 0.17, -0.43, -0.12, 0.69, 0.75, 0.33, 0.24, 0.15, 0.01, -0.11, -0.04, 0.08, -0.35, 0.29, 0.52, 0.28, 0.69, 0.27. Data sets above +0.50: 7; below -0.50: 0; exactly +0.50: 1; exactly -0.50: 0. The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin was chosen, and no independent justification of the margin is claimed. Matched constants alone: 1.43 points. Frozen constants, one per rule, alone: 0.78 points; published minus frozen constants: 0.88 points. The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback. Pairs of a constant with its published run: 2916; real matches: 2916; substitutes: 0; pairs with a score replaced by the class shares: 0; pairs without a match: 0. Matched constants as a share of the published interaction: 0.86 (paired 95% bootstrap interval 0.77 to 0.92). Holm decision over the four tests of the second family: within the margin (Holm p 0.000719). Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests 7.45e-09 (median above -0.50) and 0.0145 (median below +0.50). Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error guarantee. The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at or beyond the same end of the margin (-0.50 or +0.50), and the mean over the data sets has no finite-sample guarantee.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.665 | [0.8652, 2.633] | 2.18e-05 | — | 0.00592 | 21/27 |
| joint | 0.1723 | [-0.01675, 0.3936] | 0.116 | — | 0.248 | 17/27 |
| level1 | 0.0839 | [-0.1289, 0.3233] | 0.499 | — | 0.701 | 15/27 |
| level3 | -0.1948 | [-0.6288, 0.2539] | 0.408 | — | 0.248 | 10/27 |
| P1 | 1.492 | [0.7016, 2.438] | 0.000237 | 0.000237 | 0.0192 | 20/27 |
| P2_level1 | 1.581 | [0.912, 2.396] | 3.11e-06 | — | 0.000311 | 23/27 |
| P2_level3 | 1.86 | [1.168, 2.658] | 1.34e-06 | — | 4.92e-05 | 24/27 |
| P3 level 1, upper | 0.7484 | [0.4526, 1.093] | — | — | — | 23/27 |
| P3 level 1, lower | 0.9162 | [0.3471, 1.597] | — | — | — | 19/27 |
| P3 level 3, upper | 1.027 | [0.6371, 1.473] | — | — | — | 23/27 |
| P3 level 3, lower | 0.6375 | [-0.0712, 1.489] | — | — | — | 18/27 |
| LEVELS | 0.2787 | [-0.04188, 0.5997] | 0.108 | 0.215 | 0.248 | 17/27 |
| gce | 0.294 | [0.07259, 0.516] | 0.0175 | — | 0.00592 | 21/27 |
| LOSS | 1.371 | [0.628, 2.278] | 0.000105 | 0.000419 | 0.00592 | 21/27 |
| matched | 1.434 | [0.6919, 2.328] | — | — | — | 22/27 |
| EQUIV | 0.2305 | [0.1047, 0.3552] | 0.00024 (equivalence, sign-flip) | 0.000719 | 7.45e-09 and 0.0145 (shifted to -0.5 and +0.5; conditional, sets at the bound left out) | 20/27 |
| frozen | 0.782 | [0.3539, 1.247] | — | — | — | 19/27 |

- EQUIV: 90% interval from inverting the sign-flip test 0.1179 to 0.343 (next to the 95% bootstrap interval)
| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |
| LOSS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 3.11e-06 | 6.23e-06 | smaller of the two means 1.581; the two directions agree: True |
| P3: the four parts together | 0.136 | 0.215 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown; LOSS: smaller; EQUIV: within the margin.
Share left of the published interaction (given only if the start is established): {"joint": 0.10349992796207745, "level1": 0.050400692981304285, "level3": -0.11704217736892984, "gce": 0.17659834715562583, "matched": 0.8615611779563499}

## S10a class-dependent noise, 20%

> Start: at the published settings the interaction was 1.13 points (established).
> P1: after joint search the interaction was not shown to differ, which is no evidence that it stayed the same (difference 0.83, left 0.31).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.48 and 1.59, left -0.35 and -0.45). Observed, not tested: at level 1 the remaining value and the published interaction had opposite signs. Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: not tested, because the start, P1 and P2 were not all shown.
> Levels: not tested; level 1 minus level 3: 0.11.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.132 | [0.4464, 1.957] | 0.00178 | — | 0.0125 | 21/28 |
| joint | 0.3069 | [-0.09699, 0.7001] | 0.152 | — | 0.185 | 18/28 |
| level1 | -0.3465 | [-0.8262, 0.01754] | 0.114 | — | 0.572 | 12/28 |
| level3 | -0.4548 | [-1.008, 0.1174] | 0.131 | — | 0.345 | 11/28 |
| P1 | 0.8256 | [0.02492, 1.71] | 0.073 | 0.073 | 0.345 | 17/28 |
| P2_level1 | 1.479 | [0.7865, 2.268] | 0.000147 | — | 0.0357 | 20/28 |
| P2_level3 | 1.587 | [0.9302, 2.26] | 6.99e-05 | — | 0.00018 | 24/28 |
| P3 level 1, upper | 0.9127 | [0.4777, 1.428] | — | — | — | 19/28 |
| P3 level 1, lower | 0.2198 | [-0.4438, 0.8715] | — | — | — | 14/28 |
| P3 level 3, upper | 1.021 | [0.5251, 1.495] | — | — | — | 23/28 |
| P3 level 3, lower | 0.1114 | [-0.6758, 0.9746] | — | — | — | 14/28 |
| LEVELS | 0.1083 | [-0.4579, 0.6535] | — | — | — | 16/28 |

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | False | False |
| P1 | True | False | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.000147 | 0.000294 | smaller of the two means 1.479; the two directions agree: True |
| P3: the four parts together | — | — | not tested: the second family is closed |

Verdicts: start: established; P1: not shown; P2: smaller; P3: not tested; LEVELS: not tested.
Share left of the published interaction (given only if the start is established): {"joint": 0.270974088185927, "level1": -0.3059414883562917, "level3": -0.4015910133728187}

P2 in the family of the three further kinds of noise: raw p 0.000147, Holm p over the three 0.000441, verdict: smaller.

## S10a class-dependent noise, 20%, without data sets with a one-class network (result-dependent sensitivity analysis)

> Start: at the published settings the interaction was 1.43 points (established).
> P1: after joint search the interaction was smaller (difference 1.22, left 0.21).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 1.61 and 1.89, left -0.18 and -0.45). Observed, not tested: at level 1 the remaining value and the published interaction had opposite signs. Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.28.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 1.435 | [0.4636, 2.574] | 0.00859 | — | 0.0636 | 14/19 |
| joint | 0.2118 | [-0.08487, 0.5277] | 0.213 | — | 0.359 | 12/19 |
| level1 | -0.1752 | [-0.464, 0.08774] | 0.259 | — | 1 | 9/19 |
| level3 | -0.4528 | [-0.99, 0.129] | 0.143 | — | 0.359 | 7/19 |
| P1 | 1.223 | [0.2266, 2.354] | 0.0364 | 0.0364 | 0.0636 | 14/19 |
| P2_level1 | 1.61 | [0.7236, 2.609] | 0.00156 | — | 0.0636 | 14/19 |
| P2_level3 | 1.887 | [1.195, 2.658] | 2.29e-05 | — | 7.63e-05 | 18/19 |
| P3 level 1, upper | 0.8925 | [0.4559, 1.354] | — | — | — | 14/19 |
| P3 level 1, lower | 0.5421 | [-0.1216, 1.312] | — | — | — | 11/19 |
| P3 level 3, upper | 1.17 | [0.8113, 1.57] | — | — | — | 18/19 |
| P3 level 3, lower | 0.2646 | [-0.6801, 1.354] | — | — | — | 9/19 |
| LEVELS | 0.2776 | [-0.1333, 0.6782] | 0.208 | 0.416 | 0.359 | 12/19 |

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | False | False |
| P1 | True | False | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.00156 | 0.00313 | smaller of the two means 1.61; the two directions agree: True |
| P3: the four parts together | 0.638 | 0.638 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown.
Share left of the published interaction (given only if the start is established): {"joint": 0.14759635957790893, "level1": -0.12211198459213249, "level3": -0.31559974454677264}

Left out: ['d23517', 'd31', 'd40668', 'd44089', 'd45020', 'd45021', 'd45022', 'd45026', 'd45035']

## S10b symmetric noise, 10%

> Start: at the published settings the interaction was 0.64 points (established).
> P1: after joint search the interaction was not shown to differ, which is no evidence that it stayed the same (difference 0.47, left 0.16).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 0.60 and 0.62, left 0.04 and 0.02).
> P3: not tested, because the start, P1 and P2 were not all shown.
> Levels: not tested; level 1 minus level 3: 0.02.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 0.6358 | [0.2085, 1.127] | 0.00754 | — | 0.0357 | 20/28 |
| joint | 0.1617 | [-0.02715, 0.4066] | 0.172 | — | 0.701 | 12/28 |
| level1 | 0.03588 | [-0.05832, 0.1336] | 0.474 | — | 0.851 | 15/28 |
| level3 | 0.01637 | [-0.1567, 0.1902] | 0.859 | — | 0.572 | 16/28 |
| P1 | 0.4741 | [0.008318, 0.9681] | 0.0683 | 0.0683 | 0.345 | 17/28 |
| P2_level1 | 0.5999 | [0.1845, 1.084] | 0.00948 | — | 0.0125 | 21/28 |
| P2_level3 | 0.6194 | [0.2469, 1.043] | 0.00224 | — | 0.00372 | 22/28 |
| P3 level 1, upper | 0.282 | [0.06802, 0.526] | — | — | — | 20/28 |
| P3 level 1, lower | 0.3538 | [0.09795, 0.6385] | — | — | — | 18/28 |
| P3 level 3, upper | 0.3015 | [0.1133, 0.5159] | — | — | — | 21/28 |
| P3 level 3, lower | 0.3343 | [0.00101, 0.7071] | — | — | — | 16/28 |
| LEVELS | 0.01951 | [-0.1346, 0.1813] | — | — | — | 12/28 |

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | False | False |
| P1 | False | False | False |
| P2_level1 | True | False | False |
| P2_level3 | True | False | False |
| LEVELS | False | False | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.00948 | 0.019 | smaller of the two means 0.5999; the two directions agree: True |
| P3: the four parts together | — | — | not tested: the second family is closed |

Verdicts: start: established; P1: not shown; P2: smaller; P3: not tested; LEVELS: not tested.
Share left of the published interaction (given only if the start is established): {"joint": 0.2542840548001363, "level1": 0.05643570807003285, "level3": 0.02574627798722814}

P2 in the family of the three further kinds of noise: raw p 0.00948, Holm p over the three 0.00948, verdict: smaller.

## S10b symmetric noise, 10%, without data sets with a one-class network (result-dependent sensitivity analysis)

> Start: at the published settings the interaction was 0.77 points (established).
> P1: after joint search the interaction was smaller (difference 0.73, left 0.04).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 0.76 and 0.68, left 0.00 and 0.09).
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: -0.08.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 0.7675 | [0.2608, 1.347] | 0.008 | — | 0.0347 | 17/23 |
| joint | 0.03893 | [-0.08496, 0.1875] | 0.634 | — | 0.286 | 8/23 |
| level1 | 0.003825 | [-0.0925, 0.1037] | 0.941 | — | 1 | 11/23 |
| level3 | 0.08729 | [-0.08003, 0.2653] | 0.35 | — | 0.405 | 14/23 |
| P1 | 0.7286 | [0.2469, 1.26] | 0.00852 | 0.0105 | 0.0931 | 16/23 |
| P2_level1 | 0.7637 | [0.2824, 1.318] | 0.00447 | — | 0.0026 | 19/23 |
| P2_level3 | 0.6802 | [0.2493, 1.178] | 0.00527 | — | 0.0026 | 19/23 |
| P3 level 1, upper | 0.3799 | [0.1427, 0.6538] | — | — | — | 19/23 |
| P3 level 1, lower | 0.3876 | [0.08634, 0.7285] | — | — | — | 15/23 |
| P3 level 3, upper | 0.2965 | [0.0905, 0.5335] | — | — | — | 18/23 |
| P3 level 3, lower | 0.471 | [0.09397, 0.8941] | — | — | — | 15/23 |
| LEVELS | -0.08347 | [-0.2254, 0.05829] | 0.27 | 0.27 | 0.21 | 8/23 |

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | False | False |
| P1 | True | False | False |
| P2_level1 | True | False | False |
| P2_level3 | True | False | False |
| LEVELS | False | False | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.00527 | 0.0105 | smaller of the two means 0.6802; the two directions agree: True |
| P3: the four parts together | 0.0305 | 0.061 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown.
Share left of the published interaction (given only if the start is established): {"joint": 0.05071896853262277, "level1": 0.004983049971879858, "level3": 0.11373502836186966}

Left out: ['d23517', 'd31', 'd44089', 'd45022', 'd45026']

## S10c symmetric noise, 40%

> Start: at the published settings the interaction was 2.54 points (established).
> P1: after joint search the interaction was smaller (difference 2.54, left 0.00).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 2.71 and 5.73, left -0.17 and -3.19). Observed, not tested: at level 1 the remaining value and the published interaction had opposite signs. Observed, not tested: at level 3 the remaining value and the published interaction had opposite signs; in absolute size it was larger than the published interaction.
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Levels: the interaction differed between the two levels; level 1 minus level 3: 3.02.
> Reversal (secondary): at level 3 the interaction was negative.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 2.539 | [1.112, 4.315] | 0.000227 | — | 0.00372 | 22/28 |
| joint | 0.002712 | [-0.8571, 0.7077] | 0.995 | — | 0.572 | 16/28 |
| level1 | -0.1708 | [-0.8049, 0.3872] | 0.6 | — | 0.851 | 15/28 |
| level3 | -3.194 | [-5.375, -1.147] | 0.00639 | — | 0.0872 | 9/28 |
| P1 | 2.536 | [1.124, 4.233] | 0.000516 | 0.000516 | 0.0357 | 20/28 |
| P2_level1 | 2.71 | [1.366, 4.281] | 0.00017 | — | 0.0125 | 21/28 |
| P2_level3 | 5.733 | [3.637, 7.899] | 6.96e-06 | — | 2.74e-05 | 25/28 |
| P3 level 1, upper | 1.44 | [0.7055, 2.243] | — | — | — | 18/28 |
| P3 level 1, lower | 1.099 | [-0.02142, 2.352] | — | — | — | 19/28 |
| P3 level 3, upper | 4.463 | [2.561, 6.501] | — | — | — | 25/28 |
| P3 level 3, lower | -1.924 | [-4.445, 0.6058] | — | — | — | 14/28 |
| LEVELS | 3.023 | [0.9828, 5.187] | 0.00871 | 0.0174 | 0.0872 | 19/28 |

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | True | True | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.00017 | 0.000341 | smaller of the two means 2.71; the two directions agree: True |
| P3: the four parts together | 1 | 1 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: differ. Reversal at level 3.
Share left of the published interaction (given only if the start is established): {"joint": 0.0010681771878364547, "level1": -0.06726930424453266, "level3": -1.2577273820585915}

P2 in the family of the three further kinds of noise: raw p 0.00017, Holm p over the three 0.000441, verdict: smaller.

## S10c symmetric noise, 40%, without data sets with a one-class network (result-dependent sensitivity analysis)

> Start: at the published settings the interaction was 4.85 points (established).
> P1: after joint search the interaction was smaller (difference 4.18, left 0.67).
> P2: with every rule tuned toward the same target decay the interaction was smaller at level 1 and level 3 together (differences 4.46 and 4.51, left 0.39 and 0.34).
> P3: it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left.
> Levels: a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; level 1 minus level 3: 0.05.

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published | 4.849 | [1.876, 8.323] | 0.00342 | — | 0.0386 | 10/12 |
| joint | 0.6659 | [-0.04755, 1.541] | 0.142 | — | 0.388 | 8/12 |
| level1 | 0.3886 | [-0.1265, 0.9242] | 0.198 | — | 0.774 | 7/12 |
| level3 | 0.3355 | [-0.9103, 1.905] | 0.685 | — | 1 | 6/12 |
| P1 | 4.183 | [1.598, 7.266] | 0.00684 | 0.0107 | 0.146 | 9/12 |
| P2_level1 | 4.46 | [1.856, 7.475] | 0.00537 | — | 0.0386 | 10/12 |
| P2_level3 | 4.513 | [2.326, 7.067] | 0.000488 | — | 0.000488 | 12/12 |
| P3 level 1, upper | 2.036 | [0.8833, 3.337] | — | — | — | 9/12 |
| P3 level 1, lower | 2.813 | [0.9234, 5.018] | — | — | — | 10/12 |
| P3 level 3, upper | 2.089 | [1.171, 3.343] | — | — | — | 12/12 |
| P3 level 3, lower | 2.76 | [0.2669, 5.833] | — | — | — | 10/12 |
| LEVELS | 0.05302 | [-1.177, 1.155] | 0.925 | 0.925 | 0.388 | 8/12 |

| Threshold of 0.5 | Observed mean reaches it in size | Lower end of the 95% interval above it | Upper end below its negative |
|---|---|---|---|
| published | True | True | False |
| P1 | True | True | False |
| P2_level1 | True | True | False |
| P2_level3 | True | True | False |
| LEVELS | False | False | False |

| Combined test | Raw p | Holm p | Note |
|---|---:|---:|---|
| P2: both levels together | 0.00537 | 0.0107 | smaller of the two means 4.46; the two directions agree: True |
| P3: the four parts together | 0.0791 | 0.158 | second family open |

Verdicts: start: established; P1: smaller; P2: smaller; P3: not shown; LEVELS: not shown.
Share left of the published interaction (given only if the start is established): {"joint": 0.13732758443499926, "level1": 0.08013327302414873, "level3": 0.06919765245507155}

Left out: ['d1486', 'd23517', 'd31', 'd40668', 'd44089', 'd44122', 'd44123', 'd44125', 'd44128', 'd45020', 'd45021', 'd45022', 'd45026', 'd45028', 'd45035', 'd4534']

## S1 pairs of rules

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| published: A against AdaDecay | 0.6979 | [0.1406, 1.364] | 0.029 | 0.348 | 0.0872 | 19/28 |
| published: A against AWD | 1.717 | [0.9784, 2.579] | 2.15e-06 | 5.15e-05 | 0.000912 | 23/28 |
| published: A against SWD | 1.483 | [0.7681, 2.341] | 1.19e-05 | 0.000263 | 0.000912 | 23/28 |
| published: A against CWD | 1.178 | [0.4634, 2.057] | 7.58e-05 | 0.00152 | 0.00249 | 21/28 |
| published: B against AdaDecay | 1.431 | [0.6487, 2.332] | 0.000621 | 0.0106 | 0.0125 | 21/28 |
| published: B against AWD | 2.451 | [1.427, 3.592] | 8.84e-06 | 0.000203 | 0.000912 | 23/28 |
| published: B against SWD | 2.217 | [1.202, 3.37] | 3.44e-05 | 0.000722 | 0.0125 | 21/28 |
| published: B against CWD | 1.911 | [0.9154, 3.081] | 0.000149 | 0.00268 | 0.0125 | 21/28 |
| joint: A against AdaDecay | -0.16 | [-0.7061, 0.2454] | 0.685 | 1 | 1 | 14/28 |
| joint: A against AWD | -0.1377 | [-0.7817, 0.3743] | 0.73 | 1 | 0.851 | 13/28 |
| joint: A against SWD | -0.3479 | [-0.9112, 0.08098] | 0.195 | 1 | 0.572 | 12/28 |
| joint: A against CWD | 0.3891 | [-0.06653, 0.9152] | 0.135 | 1 | 0.851 | 13/28 |
| joint: B against AdaDecay | 0.31 | [-0.003675, 0.7545] | 0.0955 | 0.86 | 0.0872 | 19/28 |
| joint: B against AWD | 0.3322 | [-0.07485, 0.8186] | 0.175 | 1 | 0.572 | 12/28 |
| joint: B against SWD | 0.1221 | [-0.1878, 0.5589] | 0.722 | 1 | 0.851 | 15/28 |
| joint: B against CWD | 0.8591 | [0.1835, 1.734] | 0.0216 | 0.303 | 1 | 14/28 |
| target: A against AdaDecay | -0.7676 | [-1.204, -0.3921] | 9.04e-05 | 0.00172 | 0.000912 | 5/28 |
| target: A against AWD | -0.5584 | [-0.9803, -0.181] | 0.00704 | 0.113 | 0.00372 | 6/28 |
| target: A against SWD | -0.4557 | [-0.9091, -0.0362] | 0.0493 | 0.542 | 0.0125 | 7/28 |
| target: A against CWD | 0.03258 | [-0.6331, 0.7591] | 0.931 | 1 | 0.851 | 13/28 |
| target: B against AdaDecay | -0.04676 | [-0.2294, 0.128] | 0.626 | 1 | 0.851 | 13/28 |
| target: B against AWD | 0.1624 | [0.01516, 0.341] | 0.0517 | 0.542 | 0.185 | 18/28 |
| target: B against SWD | 0.2651 | [0.05666, 0.5022] | 0.025 | 0.325 | 0.248 | 17/28 |
| target: B against CWD | 0.7534 | [0.1937, 1.4] | 0.0164 | 0.246 | 0.345 | 17/28 |


## S2 which side moves

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| baselines: joint minus published, clean | 0.4144 | [0.06729, 0.8481] | 0.0301 | 0.301 | 0.0872 | 19/28 |
| baselines: joint minus published, noisy | 1.774 | [0.8298, 2.921] | 7e-06 | 0.000126 | 0.00018 | 24/28 |
| baselines: target minus published, clean | -0.8335 | [-1.452, -0.2258] | 0.0117 | 0.14 | 0.0357 | 8/28 |
| baselines: target minus published, noisy | 0.07819 | [-0.786, 0.9991] | 0.867 | 1 | 1 | 14/28 |
| A and B: joint minus published, clean | 1.173 | [0.3825, 2.135] | 0.00531 | 0.0691 | 0.000912 | 23/28 |
| A and B: joint minus published, noisy | 1.068 | [0.5305, 1.64] | 0.000543 | 0.00869 | 0.000912 | 23/28 |
| A and B: target minus published, clean | -0.4586 | [-0.9874, 0.1041] | 0.12 | 0.71 | 0.0357 | 8/28 |
| A and B: target minus published, noisy | -1.26 | [-1.992, -0.5525] | 0.0019 | 0.0285 | 0.000912 | 5/28 |
| interaction if only the baselines are tuned (joint) | 0.2764 | [-0.4401, 1.13] | 0.558 | 1 | 0.345 | 17/28 |
| interaction if only A and B are tuned (joint) | 1.53 | [0.5412, 2.744] | 0.00324 | 0.0453 | 0.00372 | 22/28 |
| interaction if only the baselines are tuned (target) | 0.7241 | [0.1453, 1.382] | 0.0269 | 0.296 | 0.0125 | 21/28 |
| interaction if only A and B are tuned (target) | 0.8348 | [0.1327, 1.596] | 0.0327 | 0.301 | 0.0872 | 19/28 |
| A and B minus baselines, published, clean | -0.8247 | [-1.682, -0.1049] | 0.0399 | 0.319 | 0.0872 | 9/28 |
| A and B minus baselines, published, noisy | 0.8111 | [-0.05442, 1.855] | 0.118 | 0.71 | 0.572 | 16/28 |
| A and B minus baselines, joint, clean | -0.06595 | [-0.273, 0.07279] | 0.726 | 1 | 0.701 | 15/28 |
| A and B minus baselines, joint, noisy | 0.1049 | [-0.148, 0.3563] | 0.439 | 1 | 0.185 | 18/28 |
| A and B minus baselines, target, clean | -0.4498 | [-0.734, -0.2153] | 4.97e-05 | 0.000845 | 0.0125 | 7/28 |
| A and B minus baselines, target, noisy | -0.5267 | [-1.033, -0.05858] | 0.0424 | 0.319 | 0.0125 | 7/28 |


## S3 baselines at the target

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| AdaDecay: target minus published, clean | -1.093 | [-1.597, -0.6333] | 2.3e-05 | 0.000321 | 2.74e-05 | 3/28 |
| AdaDecay: target minus published, noisy | -0.4223 | [-1.077, 0.3303] | 0.255 | 1 | 0.0872 | 9/28 |
| AdaDecay: target minus strength, clean | -1.695 | [-2.537, -0.9625] | 6.61e-06 | 0.000106 | 0.000912 | 5/28 |
| AdaDecay: target minus strength, noisy | -1.476 | [-2.202, -0.7867] | 0.000244 | 0.00244 | 0.00372 | 6/28 |
| AWD: target minus published, clean | -0.9206 | [-1.861, 0.005123] | 0.0661 | 0.331 | 0.122 | 9/28 |
| AWD: target minus published, noisy | 0.5606 | [-0.7719, 1.982] | 0.439 | 1 | 1 | 14/28 |
| AWD: target minus strength, clean | -1.364 | [-2.086, -0.7551] | 1.61e-05 | 0.000242 | 0.000311 | 4/28 |
| AWD: target minus strength, noisy | -1.592 | [-2.351, -0.8878] | 0.000162 | 0.00195 | 0.0125 | 7/28 |
| SWD: target minus published, clean | -0.9571 | [-1.747, -0.1883] | 0.0227 | 0.181 | 0.0357 | 8/28 |
| SWD: target minus published, noisy | 0.1872 | [-0.8885, 1.323] | 0.745 | 1 | 1 | 14/28 |
| SWD: target minus strength, clean | -1.163 | [-1.808, -0.5894] | 0.000214 | 0.00236 | 0.0125 | 7/28 |
| SWD: target minus strength, noisy | -1.744 | [-2.516, -1.027] | 3.55e-05 | 0.000461 | 0.00372 | 6/28 |
| CWD: target minus published, clean | -0.3633 | [-0.7113, 0.000331] | 0.0515 | 0.31 | 0.0192 | 7/28 |
| CWD: target minus published, noisy | -0.01271 | [-0.5744, 0.568] | 0.966 | 1 | 0.572 | 12/28 |
| CWD: target minus strength, clean | -0.6324 | [-1.029, -0.3022] | 0.000367 | 0.0033 | 0.0192 | 7/28 |
| CWD: target minus strength, noisy | -0.9023 | [-1.855, -0.1034] | 0.0442 | 0.31 | 0.345 | 11/28 |


## S4 A and B against constants

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A minus constant 1, clean | -0.06822 | [-0.503, 0.2809] | 0.808 | 1 | 0.701 | 15/28 |
| A minus constant 1, noisy | 0.5679 | [-0.02405, 1.263] | 0.105 | 0.42 | 0.572 | 16/28 |
| A minus constant 3, clean | 1.301 | [0.7064, 1.95] | 0.000113 | 0.000901 | 0.00018 | 24/28 |
| A minus constant 3, noisy | 1.189 | [0.2031, 2.137] | 0.0243 | 0.146 | 0.0872 | 19/28 |
| B minus constant 1, clean | -1.133 | [-2.061, -0.413] | 0.00147 | 0.0103 | 0.000912 | 5/28 |
| B minus constant 1, noisy | 0.2359 | [-0.5816, 1.21] | 0.625 | 1 | 0.851 | 15/28 |
| B minus constant 3, clean | 0.2355 | [-0.3648, 0.7788] | 0.445 | 1 | 0.0357 | 20/28 |
| B minus constant 3, noisy | 0.8573 | [0.1529, 1.549] | 0.0248 | 0.146 | 0.0357 | 20/28 |


## S5 spread of the seven rules

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| level 1 minus published, clean | -1.7 | [-2.46, -1.077] | 7.45e-09 | 2.98e-08 | 7.45e-09 | 0/28 |
| level 1 minus published, noisy | -1.854 | [-2.755, -1.054] | 1.51e-05 | 4.54e-05 | 2.74e-05 | 3/28 |
| level 3 minus published, clean | 0.3154 | [-0.6169, 1.432] | 0.572 | 0.733 | 0.851 | 13/28 |
| level 3 minus published, noisy | 0.7858 | [-0.6891, 2.441] | 0.366 | 0.733 | 0.345 | 17/28 |


## S6 loss: parts of the contrast

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A and B minus baselines, cross-entropy, clean | -0.8247 | [-1.682, -0.1049] | — | — | — | 9/28 |
| A and B minus baselines, GCE, clean | -0.8602 | [-1.473, -0.3101] | — | — | — | 9/28 |
| cross-entropy minus GCE, clean | 0.03547 | [-0.3537, 0.3468] | — | — | — | 18/28 |
| A and B minus baselines, cross-entropy, noisy | 0.8111 | [-0.05442, 1.855] | — | — | — | 16/28 |
| A and B minus baselines, GCE, noisy | -0.5598 | [-1.244, 0.07696] | — | — | — | 10/28 |
| cross-entropy minus GCE, noisy | 1.371 | [0.7433, 2.123] | — | — | — | 25/28 |
| noise loss without decay, cross-entropy | 3.937 | [2.784, 5.278] | — | — | — | 28/28 |
| noise loss without decay, GCE | 1.508 | [0.9135, 2.125] | — | — | — | 25/28 |
| calibration error, GCE minus cross-entropy: none, clean | 0.08074 | [0.05509, 0.1087] | — | — | — | 26/28 |
| calibration error, GCE minus cross-entropy: none, noisy | -0.003492 | [-0.04782, 0.04163] | — | — | — | 13/28 |
| calibration error, GCE minus cross-entropy: fixed, clean | 0.06615 | [0.04209, 0.09152] | — | — | — | 23/28 |
| calibration error, GCE minus cross-entropy: fixed, noisy | -0.05557 | [-0.09789, -0.01315] | — | — | — | 11/28 |
| calibration error, GCE minus cross-entropy: A, clean | 0.06193 | [0.03693, 0.0877] | — | — | — | 20/28 |
| calibration error, GCE minus cross-entropy: A, noisy | -0.05479 | [-0.09901, -0.009872] | — | — | — | 11/28 |
| calibration error, GCE minus cross-entropy: B, clean | 0.05048 | [0.02613, 0.07574] | — | — | — | 19/28 |
| calibration error, GCE minus cross-entropy: B, noisy | -0.07215 | [-0.1153, -0.02835] | — | — | — | 9/28 |
| calibration error, GCE minus cross-entropy: AdaDecay, clean | 0.06838 | [0.04454, 0.09369] | — | — | — | 23/28 |
| calibration error, GCE minus cross-entropy: AdaDecay, noisy | -0.05013 | [-0.09274, -0.007567] | — | — | — | 13/28 |
| calibration error, GCE minus cross-entropy: AWD, clean | 0.08113 | [0.05505, 0.1096] | — | — | — | 26/28 |
| calibration error, GCE minus cross-entropy: AWD, noisy | -0.003171 | [-0.04768, 0.04204] | — | — | — | 12/28 |
| calibration error, GCE minus cross-entropy: SWD, clean | 0.07623 | [0.05177, 0.1031] | — | — | — | 26/28 |
| calibration error, GCE minus cross-entropy: SWD, noisy | -0.01691 | [-0.06101, 0.02794] | — | — | — | 12/28 |
| calibration error, GCE minus cross-entropy: CWD, clean | 0.0765 | [0.05162, 0.1036] | — | — | — | 25/28 |
| calibration error, GCE minus cross-entropy: CWD, noisy | -0.03146 | [-0.07601, 0.01373] | — | — | — | 12/28 |

- interaction as a share of that loss, cross-entropy: {"ratio": 0.415448521007611, "interval": [0.28531325015826964, 0.5224734997200476]}
- interaction as a share of that loss, GCE: {"ratio": 0.19922828156721656, "interval": [0.08131865826668555, 0.2753367974527618]}
- wrong labels: {"none, cross-entropy": {"reproduced": 0.3368197855909257, "by_the_network_from_clean_labels": 0.08954634876053226, "excess": 0.2472734368303934, "data_sets": 28, "data_sets_left_out": 0}, "none, GCE": {"reproduced": 0.2375595770005335, "by_the_network_from_clean_labels": 0.10043128938842698, "excess": 0.13712828761210658, "data_sets": 28, "data_sets_left_out": 0}, "fixed, cross-entropy": {"reproduced": 0.25994342735604364, "by_the_network_from_clean_labels": 0.12011143466255225, "excess": 0.13983199269349142, "data_sets": 28, "data_sets_left_out": 0}, "fixed, GCE": {"reproduced": 0.19823488264252215, "by_the_network_from_clean_labels": 0.12355371559614273, "excess": 0.07468116704637942, "data_sets": 28, "data_sets_left_out": 0}, "A, cross-entropy": {"reproduced": 0.2298669159886151, "by_the_network_from_clean_labels": 0.11442842099387548, "excess": 0.11543849499473965, "data_sets": 28, "data_sets_left_out": 0}, "A, GCE": {"reproduced": 0.20038593868553614, "by_the_network_from_clean_labels": 0.11930039792875853, "excess": 0.08108554075677764, "data_sets": 28, "data_sets_left_out": 0}, "B, cross-entropy": {"reproduced": 0.20054802692075263, "by_the_network_from_clean_labels": 0.12932825394694983, "excess": 0.07121977297380282, "data_sets": 28, "data_sets_left_out": 0}, "B, GCE": {"reproduced": 0.18520537338772805, "by_the_network_from_clean_labels": 0.13313639014491224, "excess": 0.05206898324281585, "data_sets": 28, "data_sets_left_out": 0}, "AdaDecay, cross-entropy": {"reproduced": 0.2626154921878703, "by_the_network_from_clean_labels": 0.11845052504612368, "excess": 0.14416496714174656, "data_sets": 28, "data_sets_left_out": 0}, "AdaDecay, GCE": {"reproduced": 0.20051246996751612, "by_the_network_from_clean_labels": 0.12243383202874271, "excess": 0.07807863793877343, "data_sets": 28, "data_sets_left_out": 0}, "AWD, cross-entropy": {"reproduced": 0.3352033225117658, "by_the_network_from_clean_labels": 0.08932670193943483, "excess": 0.24587662057233103, "data_sets": 28, "data_sets_left_out": 0}, "AWD, GCE": {"reproduced": 0.23767697550811487, "by_the_network_from_clean_labels": 0.10036506449733093, "excess": 0.13731191101078394, "data_sets": 28, "data_sets_left_out": 0}, "SWD, cross-entropy": {"reproduced": 0.31770672233798924, "by_the_network_from_clean_labels": 0.09470715019147911, "excess": 0.22299957214651014, "data_sets": 28, "data_sets_left_out": 0}, "SWD, GCE": {"reproduced": 0.22681836317321308, "by_the_network_from_clean_labels": 0.10554117125149962, "excess": 0.12127719192171349, "data_sets": 28, "data_sets_left_out": 0}, "CWD, cross-entropy": {"reproduced": 0.28848464243232697, "by_the_network_from_clean_labels": 0.10826034450981638, "excess": 0.18022429792251063, "data_sets": 28, "data_sets_left_out": 0}, "CWD, GCE": {"reproduced": 0.21370379099546286, "by_the_network_from_clean_labels": 0.11398108134208775, "excess": 0.09972270965337517, "data_sets": 28, "data_sets_left_out": 0}}
- decay with GCE relative to cross-entropy, median of the runs: {"A, clean": 1.095477628102056, "A, noisy": 1.2438799961255729, "B, clean": 1.065307925118435, "B, noisy": 1.413590961870972}
- calibration error: {"none, cross-entropy, clean": 0.05805374331857621, "none, cross-entropy, noisy": 0.13242809254165036, "none, GCE, clean": 0.13879105801592864, "none, GCE, noisy": 0.12893648819301676, "fixed, cross-entropy, clean": 0.035415392887260984, "fixed, cross-entropy, noisy": 0.13618526629820343, "fixed, GCE, clean": 0.10156497693940178, "fixed, GCE, noisy": 0.08061322052992277, "A, cross-entropy, clean": 0.042511923788001386, "A, cross-entropy, noisy": 0.14051193793132366, "A, GCE, clean": 0.10444624283301004, "A, GCE, noisy": 0.08572030405144478, "B, cross-entropy, clean": 0.052723102577394154, "B, cross-entropy, noisy": 0.1562424199987736, "B, GCE, clean": 0.10320359047487647, "B, GCE, noisy": 0.08409092570065882, "AdaDecay, cross-entropy, clean": 0.035415223675143256, "AdaDecay, cross-entropy, noisy": 0.13431228052519695, "AdaDecay, GCE, clean": 0.10379896901744846, "AdaDecay, GCE, noisy": 0.08418534364967273, "AWD, cross-entropy, clean": 0.05780831179486983, "AWD, cross-entropy, noisy": 0.13279860408721716, "AWD, GCE, clean": 0.13893499069371731, "AWD, GCE, noisy": 0.12962726905367017, "SWD, cross-entropy, clean": 0.05124588231844844, "SWD, cross-entropy, noisy": 0.1321172211024713, "SWD, GCE, clean": 0.1274799691102214, "SWD, GCE, noisy": 0.1152033304943114, "CWD, cross-entropy, clean": 0.03981953521615342, "CWD, cross-entropy, noisy": 0.13226777953450594, "CWD, GCE, clean": 0.11631744400359, "CWD, GCE, noisy": 0.1008109673358572}

## S11a simple ramp

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A minus simple ramp, clean | 0.002914 | [-0.0429, 0.04692] | 1.06e-18 (equivalence, t) | — | — | 17/28 |
| A minus simple ramp, noisy | 0.1128 | [0.05659, 0.1699] | 1.51e-13 (equivalence, t) | — | — | 20/28 |
| B minus simple ramp, clean | 0.03208 | [-0.01086, 0.07311] | 8.58e-19 (equivalence, t) | — | — | 19/28 |
| B minus simple ramp, noisy | -0.01609 | [-0.08305, 0.05005] | 3.48e-14 (equivalence, t) | — | — | 13/28 |

- A minus simple ramp, clean: 90% t interval -0.0369 to 0.0427, within ±0.5: True
- A minus simple ramp, noisy: 90% t interval 0.0626 to 0.163, within ±0.5: True
- B minus simple ramp, clean: 90% t interval -0.00508 to 0.0692, within ±0.5: True
- B minus simple ramp, noisy: 90% t interval -0.075 to 0.0429, within ±0.5: True
- all_equivalent: true
- claim: "within the margin"
- sentence: "Mean accuracy stayed within 0.50 points of this ramp (A and B, clean and noisy training)."
- pairs: {"pairs": 1008, "real_matches": 1008, "substitutes": 0, "replaced_scores": 0, "without_a_match": 0}

## S11b other programs

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A minus path of another seed, clean | -0.01622 | [-0.05403, 0.02328] | 0.423 | 1 | 0.701 | 12/28 |
| A minus path of another seed, noisy | 0.04522 | [-0.009747, 0.1002] | 0.123 | 1 | 0.248 | 17/28 |
| A minus that path reversed, clean | -0.0003384 | [-0.1391, 0.1553] | 0.997 | 1 | 0.701 | 12/28 |
| A minus that path reversed, noisy | 0.4854 | [0.0705, 0.9934] | 0.0426 | 0.596 | 0.248 | 17/28 |
| A minus constant with the same total decay, clean | -0.008134 | [-0.09005, 0.079] | 0.857 | 1 | 0.248 | 10/28 |
| A minus constant with the same total decay, noisy | 0.1688 | [0.03084, 0.3296] | 0.0316 | 0.474 | 0.345 | 17/28 |
| A minus fixed ramp from other data sets, clean | 0.1515 | [-0.2712, 0.5424] | 0.491 | 1 | 0.248 | 17/28 |
| A minus fixed ramp from other data sets, noisy | 0.618 | [-0.01301, 1.306] | 0.0835 | 0.918 | 0.572 | 16/28 |
| B minus path of another seed, clean | 0.06587 | [0.02458, 0.1099] | 0.00505 | 0.0808 | 0.0192 | 20/28 |
| B minus path of another seed, noisy | -0.04072 | [-0.0998, 0.01361] | 0.186 | 1 | 1 | 14/28 |
| B minus that path reversed, clean | -0.3589 | [-0.683, -0.02126] | 0.0461 | 0.6 | 0.185 | 10/28 |
| B minus that path reversed, noisy | 0.2662 | [-0.233, 0.844] | 0.358 | 1 | 0.701 | 12/28 |
| B minus constant with the same total decay, clean | -0.04726 | [-0.1276, 0.0294] | 0.259 | 1 | 0.851 | 13/28 |
| B minus constant with the same total decay, noisy | 0.09844 | [-0.03712, 0.2382] | 0.179 | 1 | 0.572 | 16/28 |
| B minus fixed ramp from other data sets, clean | -0.04224 | [-0.7, 0.5102] | 0.902 | 1 | 0.0357 | 20/28 |
| B minus fixed ramp from other data sets, noisy | 0.6961 | [-0.02841, 1.414] | 0.0737 | 0.884 | 0.248 | 17/28 |


## S12 robust references

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive | Calibration error, clean test labels, clean training: this arm | the other arm | difference [95% interval] | noisy training: this arm | the other arm | difference [95% interval] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| searched GCE minus jointly searched constant, clean | -0.2836 | [-0.6811, 0.0926] | 0.174 | 0.57 | 0.442 | 11/28 | 0.1083 | 0.0341 | 0.07416 [0.05044, 0.09947] | 0.08844 | 0.1524 | -0.06398 [-0.1068, -0.02028] |
| searched GCE minus jointly searched constant, noisy | 0.5641 | [0.1549, 0.9811] | 0.0116 | 0.0581 | 0.0192 | 20/28 | 0.1083 | 0.0341 | 0.07416 [0.05044, 0.09947] | 0.08844 | 0.1524 | -0.06398 [-0.1068, -0.02028] |
| GCE with constant 1, no search minus jointly searched constant, clean | -1.045 | [-1.857, -0.3616] | 0.00462 | 0.0277 | 0.0872 | 9/28 | 0.1016 | 0.0341 | 0.06747 [0.04542, 0.09061] | 0.08061 | 0.1524 | -0.07181 [-0.1179, -0.027] |
| GCE with constant 1, no search minus jointly searched constant, noisy | -0.3343 | [-0.9719, 0.2483] | 0.312 | 0.623 | 0.851 | 13/28 | 0.1016 | 0.0341 | 0.06747 [0.04542, 0.09061] | 0.08061 | 0.1524 | -0.07181 [-0.1179, -0.027] |
| GCE with constant 3, no search minus jointly searched constant, clean | -2.338 | [-3.513, -1.309] | 2.86e-05 | 0.000229 | 0.000534 | 4/28 | 0.09003 | 0.0341 | 0.05594 [0.03826, 0.07457] | 0.0652 | 0.1524 | -0.08722 [-0.126, -0.05] |
| GCE with constant 3, no search minus jointly searched constant, noisy | -1.496 | [-2.396, -0.6457] | 0.00169 | 0.0118 | 0.122 | 9/28 | 0.09003 | 0.0341 | 0.05594 [0.03826, 0.07457] | 0.0652 | 0.1524 | -0.08722 [-0.126, -0.05] |
| early stopping minus jointly searched constant, clean | -0.1034 | [-0.2294, 0.03197] | 0.143 | 0.57 | 0.0872 | 9/28 | 0.03001 | 0.0341 | -0.004088 [-0.007751, -0.0006805] | 0.1334 | 0.1524 | -0.01899 [-0.03402, -0.006501] |
| early stopping minus jointly searched constant, noisy | -0.03448 | [-0.3543, 0.315] | 0.851 | 0.851 | 1 | 14/28 | 0.03001 | 0.0341 | -0.004088 [-0.007751, -0.0006805] | 0.1334 | 0.1524 | -0.01899 [-0.03402, -0.006501] |


## S13 peak-norm variant

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| variant minus B, acc, clean | 0.2369 | [0.0782, 0.4191] | 0.00725 | 0.029 | 0.00754 | 15/28 |
| variant minus B, acc, noisy | 0.1247 | [-0.09013, 0.3402] | 0.281 | 0.562 | 0.581 | 8/28 |
| variant minus B, ece, clean | -0.0003498 | [-0.002443, 0.001944] | 0.77 | 0.77 | 0.238 | 6/28 |
| variant minus B, ece, noisy | -0.002975 | [-0.006561, 0.001424] | 0.168 | 0.505 | 0.00342 | 1/28 |


## S14 constants

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| Twin constant minus jointly searched constant, clean | -0.7571 | [-1.306, -0.3286] | 0.000167 | 0.000837 | 0.00372 | 6/28 |
| Twin constant minus jointly searched constant, noisy | -2.729 | [-4.171, -1.433] | 6.9e-05 | 0.000414 | 0.00372 | 6/28 |
| Twin constant minus constant 1, clean | -0.09673 | [-0.7907, 0.6135] | 0.795 | 0.795 | 0.701 | 15/28 |
| Twin constant minus constant 1, noisy | -1.263 | [-2.291, -0.2335] | 0.0247 | 0.0494 | 0.248 | 10/28 |
| constant 1 minus jointly searched constant, clean | -0.6603 | [-1.208, -0.1711] | 0.0144 | 0.0433 | 0.0357 | 8/28 |
| constant 1 minus jointly searched constant, noisy | -1.466 | [-2.434, -0.6157] | 0.00186 | 0.00743 | 0.0125 | 7/28 |
| constant 3 minus jointly searched constant, clean | -2.029 | [-3.093, -1.101] | 4.6e-05 | 0.000368 | 0.000311 | 4/28 |
| constant 3 minus jointly searched constant, noisy | -2.087 | [-2.974, -1.229] | 5.26e-05 | 0.000368 | 0.000912 | 5/28 |


## S15 CPR

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| A minus CPR, joint search, clean | -0.1022 | [-0.2627, 0.04784] | 0.227 | 0.769 | 0.442 | 11/28 |
| A minus CPR, joint search, noisy | 0.05563 | [-0.6161, 0.7059] | 0.878 | 1 | 0.851 | 13/28 |
| A minus CPR, joint search, noisy minus clean | 0.1579 | [-0.4941, 0.8055] | 0.649 | 1 | 0.851 | 15/28 |
| B minus CPR, joint search, clean | -0.2486 | [-0.6466, 0.02225] | 0.154 | 0.769 | 0.169 | 9/28 |
| B minus CPR, joint search, noisy | 0.3792 | [-0.06854, 0.9335] | 0.172 | 0.769 | 0.701 | 12/28 |
| B minus CPR, joint search, noisy minus clean | 0.6278 | [0.04609, 1.321] | 0.0734 | 0.44 | 0.851 | 15/28 |


## S16 search without zero decay

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| interaction | 0.1698 | [-0.00831, 0.3781] | — | — | — | 17/28 |
| published minus this (P1) | 1.466 | [0.7153, 2.345] | — | — | — | 22/28 |
| accuracy of the searched rules: without zero minus with zero, clean | -0.005068 | [-0.05216, 0.042] | — | — | — | 12/28 |
| the same, noisy | 0.01684 | [-0.02335, 0.07138] | — | — | — | 10/28 |


## S17 reference without validation

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive | Calibration error, clean test labels, clean training: this arm | the other arm | difference [95% interval] | noisy training: this arm | the other arm | difference [95% interval] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| averaging helps: averaged minus last weights, noisy | 0.6305 | [0.3883, 0.8707] | 1.57e-05 (one-sided t) | — | — | 24/28 | 0.09684 | 0.1016 | -0.004727 [-0.007922, -0.001794] | 0.07278 | 0.08061 | -0.007832 [-0.01193, -0.004312] |
| the loss helps: GCE minus cross-entropy, constant 1, both averaged, noisy | 0.8319 | [0.2329, 1.588] | 0.0133 (one-sided t) | — | — | 22/28 | 0.09684 | 0.03288 | 0.06396 [0.03999, 0.08946] | 0.07278 | 0.1426 | -0.06978 [-0.1105, -0.0285] |
| not worse than the searched and averaged constant, clean | -1.24 | [-2.122, -0.5171] | 0.955 (one-sided t) | — | — | 5/28 | 0.09684 | 0.02877 | 0.06807 [0.04485, 0.09238] | 0.07278 | 0.1522 | -0.07942 [-0.1212, -0.0377] |
| not worse than the searched and averaged constant, noisy | -0.6669 | [-1.254, -0.144] | 0.717 (one-sided t) | — | — | 11/28 | 0.09684 | 0.02877 | 0.06807 [0.04485, 0.09238] | 0.07278 | 0.1522 | -0.07942 [-0.1212, -0.0377] |
| reference minus searched constant (last weights), clean | -0.7351 | [-1.589, -0.034] | 0.0848 | — | 0.345 | 11/28 | 0.09684 | 0.0341 | 0.06274 [0.04171, 0.08481] | 0.07278 | 0.1524 | -0.07964 [-0.1238, -0.0367] |
| reference minus searched constant (last weights), noisy | 0.2962 | [-0.2418, 0.8145] | 0.292 | — | 0.185 | 18/28 | 0.09684 | 0.0341 | 0.06274 [0.04171, 0.08481] | 0.07278 | 0.1524 | -0.07964 [-0.1238, -0.0367] |
| reference minus A (last weights), clean | -0.006587 | [-0.4498, 0.3629] | 0.977 | — | 0.845 | 14/28 | 0.09684 | 0.04251 | 0.05433 [0.02931, 0.0803] | 0.07278 | 0.1405 | -0.06773 [-0.1106, -0.02454] |
| reference minus A (last weights), noisy | 1.194 | [0.7404, 1.639] | 2.26e-05 | — | 0.000912 | 23/28 | 0.09684 | 0.04251 | 0.05433 [0.02931, 0.0803] | 0.07278 | 0.1405 | -0.06773 [-0.1106, -0.02454] |
| reference minus B (last weights), clean | 1.059 | [0.5539, 1.643] | 4.04e-05 | — | 4.92e-05 | 24/28 | 0.09684 | 0.05272 | 0.04412 [0.01272, 0.07541] | 0.07278 | 0.1562 | -0.08346 [-0.1319, -0.03525] |
| reference minus B (last weights), noisy | 1.526 | [1.114, 1.976] | 5.96e-08 | — | 2.16e-07 | 27/28 | 0.09684 | 0.05272 | 0.04412 [0.01272, 0.07541] | 0.07278 | 0.1562 | -0.08346 [-0.1319, -0.03525] |
| averaged minus last weights: no decay, clean | 0.3772 | [0.2087, 0.5495] | — | — | — | 23/28 | | | | | | |
| averaged minus last weights: no decay, noisy | 0.9459 | [0.7019, 1.2] | — | — | — | 27/28 | | | | | | |
| averaged minus last weights: constant 1, clean | 0.444 | [0.2849, 0.6116] | — | — | — | 23/28 | | | | | | |
| averaged minus last weights: constant 1, noisy | 0.9304 | [0.6937, 1.166] | — | — | — | 26/28 | | | | | | |
| averaged minus last weights: A, clean | 0.5035 | [0.3758, 0.6404] | — | — | — | 26/28 | | | | | | |
| averaged minus last weights: A, noisy | 1.017 | [0.8328, 1.203] | — | — | — | 28/28 | | | | | | |
| averaged minus last weights: B, clean | 0.468 | [0.3111, 0.6239] | — | — | — | 26/28 | | | | | | |
| averaged minus last weights: B, noisy | 0.9813 | [0.7915, 1.169] | — | — | — | 28/28 | | | | | | |
| averaged minus last weights: searched constant, clean | 0.3647 | [0.2158, 0.5378] | — | — | — | 25/28 | | | | | | |
| averaged minus last weights: searched constant, noisy | 0.8463 | [0.637, 1.07] | — | — | — | 27/28 | | | | | | |
| calibration error, reference minus constant 1 (last weights), clean | 0.06142 | [0.03862, 0.08629] | — | — | — | 23/28 | | | | | | |
| calibration error, reference minus constant 1 (last weights), noisy | -0.0634 | [-0.1036, -0.02336] | — | — | — | 10/28 | | | | | | |
| calibration error, reference minus searched constant (last weights), clean | 0.06274 | [0.04171, 0.08481] | — | — | — | 25/28 | | | | | | |
| calibration error, reference minus searched constant (last weights), noisy | -0.07964 | [-0.1238, -0.0367] | — | — | — | 9/28 | | | | | | |
| calibration error, reference minus searched and averaged constant, clean | 0.06807 | [0.04485, 0.09238] | — | — | — | 24/28 | | | | | | |
| calibration error, reference minus searched and averaged constant, noisy | -0.07942 | [-0.1212, -0.0377] | — | — | — | 8/28 | | | | | | |

- averaging helps: averaged minus last weights, noisy: 90% t interval 0.415 to 0.846, condition met: True
- the loss helps: GCE minus cross-entropy, constant 1, both averaged, noisy: 90% t interval 0.228 to 1.44, condition met: True
- not worse than the searched and averaged constant, clean: 90% t interval -1.96 to -0.521, condition met: False
- not worse than the searched and averaged constant, noisy: 90% t interval -1.16 to -0.177, condition met: False
- all_four_conditions_met: false
- calibration error: {"reference, clean": 0.09683833509092529, "reference, noisy": 0.07278117116596035, "constant 1 (last weights), clean": 0.035415392887260984, "constant 1 (last weights), noisy": 0.13618526629820343, "searched constant (last weights), clean": 0.03409950249709964, "searched constant (last weights), noisy": 0.152423336148963, "searched and averaged constant, clean": 0.028769441197745806, "searched and averaged constant, noisy": 0.15219764240487618}

## S20 error of the target decay

| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |
|---|---:|---:|---:|---:|---:|---:|
| level 1 | -0.274 | [-0.82, 0.2985] | 0.363 | — | 0.572 | 12/28 |
| level 3 | -0.4064 | [-1.056, 0.2118] | 0.226 | — | 0.345 | 11/28 |


## How close the runs came to the target

| Condition and level | All four baselines hit | All six rules hit |
|---|---:|---:|
| clean, level 1 | 100.0% | 97.2% |
| clean, level 3 | 100.0% | 94.4% |
| noisy, level 1 | 100.0% | 92.5% |
| noisy, level 3 | 97.6% | 92.1% |
| class-dependent, level 1 | 100.0% | 96.4% |
| class-dependent, level 3 | 100.0% | 96.0% |
| 10% symmetric, level 1 | 100.0% | 98.4% |
| 10% symmetric, level 3 | 100.0% | 93.3% |
| 40% symmetric, level 1 | 100.0% | 89.3% |
| 40% symmetric, level 3 | 93.7% | 77.4% |

| Condition and level | Rule | Hits | More than 25% off | Without a usable run | Largest deviation | Mean trials | Mean known runs | States | Hits with the strength of seed 0 | Accuracy then, minus tuned |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| clean, level 1 | A | 97.2% | 0.0% | 0 | 22% | 3.07 | 4.07 | reached 236, trial limit 16 | 67.3% | -0.06 |
| clean, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.85 | 2.85 | reached 252 | 69.0% | 0.01 |
| clean, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 4% | 1.00 | 2.00 | reached 252 | 100.0% | -0.00 |
| clean, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 2.32 | 3.32 | reached 252 | 78.6% | -0.04 |
| clean, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.66 | 2.66 | reached 252 | 90.5% | -0.01 |
| clean, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.37 | 2.37 | reached 252 | 94.6% | -0.01 |
| clean, level 3 | A | 96.0% | 0.8% | 0 | 29% | 3.21 | 7.28 | reached 236, trial limit 16 | 48.2% | -0.38 |
| clean, level 3 | B | 96.4% | 3.2% | 0 | 44% | 1.93 | 4.78 | reached 241, strength limit 8, trial limit 3 | 65.5% | 0.02 |
| clean, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.10 | 3.10 | reached 252 | 100.0% | -0.00 |
| clean, level 3 | AWD | 100.0% | 0.0% | 0 | 5% | 1.48 | 4.81 | reached 252 | 82.7% | 0.00 |
| clean, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.53 | 4.19 | reached 252 | 91.7% | 0.01 |
| clean, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.38 | 3.75 | reached 252 | 86.3% | -0.02 |
| noisy, level 1 | A | 92.5% | 2.0% | 0 | 32% | 3.94 | 4.94 | reached 217, trial limit 35 | 53.0% | -0.09 |
| noisy, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.71 | 2.71 | reached 252 | 66.1% | 0.05 |
| noisy, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 4% | 1.00 | 2.00 | reached 252 | 100.0% | 0.00 |
| noisy, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 2.11 | 3.11 | reached 252 | 91.1% | 0.03 |
| noisy, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.72 | 2.72 | reached 252 | 92.9% | 0.03 |
| noisy, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.19 | 2.19 | reached 252 | 97.0% | -0.02 |
| noisy, level 3 | A | 94.4% | 1.6% | 0 | 53% | 3.53 | 8.47 | reached 228, trial limit 24 | 42.9% | -0.12 |
| noisy, level 3 | B | 96.4% | 3.6% | 0 | 60% | 1.65 | 4.36 | reached 242, strength limit 10 | 52.4% | 0.03 |
| noisy, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.09 | 3.09 | reached 252 | 100.0% | -0.01 |
| noisy, level 3 | AWD | 97.6% | 1.6% | 0 | 38% | 1.52 | 4.62 | reached 246, trial limit 6 | 91.1% | 0.06 |
| noisy, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.43 | 4.15 | reached 252 | 95.8% | -0.04 |
| noisy, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.39 | 3.58 | reached 252 | 95.8% | 0.03 |
| class-dependent, level 1 | A | 96.4% | 0.0% | 0 | 19% | 3.68 | 4.68 | reached 228, trial limit 24 | 61.9% | 0.43 |
| class-dependent, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.65 | 2.65 | reached 252 | 67.3% | -0.07 |
| class-dependent, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.01 | 2.01 | reached 252 | 100.0% | 0.01 |
| class-dependent, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 2.13 | 3.13 | reached 252 | 88.7% | -0.03 |
| class-dependent, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.83 | 2.83 | reached 252 | 92.9% | 0.03 |
| class-dependent, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.25 | 2.25 | reached 252 | 95.8% | -0.03 |
| class-dependent, level 3 | A | 96.4% | 0.8% | 0 | 52% | 3.33 | 8.01 | reached 229, trial limit 23 | 46.4% | -0.52 |
| class-dependent, level 3 | B | 99.6% | 0.0% | 0 | 14% | 1.68 | 4.33 | reached 250, strength limit 2 | 64.9% | -0.04 |
| class-dependent, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.14 | 3.15 | reached 252 | 99.4% | -0.03 |
| class-dependent, level 3 | AWD | 100.0% | 0.0% | 0 | 5% | 1.38 | 4.51 | reached 252 | 92.9% | -0.03 |
| class-dependent, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.41 | 4.25 | reached 252 | 93.5% | -0.02 |
| class-dependent, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.35 | 3.60 | reached 252 | 92.9% | -0.06 |
| 10% symmetric, level 1 | A | 98.4% | 0.4% | 0 | 29% | 3.63 | 4.63 | reached 233, trial limit 19 | 60.7% | -0.03 |
| 10% symmetric, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.55 | 2.55 | reached 252 | 67.9% | -0.02 |
| 10% symmetric, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 4% | 1.00 | 2.00 | reached 252 | 100.0% | 0.00 |
| 10% symmetric, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 2.10 | 3.10 | reached 252 | 91.1% | 0.02 |
| 10% symmetric, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.64 | 2.64 | reached 252 | 92.9% | -0.03 |
| 10% symmetric, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.29 | 2.29 | reached 252 | 97.0% | -0.01 |
| 10% symmetric, level 3 | A | 95.6% | 0.4% | 0 | 31% | 3.02 | 7.64 | reached 232, trial limit 20 | 50.0% | -0.16 |
| 10% symmetric, level 3 | B | 96.4% | 2.4% | 0 | 63% | 1.52 | 4.08 | reached 243, strength limit 9 | 66.1% | 0.01 |
| 10% symmetric, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.10 | 3.10 | reached 252 | 100.0% | 0.00 |
| 10% symmetric, level 3 | AWD | 100.0% | 0.0% | 0 | 9% | 1.42 | 4.52 | reached 250, trial limit 2 | 92.9% | 0.04 |
| 10% symmetric, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.43 | 4.07 | reached 252 | 92.3% | -0.05 |
| 10% symmetric, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.47 | 3.75 | reached 252 | 91.7% | 0.05 |
| 40% symmetric, level 1 | A | 89.3% | 2.0% | 0 | 45% | 4.50 | 5.50 | reached 191, trial limit 61 | 50.0% | -1.36 |
| 40% symmetric, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.96 | 2.96 | reached 252 | 60.7% | -0.04 |
| 40% symmetric, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.00 | 2.00 | reached 252 | 100.0% | -0.00 |
| 40% symmetric, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 2.35 | 3.35 | reached 251, trial limit 1 | 87.5% | -0.04 |
| 40% symmetric, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.87 | 2.87 | reached 252 | 93.5% | 0.02 |
| 40% symmetric, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.17 | 2.17 | reached 252 | 98.8% | 0.02 |
| 40% symmetric, level 3 | A | 84.1% | 3.2% | 0 | 40% | 4.65 | 10.15 | reached 182, trial limit 70 | 35.1% | 0.59 |
| 40% symmetric, level 3 | B | 86.5% | 9.9% | 0 | 67% | 1.66 | 4.62 | reached 211, strength limit 41 | 51.8% | -0.17 |
| 40% symmetric, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.13 | 3.13 | reached 252 | 99.4% | -0.04 |
| 40% symmetric, level 3 | AWD | 93.7% | 5.2% | 0 | 57% | 1.87 | 5.23 | reached 236, trial limit 16 | 84.5% | -0.23 |
| 40% symmetric, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.46 | 4.34 | reached 252 | 92.3% | -0.12 |
| 40% symmetric, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.38 | 3.56 | reached 252 | 95.2% | -0.05 |

Setting lr001

| Condition and level | Rule | Hits | More than 25% off | Without a usable run | Largest deviation | Mean trials | Mean known runs | States | Hits with the strength of seed 0 | Accuracy then, minus tuned |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| clean, level 1 | A | 99.2% | 0.0% | 0 | 21% | 3.07 | 4.07 | reached 243, trial limit 9 | — | — |
| clean, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.67 | 2.67 | reached 252 | — | — |
| clean, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 3% | 1.00 | 2.00 | reached 252 | — | — |
| clean, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 1.98 | 2.98 | reached 252 | — | — |
| clean, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.58 | 2.58 | reached 252 | — | — |
| clean, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.27 | 2.27 | reached 252 | — | — |
| clean, level 3 | A | 99.6% | 0.4% | 0 | 38% | 2.79 | 6.86 | reached 247, trial limit 5 | — | — |
| clean, level 3 | B | 99.2% | 0.4% | 0 | 29% | 1.44 | 4.11 | reached 249, strength limit 3 | — | — |
| clean, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.00 | 3.00 | reached 252 | — | — |
| clean, level 3 | AWD | 100.0% | 0.0% | 0 | 5% | 1.54 | 4.52 | reached 252 | — | — |
| clean, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.42 | 4.00 | reached 252 | — | — |
| clean, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.37 | 3.64 | reached 252 | — | — |
| noisy, level 1 | A | 98.0% | 0.0% | 0 | 17% | 3.54 | 4.54 | reached 230, trial limit 22 | — | — |
| noisy, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.40 | 2.40 | reached 252 | — | — |
| noisy, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 4% | 1.00 | 2.00 | reached 252 | — | — |
| noisy, level 1 | AWD | 100.0% | 0.0% | 0 | 5% | 2.03 | 3.03 | reached 252 | — | — |
| noisy, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.66 | 2.66 | reached 252 | — | — |
| noisy, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.20 | 2.20 | reached 252 | — | — |
| noisy, level 3 | A | 96.4% | 0.4% | 0 | 31% | 3.56 | 8.10 | reached 226, trial limit 26 | — | — |
| noisy, level 3 | B | 97.2% | 0.4% | 0 | 41% | 1.50 | 3.90 | reached 244, strength limit 8 | — | — |
| noisy, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.02 | 3.02 | reached 252 | — | — |
| noisy, level 3 | AWD | 100.0% | 0.0% | 0 | 5% | 1.50 | 4.52 | reached 252 | — | — |
| noisy, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.43 | 4.09 | reached 252 | — | — |
| noisy, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.31 | 3.52 | reached 252 | — | — |

Setting wide

| Condition and level | Rule | Hits | More than 25% off | Without a usable run | Largest deviation | Mean trials | Mean known runs | States | Hits with the strength of seed 0 | Accuracy then, minus tuned |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| clean, level 1 | A | 95.6% | 0.8% | 0 | 28% | 4.05 | 5.05 | reached 221, trial limit 31 | — | — |
| clean, level 1 | B | 100.0% | 0.0% | 0 | 7% | 2.16 | 3.16 | reached 251, trial limit 1 | — | — |
| clean, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 4% | 1.00 | 2.00 | reached 252 | — | — |
| clean, level 1 | AWD | 96.4% | 3.6% | 0 | 74% | 2.57 | 3.57 | reached 243, strength limit 9 | — | — |
| clean, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.51 | 2.51 | reached 252 | — | — |
| clean, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.17 | 2.17 | reached 252 | — | — |
| clean, level 3 | A | 97.6% | 0.4% | 0 | 48% | 2.88 | 7.93 | reached 241, trial limit 11 | — | — |
| clean, level 3 | B | 96.8% | 2.4% | 0 | 44% | 2.08 | 5.25 | reached 242, strength limit 7, trial limit 3 | — | — |
| clean, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.09 | 3.09 | reached 252 | — | — |
| clean, level 3 | AWD | 92.9% | 7.1% | 0 | 91% | 1.36 | 4.93 | reached 234, strength limit 18 | — | — |
| clean, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.43 | 3.94 | reached 252 | — | — |
| clean, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.25 | 3.42 | reached 252 | — | — |
| noisy, level 1 | A | 93.7% | 0.8% | 0 | 36% | 4.20 | 5.20 | reached 217, trial limit 35 | — | — |
| noisy, level 1 | B | 100.0% | 0.0% | 0 | 5% | 1.69 | 2.69 | reached 252 | — | — |
| noisy, level 1 | AdaDecay | 100.0% | 0.0% | 0 | 4% | 1.01 | 2.01 | reached 252 | — | — |
| noisy, level 1 | AWD | 100.0% | 0.0% | 0 | 9% | 2.46 | 3.46 | reached 251, trial limit 1 | — | — |
| noisy, level 1 | SWD | 100.0% | 0.0% | 0 | 5% | 1.47 | 2.47 | reached 252 | — | — |
| noisy, level 1 | CWD | 100.0% | 0.0% | 0 | 5% | 1.06 | 2.06 | reached 252 | — | — |
| noisy, level 3 | A | 92.1% | 1.2% | 0 | 32% | 3.78 | 8.98 | reached 218, trial limit 34 | — | — |
| noisy, level 3 | B | 97.2% | 2.4% | 0 | 43% | 1.81 | 4.50 | reached 243, strength limit 9 | — | — |
| noisy, level 3 | AdaDecay | 100.0% | 0.0% | 0 | 5% | 1.10 | 3.10 | reached 252 | — | — |
| noisy, level 3 | AWD | 96.8% | 1.6% | 0 | 30% | 1.62 | 5.08 | reached 244, trial limit 8 | — | — |
| noisy, level 3 | SWD | 100.0% | 0.0% | 0 | 5% | 1.39 | 3.86 | reached 252 | — | — |
| noisy, level 3 | CWD | 100.0% | 0.0% | 0 | 5% | 1.18 | 3.24 | reached 252 | — | — |

## Selections

| Condition | Path and rule | Selections | Ties | Zero decay | Strength at low end | at high end | Rate at low end | at high end | Clean labels choose another |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | joint A | 84 | 19 | 24 | 24 | 0 | 31 | 32 | 0 |
| clean | joint AWD | 84 | 21 | 24 | 24 | 2 | 28 | 31 | 0 |
| clean | joint AdaDecay | 84 | 23 | 36 | 36 | 0 | 30 | 23 | 0 |
| clean | joint B | 84 | 16 | 27 | 27 | 2 | 28 | 32 | 0 |
| clean | joint CPR | 84 | 24 | 19 | 19 | 6 | 27 | 39 | 0 |
| clean | joint CWD | 84 | 24 | 17 | 17 | 3 | 24 | 35 | 0 |
| clean | joint GCE | 84 | 19 | 28 | 28 | 0 | 27 | 33 | 0 |
| clean | joint SWD | 84 | 18 | 21 | 21 | 0 | 24 | 32 | 0 |
| clean | joint fixed | 84 | 22 | 22 | 22 | 0 | 29 | 28 | 0 |
| clean | positive A | 84 | 16 | 0 | 40 | 0 | 31 | 32 | 0 |
| clean | positive AWD | 84 | 17 | 0 | 34 | 2 | 30 | 32 | 0 |
| clean | positive AdaDecay | 84 | 19 | 0 | 54 | 0 | 31 | 20 | 0 |
| clean | positive B | 84 | 9 | 0 | 49 | 2 | 26 | 30 | 0 |
| clean | positive CPR | 84 | 22 | 0 | 26 | 6 | 28 | 37 | 0 |
| clean | positive CWD | 84 | 24 | 0 | 27 | 3 | 26 | 32 | 0 |
| clean | positive SWD | 84 | 21 | 0 | 34 | 0 | 23 | 29 | 0 |
| clean | positive fixed | 84 | 22 | 0 | 33 | 0 | 29 | 27 | 0 |
| clean | rate A | 84 | 7 | 0 | 0 | 0 | 32 | 24 | 0 |
| clean | rate AWD | 84 | 12 | 0 | 0 | 0 | 42 | 24 | 0 |
| clean | rate AdaDecay | 84 | 12 | 0 | 0 | 0 | 49 | 15 | 0 |
| clean | rate B | 84 | 5 | 0 | 0 | 0 | 29 | 34 | 0 |
| clean | rate CWD | 84 | 11 | 0 | 0 | 0 | 38 | 19 | 0 |
| clean | rate SWD | 84 | 11 | 0 | 0 | 0 | 30 | 23 | 0 |
| clean | rate fixed | 84 | 9 | 0 | 0 | 0 | 47 | 20 | 0 |
| clean | strength A | 84 | 16 | 28 | 28 | 0 | 0 | 0 | 0 |
| clean | strength AWD | 84 | 16 | 23 | 23 | 0 | 0 | 0 | 0 |
| clean | strength AdaDecay | 84 | 13 | 27 | 27 | 0 | 0 | 0 | 0 |
| clean | strength B | 84 | 10 | 25 | 25 | 1 | 0 | 0 | 0 |
| clean | strength CPR | 84 | 27 | 21 | 21 | 5 | 0 | 0 | 0 |
| clean | strength CWD | 84 | 15 | 16 | 16 | 1 | 0 | 0 | 0 |
| clean | strength SWD | 84 | 18 | 20 | 20 | 0 | 0 | 0 | 0 |
| clean | strength fixed | 84 | 24 | 20 | 20 | 0 | 0 | 0 | 0 |
| noisy | joint A | 84 | 16 | 13 | 13 | 2 | 34 | 24 | 42 |
| noisy | joint AWD | 84 | 23 | 18 | 18 | 2 | 43 | 19 | 44 |
| noisy | joint AdaDecay | 84 | 16 | 16 | 16 | 2 | 41 | 19 | 39 |
| noisy | joint B | 84 | 13 | 16 | 16 | 1 | 35 | 24 | 34 |
| noisy | joint CPR | 84 | 20 | 7 | 7 | 8 | 21 | 29 | 53 |
| noisy | joint CWD | 84 | 11 | 11 | 11 | 11 | 30 | 17 | 38 |
| noisy | joint GCE | 84 | 21 | 17 | 17 | 0 | 37 | 22 | 37 |
| noisy | joint SWD | 84 | 20 | 14 | 14 | 0 | 29 | 26 | 38 |
| noisy | joint fixed | 84 | 15 | 10 | 10 | 3 | 38 | 22 | 34 |
| noisy | positive A | 84 | 16 | 0 | 21 | 2 | 33 | 24 | 39 |
| noisy | positive AWD | 84 | 23 | 0 | 20 | 2 | 43 | 19 | 44 |
| noisy | positive AdaDecay | 84 | 18 | 0 | 29 | 2 | 43 | 16 | 36 |
| noisy | positive B | 84 | 16 | 0 | 20 | 1 | 36 | 23 | 32 |
| noisy | positive CPR | 84 | 18 | 0 | 19 | 8 | 21 | 30 | 50 |
| noisy | positive CWD | 84 | 10 | 0 | 16 | 11 | 31 | 17 | 38 |
| noisy | positive SWD | 84 | 22 | 0 | 23 | 0 | 30 | 24 | 40 |
| noisy | positive fixed | 84 | 14 | 0 | 18 | 3 | 40 | 22 | 32 |
| noisy | rate A | 84 | 6 | 0 | 0 | 0 | 28 | 33 | 18 |
| noisy | rate AWD | 84 | 7 | 0 | 0 | 0 | 42 | 16 | 16 |
| noisy | rate AdaDecay | 84 | 7 | 0 | 0 | 0 | 41 | 14 | 11 |
| noisy | rate B | 84 | 7 | 0 | 0 | 0 | 34 | 21 | 18 |
| noisy | rate CWD | 84 | 12 | 0 | 0 | 0 | 37 | 22 | 17 |
| noisy | rate SWD | 84 | 9 | 0 | 0 | 0 | 33 | 25 | 18 |
| noisy | rate fixed | 84 | 3 | 0 | 0 | 0 | 41 | 19 | 10 |
| noisy | strength A | 84 | 8 | 10 | 10 | 1 | 0 | 0 | 24 |
| noisy | strength AWD | 84 | 13 | 16 | 16 | 3 | 0 | 0 | 21 |
| noisy | strength AdaDecay | 84 | 13 | 13 | 13 | 1 | 0 | 0 | 30 |
| noisy | strength B | 84 | 9 | 12 | 12 | 1 | 0 | 0 | 35 |
| noisy | strength CPR | 84 | 16 | 10 | 10 | 14 | 0 | 0 | 33 |
| noisy | strength CWD | 84 | 9 | 9 | 9 | 8 | 0 | 0 | 25 |
| noisy | strength SWD | 84 | 11 | 10 | 10 | 0 | 0 | 0 | 29 |
| noisy | strength fixed | 84 | 16 | 14 | 14 | 1 | 0 | 0 | 28 |
| class-dependent | joint A | 84 | 16 | 16 | 16 | 0 | 25 | 28 | 56 |
| class-dependent | joint AWD | 84 | 14 | 13 | 13 | 1 | 33 | 19 | 61 |
| class-dependent | joint AdaDecay | 84 | 14 | 21 | 21 | 0 | 35 | 20 | 54 |
| class-dependent | joint B | 84 | 17 | 14 | 14 | 1 | 32 | 24 | 58 |
| class-dependent | joint CPR | 84 | 20 | 10 | 10 | 8 | 24 | 30 | 64 |
| class-dependent | joint CWD | 84 | 16 | 12 | 12 | 5 | 22 | 27 | 57 |
| class-dependent | joint SWD | 84 | 18 | 19 | 19 | 0 | 26 | 28 | 56 |
| class-dependent | joint fixed | 84 | 20 | 12 | 12 | 0 | 34 | 24 | 58 |
| class-dependent | rate A | 84 | 7 | 0 | 0 | 0 | 26 | 28 | 32 |
| class-dependent | rate AWD | 84 | 5 | 0 | 0 | 0 | 40 | 20 | 23 |
| class-dependent | rate AdaDecay | 84 | 3 | 0 | 0 | 0 | 39 | 24 | 34 |
| class-dependent | rate B | 84 | 8 | 0 | 0 | 0 | 35 | 26 | 36 |
| class-dependent | rate CWD | 84 | 3 | 0 | 0 | 0 | 33 | 23 | 24 |
| class-dependent | rate SWD | 84 | 5 | 0 | 0 | 0 | 35 | 28 | 33 |
| class-dependent | rate fixed | 84 | 7 | 0 | 0 | 0 | 42 | 18 | 25 |
| class-dependent | strength A | 84 | 16 | 17 | 17 | 0 | 0 | 0 | 36 |
| class-dependent | strength AWD | 84 | 9 | 13 | 13 | 4 | 0 | 0 | 45 |
| class-dependent | strength AdaDecay | 84 | 13 | 18 | 18 | 1 | 0 | 0 | 41 |
| class-dependent | strength B | 84 | 13 | 17 | 17 | 2 | 0 | 0 | 43 |
| class-dependent | strength CPR | 84 | 18 | 11 | 11 | 9 | 0 | 0 | 53 |
| class-dependent | strength CWD | 84 | 17 | 14 | 14 | 8 | 0 | 0 | 42 |
| class-dependent | strength SWD | 84 | 14 | 15 | 15 | 0 | 0 | 0 | 38 |
| class-dependent | strength fixed | 84 | 18 | 12 | 12 | 0 | 0 | 0 | 45 |
| 10% symmetric | joint A | 84 | 22 | 23 | 23 | 0 | 33 | 16 | 26 |
| 10% symmetric | joint AWD | 84 | 20 | 14 | 14 | 3 | 34 | 17 | 33 |
| 10% symmetric | joint AdaDecay | 84 | 10 | 27 | 27 | 0 | 34 | 18 | 34 |
| 10% symmetric | joint B | 84 | 17 | 23 | 23 | 1 | 30 | 20 | 29 |
| 10% symmetric | joint CPR | 84 | 26 | 14 | 14 | 10 | 25 | 31 | 39 |
| 10% symmetric | joint CWD | 84 | 10 | 13 | 13 | 6 | 27 | 29 | 32 |
| 10% symmetric | joint SWD | 84 | 19 | 15 | 15 | 0 | 32 | 23 | 33 |
| 10% symmetric | joint fixed | 84 | 15 | 12 | 12 | 2 | 32 | 22 | 28 |
| 10% symmetric | rate A | 84 | 6 | 0 | 0 | 0 | 33 | 18 | 16 |
| 10% symmetric | rate AWD | 84 | 7 | 0 | 0 | 0 | 41 | 17 | 15 |
| 10% symmetric | rate AdaDecay | 84 | 5 | 0 | 0 | 0 | 42 | 13 | 8 |
| 10% symmetric | rate B | 84 | 4 | 0 | 0 | 0 | 33 | 24 | 10 |
| 10% symmetric | rate CWD | 84 | 4 | 0 | 0 | 0 | 31 | 24 | 23 |
| 10% symmetric | rate SWD | 84 | 4 | 0 | 0 | 0 | 39 | 17 | 17 |
| 10% symmetric | rate fixed | 84 | 6 | 0 | 0 | 0 | 39 | 15 | 13 |
| 10% symmetric | strength A | 84 | 17 | 19 | 19 | 0 | 0 | 0 | 18 |
| 10% symmetric | strength AWD | 84 | 14 | 14 | 14 | 2 | 0 | 0 | 18 |
| 10% symmetric | strength AdaDecay | 84 | 12 | 25 | 25 | 0 | 0 | 0 | 18 |
| 10% symmetric | strength B | 84 | 16 | 21 | 21 | 0 | 0 | 0 | 24 |
| 10% symmetric | strength CPR | 84 | 20 | 14 | 14 | 7 | 0 | 0 | 24 |
| 10% symmetric | strength CWD | 84 | 15 | 15 | 15 | 7 | 0 | 0 | 34 |
| 10% symmetric | strength SWD | 84 | 12 | 14 | 14 | 0 | 0 | 0 | 15 |
| 10% symmetric | strength fixed | 84 | 16 | 15 | 15 | 0 | 0 | 0 | 17 |
| 40% symmetric | joint A | 84 | 12 | 8 | 8 | 1 | 32 | 27 | 53 |
| 40% symmetric | joint AWD | 84 | 18 | 8 | 8 | 0 | 38 | 21 | 59 |
| 40% symmetric | joint AdaDecay | 84 | 9 | 12 | 12 | 1 | 42 | 16 | 61 |
| 40% symmetric | joint B | 84 | 15 | 7 | 7 | 12 | 28 | 24 | 63 |
| 40% symmetric | joint CPR | 84 | 18 | 7 | 7 | 13 | 18 | 40 | 63 |
| 40% symmetric | joint CWD | 84 | 17 | 8 | 8 | 7 | 35 | 22 | 66 |
| 40% symmetric | joint SWD | 84 | 12 | 9 | 9 | 0 | 40 | 21 | 54 |
| 40% symmetric | joint fixed | 84 | 15 | 6 | 6 | 2 | 38 | 18 | 60 |
| 40% symmetric | rate A | 84 | 5 | 0 | 0 | 0 | 29 | 25 | 32 |
| 40% symmetric | rate AWD | 84 | 3 | 0 | 0 | 0 | 40 | 24 | 35 |
| 40% symmetric | rate AdaDecay | 84 | 6 | 0 | 0 | 0 | 39 | 24 | 24 |
| 40% symmetric | rate B | 84 | 6 | 0 | 0 | 0 | 31 | 29 | 34 |
| 40% symmetric | rate CWD | 84 | 5 | 0 | 0 | 0 | 36 | 25 | 39 |
| 40% symmetric | rate SWD | 84 | 3 | 0 | 0 | 0 | 30 | 31 | 37 |
| 40% symmetric | rate fixed | 84 | 7 | 0 | 0 | 0 | 34 | 22 | 30 |
| 40% symmetric | strength A | 84 | 6 | 10 | 10 | 1 | 0 | 0 | 35 |
| 40% symmetric | strength AWD | 84 | 8 | 12 | 12 | 3 | 0 | 0 | 43 |
| 40% symmetric | strength AdaDecay | 84 | 7 | 12 | 12 | 2 | 0 | 0 | 47 |
| 40% symmetric | strength B | 84 | 6 | 8 | 8 | 9 | 0 | 0 | 43 |
| 40% symmetric | strength CPR | 84 | 14 | 7 | 7 | 10 | 0 | 0 | 58 |
| 40% symmetric | strength CWD | 84 | 14 | 9 | 9 | 6 | 0 | 0 | 38 |
| 40% symmetric | strength SWD | 84 | 9 | 7 | 7 | 0 | 0 | 0 | 40 |
| 40% symmetric | strength fixed | 84 | 8 | 6 | 6 | 2 | 0 | 0 | 47 |

- clean, all six rules chose zero decay: 8
- clean, mean number of different runs among the six choices: 4.714285714285714
- clean, winner not usable at every learning rate: {'fixed': 0, 'A': 3, 'B': 0, 'AdaDecay': 0, 'AWD': 2, 'SWD': 0, 'CWD': 2, 'CPR': 0}
- clean, of these: winner lost only because a rate did not try it: {'fixed': 0, 'A': 0, 'B': 0, 'AdaDecay': 0, 'AWD': 0, 'SWD': 0, 'CWD': 2, 'CPR': 0}
- noisy, all six rules chose zero decay: 5
- noisy, mean number of different runs among the six choices: 5.261904761904762
- noisy, winner not usable at every learning rate: {'fixed': 0, 'A': 2, 'B': 0, 'AdaDecay': 0, 'AWD': 1, 'SWD': 0, 'CWD': 9, 'CPR': 0}
- noisy, of these: winner lost only because a rate did not try it: {'fixed': 0, 'A': 0, 'B': 0, 'AdaDecay': 0, 'AWD': 0, 'SWD': 0, 'CWD': 9, 'CPR': 0}
- class-dependent, all six rules chose zero decay: 2
- class-dependent, mean number of different runs among the six choices: 5.238095238095238
- class-dependent, winner not usable at every learning rate: {'fixed': 0, 'A': 1, 'B': 0, 'AdaDecay': 0, 'AWD': 2, 'SWD': 0, 'CWD': 5, 'CPR': 0}
- class-dependent, of these: winner lost only because a rate did not try it: {'fixed': 0, 'A': 0, 'B': 0, 'AdaDecay': 0, 'AWD': 0, 'SWD': 0, 'CWD': 5, 'CPR': 0}
- 10% symmetric, all six rules chose zero decay: 7
- 10% symmetric, mean number of different runs among the six choices: 5.0
- 10% symmetric, winner not usable at every learning rate: {'fixed': 0, 'A': 0, 'B': 0, 'AdaDecay': 0, 'AWD': 1, 'SWD': 0, 'CWD': 4, 'CPR': 0}
- 10% symmetric, of these: winner lost only because a rate did not try it: {'fixed': 0, 'A': 0, 'B': 0, 'AdaDecay': 0, 'AWD': 0, 'SWD': 0, 'CWD': 4, 'CPR': 0}
- 40% symmetric, all six rules chose zero decay: 2
- 40% symmetric, mean number of different runs among the six choices: 5.666666666666667
- 40% symmetric, winner not usable at every learning rate: {'fixed': 0, 'A': 9, 'B': 0, 'AdaDecay': 0, 'AWD': 7, 'SWD': 0, 'CWD': 7, 'CPR': 0}
- 40% symmetric, of these: winner lost only because a rate did not try it: {'fixed': 0, 'A': 0, 'B': 0, 'AdaDecay': 0, 'AWD': 0, 'SWD': 0, 'CWD': 7, 'CPR': 0}

| Condition | Rule and learning rate | Usable candidates (mean) | Largest usable decay, median | in the smallest cell | Cells without a usable candidate |
|---|---|---:|---:|---:|---:|
| clean | fixed 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| clean | fixed 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| clean | fixed 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| clean | A 0.001 | 9.0 | 63.9 | 5.52 | 0 of 84 |
| clean | A 0.003 | 8.3 | 62.6 | 6.22 | 0 of 84 |
| clean | A 0.009 | 7.7 | 11.1 | 0.212 | 0 of 84 |
| clean | B 0.001 | 9.0 | 27.9 | 2.54 | 0 of 84 |
| clean | B 0.003 | 9.0 | 23 | 1.57 | 0 of 84 |
| clean | B 0.009 | 8.9 | 15.2 | 0.877 | 0 of 84 |
| clean | AdaDecay 0.001 | 9.0 | 29.6 | 29 | 0 of 84 |
| clean | AdaDecay 0.003 | 9.0 | 29.9 | 29.1 | 0 of 84 |
| clean | AdaDecay 0.009 | 9.0 | 30 | 29.2 | 0 of 84 |
| clean | AWD 0.001 | 8.5 | 16 | 3.95 | 0 of 84 |
| clean | AWD 0.003 | 8.4 | 15.7 | 2.56 | 0 of 84 |
| clean | AWD 0.009 | 8.2 | 17.4 | 0.946 | 0 of 84 |
| clean | SWD 0.001 | 9.0 | 28.8 | 10.2 | 0 of 84 |
| clean | SWD 0.003 | 9.0 | 27.3 | 8.25 | 0 of 84 |
| clean | SWD 0.009 | 8.9 | 19.5 | 5.66 | 0 of 84 |
| clean | CWD 0.001 | 9.0 | 43.2 | 21.6 | 0 of 84 |
| clean | CWD 0.003 | 9.0 | 53.7 | 18.5 | 0 of 84 |
| clean | CWD 0.009 | 9.0 | 45.3 | 13.4 | 0 of 84 |
| clean | CPR 0.001 | 9.0 | 1.9 | 0.285 | 0 of 84 |
| clean | CPR 0.003 | 9.0 | 1.64 | 0.308 | 0 of 84 |
| clean | CPR 0.009 | 9.0 | 0.892 | 0.161 | 0 of 84 |
| clean | GCE 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| clean | GCE 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| clean | GCE 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| noisy | fixed 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| noisy | fixed 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| noisy | fixed 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| noisy | A 0.001 | 9.0 | 40.9 | 4.82 | 0 of 84 |
| noisy | A 0.003 | 8.3 | 60.3 | 7.63 | 0 of 84 |
| noisy | A 0.009 | 7.4 | 14.3 | 0.2 | 0 of 84 |
| noisy | B 0.001 | 9.0 | 23 | 2.84 | 0 of 84 |
| noisy | B 0.003 | 9.0 | 17.8 | 1.59 | 0 of 84 |
| noisy | B 0.009 | 9.0 | 13.1 | 1.07 | 0 of 84 |
| noisy | AdaDecay 0.001 | 9.0 | 29.6 | 28.9 | 0 of 84 |
| noisy | AdaDecay 0.003 | 9.0 | 29.8 | 29 | 0 of 84 |
| noisy | AdaDecay 0.009 | 9.0 | 30 | 29.1 | 0 of 84 |
| noisy | AWD 0.001 | 8.8 | 11.5 | 3.89 | 0 of 84 |
| noisy | AWD 0.003 | 8.6 | 12.2 | 1.24 | 0 of 84 |
| noisy | AWD 0.009 | 8.4 | 12.7 | 0.144 | 0 of 84 |
| noisy | SWD 0.001 | 9.0 | 77.3 | 14.1 | 0 of 84 |
| noisy | SWD 0.003 | 9.0 | 80.1 | 12.2 | 0 of 84 |
| noisy | SWD 0.009 | 8.8 | 50.4 | 8.48 | 0 of 84 |
| noisy | CWD 0.001 | 9.0 | 45.8 | 28.8 | 0 of 84 |
| noisy | CWD 0.003 | 9.0 | 61.9 | 24.1 | 0 of 84 |
| noisy | CWD 0.009 | 9.0 | 49.9 | 10.6 | 0 of 84 |
| noisy | CPR 0.001 | 9.0 | 0.977 | 0.295 | 0 of 84 |
| noisy | CPR 0.003 | 9.0 | 0.865 | 0.326 | 0 of 84 |
| noisy | CPR 0.009 | 9.0 | 0.664 | 0.13 | 0 of 84 |
| noisy | GCE 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| noisy | GCE 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| noisy | GCE 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| class-dependent | fixed 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| class-dependent | fixed 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| class-dependent | fixed 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| class-dependent | A 0.001 | 9.0 | 44.3 | 1.07 | 0 of 84 |
| class-dependent | A 0.003 | 9.0 | 83.2 | 17.9 | 0 of 84 |
| class-dependent | A 0.009 | 8.1 | 41.6 | 6.89 | 0 of 84 |
| class-dependent | B 0.001 | 9.0 | 25.3 | 3.24 | 0 of 84 |
| class-dependent | B 0.003 | 9.0 | 25.5 | 3 | 0 of 84 |
| class-dependent | B 0.009 | 8.9 | 21.8 | 3.01 | 0 of 84 |
| class-dependent | AdaDecay 0.001 | 9.0 | 29.6 | 29 | 0 of 84 |
| class-dependent | AdaDecay 0.003 | 9.0 | 29.8 | 28.9 | 0 of 84 |
| class-dependent | AdaDecay 0.009 | 9.0 | 30 | 29.5 | 0 of 84 |
| class-dependent | AWD 0.001 | 8.8 | 11.8 | 7.04 | 0 of 84 |
| class-dependent | AWD 0.003 | 8.5 | 12.2 | 4.72 | 0 of 84 |
| class-dependent | AWD 0.009 | 8.0 | 11.7 | 0.935 | 0 of 84 |
| class-dependent | SWD 0.001 | 9.0 | 37.3 | 11.5 | 0 of 84 |
| class-dependent | SWD 0.003 | 9.0 | 38 | 8.88 | 0 of 84 |
| class-dependent | SWD 0.009 | 8.9 | 37.2 | 6.81 | 0 of 84 |
| class-dependent | CWD 0.001 | 9.0 | 47.8 | 20.6 | 0 of 84 |
| class-dependent | CWD 0.003 | 9.0 | 61.5 | 21.3 | 0 of 84 |
| class-dependent | CWD 0.009 | 9.0 | 50.5 | 14.1 | 0 of 84 |
| class-dependent | CPR 0.001 | 9.0 | 1.14 | 0.28 | 0 of 84 |
| class-dependent | CPR 0.003 | 9.0 | 0.933 | 0.276 | 0 of 84 |
| class-dependent | CPR 0.009 | 9.0 | 0.694 | 0.114 | 0 of 84 |
| 10% symmetric | fixed 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| 10% symmetric | fixed 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| 10% symmetric | fixed 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| 10% symmetric | A 0.001 | 9.0 | 57 | 7.58 | 0 of 84 |
| 10% symmetric | A 0.003 | 8.3 | 65.9 | 0.905 | 0 of 84 |
| 10% symmetric | A 0.009 | 7.6 | 11.6 | 0.707 | 0 of 84 |
| 10% symmetric | B 0.001 | 9.0 | 25.3 | 2.51 | 0 of 84 |
| 10% symmetric | B 0.003 | 9.0 | 19.6 | 1.76 | 0 of 84 |
| 10% symmetric | B 0.009 | 9.0 | 14.9 | 0.829 | 0 of 84 |
| 10% symmetric | AdaDecay 0.001 | 9.0 | 29.6 | 29 | 0 of 84 |
| 10% symmetric | AdaDecay 0.003 | 9.0 | 29.9 | 29.1 | 0 of 84 |
| 10% symmetric | AdaDecay 0.009 | 9.0 | 30 | 29.3 | 0 of 84 |
| 10% symmetric | AWD 0.001 | 8.6 | 12.9 | 4 | 0 of 84 |
| 10% symmetric | AWD 0.003 | 8.5 | 13.7 | 2.42 | 0 of 84 |
| 10% symmetric | AWD 0.009 | 8.2 | 13.9 | 0.146 | 0 of 84 |
| 10% symmetric | SWD 0.001 | 9.0 | 41.4 | 12 | 0 of 84 |
| 10% symmetric | SWD 0.003 | 9.0 | 59.6 | 10.4 | 0 of 84 |
| 10% symmetric | SWD 0.009 | 8.8 | 32.6 | 8.38 | 0 of 84 |
| 10% symmetric | CWD 0.001 | 9.0 | 43.9 | 24.6 | 0 of 84 |
| 10% symmetric | CWD 0.003 | 9.0 | 54.1 | 25.3 | 0 of 84 |
| 10% symmetric | CWD 0.009 | 9.0 | 48.8 | 14.5 | 0 of 84 |
| 10% symmetric | CPR 0.001 | 9.0 | 1.26 | 0.302 | 0 of 84 |
| 10% symmetric | CPR 0.003 | 9.0 | 1.05 | 0.303 | 0 of 84 |
| 10% symmetric | CPR 0.009 | 9.0 | 0.754 | 0.161 | 0 of 84 |
| 40% symmetric | fixed 0.001 | 9.0 | 30 | 30 | 0 of 84 |
| 40% symmetric | fixed 0.003 | 9.0 | 30 | 30 | 0 of 84 |
| 40% symmetric | fixed 0.009 | 9.0 | 30 | 30 | 0 of 84 |
| 40% symmetric | A 0.001 | 9.0 | 21.4 | 1.16 | 0 of 84 |
| 40% symmetric | A 0.003 | 8.5 | 75.9 | 1.6 | 0 of 84 |
| 40% symmetric | A 0.009 | 6.9 | 24.5 | 0.203 | 0 of 84 |
| 40% symmetric | B 0.001 | 9.0 | 8.73 | 1.69 | 0 of 84 |
| 40% symmetric | B 0.003 | 9.0 | 7.08 | 1.28 | 0 of 84 |
| 40% symmetric | B 0.009 | 9.0 | 4.8 | 0.54 | 0 of 84 |
| 40% symmetric | AdaDecay 0.001 | 9.0 | 29.6 | 28.8 | 0 of 84 |
| 40% symmetric | AdaDecay 0.003 | 9.0 | 29.9 | 28.9 | 0 of 84 |
| 40% symmetric | AdaDecay 0.009 | 9.0 | 30 | 29.2 | 0 of 84 |
| 40% symmetric | AWD 0.001 | 8.8 | 9.99 | 1.68 | 0 of 84 |
| 40% symmetric | AWD 0.003 | 8.3 | 9.64 | 0.942 | 0 of 84 |
| 40% symmetric | AWD 0.009 | 7.4 | 5.71 | 0.121 | 0 of 84 |
| 40% symmetric | SWD 0.001 | 9.0 | 82.9 | 20.4 | 0 of 84 |
| 40% symmetric | SWD 0.003 | 9.0 | 84.1 | 17.7 | 0 of 84 |
| 40% symmetric | SWD 0.009 | 8.7 | 63.2 | 10.9 | 0 of 84 |
| 40% symmetric | CWD 0.001 | 9.0 | 58.3 | 28.2 | 0 of 84 |
| 40% symmetric | CWD 0.003 | 9.0 | 83.1 | 21.6 | 0 of 84 |
| 40% symmetric | CWD 0.009 | 9.0 | 61 | 10.2 | 0 of 84 |
| 40% symmetric | CPR 0.001 | 9.0 | 0.718 | 0.206 | 0 of 84 |
| 40% symmetric | CPR 0.003 | 9.0 | 0.776 | 0.199 | 0 of 84 |
| 40% symmetric | CPR 0.009 | 9.0 | 0.46 | 0.0973 | 0 of 84 |

## Total decay as equivalent constant coefficient

| Condition, path, rule | Median | Smallest | Largest |
|---|---:|---:|---:|
| clean, published, fixed | 1 | 1 | 1 |
| clean, published, A | 0.613 | 0.117 | 2.75 |
| clean, published, B | 1.57 | 0.122 | 5.72 |
| clean, published, AdaDecay | 0.782 | 0.679 | 0.84 |
| clean, published, AWD | 0.000898 | 0.000223 | 0.00168 |
| clean, published, SWD | 0.0807 | 0.0482 | 0.185 |
| clean, published, CWD | 0.448 | 0.254 | 0.68 |
| clean, joint, fixed | 0.1 | 0 | 10 |
| clean, joint, A | 0.132 | 0 | 4.86 |
| clean, joint, B | 0.137 | 0 | 11.8 |
| clean, joint, AdaDecay | 0.096 | 0 | 8.17 |
| clean, joint, AWD | 0.0425 | 0 | 14.2 |
| clean, joint, SWD | 0.139 | 0 | 9.3 |
| clean, joint, CWD | 0.131 | 0 | 51.3 |
| clean, target1, fixed | 1 | 1 | 1 |
| clean, target1, A | 0.998 | 0.776 | 1.2 |
| clean, target1, B | 0.998 | 0.951 | 1.05 |
| clean, target1, AdaDecay | 1 | 0.96 | 1.03 |
| clean, target1, AWD | 1 | 0.951 | 1.05 |
| clean, target1, SWD | 0.999 | 0.951 | 1.05 |
| clean, target1, CWD | 0.992 | 0.95 | 1.05 |
| clean, target3, fixed | 3 | 3 | 3 |
| clean, target3, A | 3 | 2.15 | 3.75 |
| clean, target3, B | 2.99 | 1.7 | 3.21 |
| clean, target3, AdaDecay | 3.01 | 2.86 | 3.15 |
| clean, target3, AWD | 2.96 | 2.85 | 3.15 |
| clean, target3, SWD | 2.99 | 2.85 | 3.15 |
| clean, target3, CWD | 2.99 | 2.85 | 3.15 |
| clean, gce, fixed | 1 | 1 | 1 |
| clean, gce, A | 0.795 | 0.128 | 3.31 |
| clean, gce, B | 1.67 | 0.236 | 6.04 |
| clean, gce, AdaDecay | 0.781 | 0.67 | 0.838 |
| clean, gce, AWD | 0.0005 | 0.000133 | 0.000777 |
| clean, gce, SWD | 0.147 | 0.0809 | 0.383 |
| clean, gce, CWD | 0.44 | 0.257 | 0.664 |
| clean, joint, CPR | 0.168 | 0 | 3.16 |
| noisy, published, fixed | 1 | 1 | 1 |
| noisy, published, A | 0.48 | 0.123 | 3.41 |
| noisy, published, B | 0.893 | 0.0825 | 4.86 |
| noisy, published, AdaDecay | 0.79 | 0.672 | 0.856 |
| noisy, published, AWD | 0.00085 | 0.000355 | 0.00157 |
| noisy, published, SWD | 0.106 | 0.0518 | 0.214 |
| noisy, published, CWD | 0.461 | 0.383 | 0.692 |
| noisy, joint, fixed | 1 | 0 | 30 |
| noisy, joint, A | 0.314 | 0 | 21.6 |
| noisy, joint, B | 0.398 | 0 | 25.4 |
| noisy, joint, AdaDecay | 0.955 | 0 | 29.1 |
| noisy, joint, AWD | 0.505 | 0 | 13.2 |
| noisy, joint, SWD | 0.457 | 0 | 23 |
| noisy, joint, CWD | 1.2 | 0 | 68.2 |
| noisy, target1, fixed | 1 | 1 | 1 |
| noisy, target1, A | 0.999 | 0.682 | 1.26 |
| noisy, target1, B | 0.999 | 0.951 | 1.05 |
| noisy, target1, AdaDecay | 1 | 0.96 | 1.04 |
| noisy, target1, AWD | 0.997 | 0.951 | 1.05 |
| noisy, target1, SWD | 1 | 0.951 | 1.05 |
| noisy, target1, CWD | 0.986 | 0.95 | 1.05 |
| noisy, target3, fixed | 3 | 3 | 3 |
| noisy, target3, A | 2.99 | 1.42 | 3.63 |
| noisy, target3, B | 2.98 | 1.22 | 3.15 |
| noisy, target3, AdaDecay | 3 | 2.86 | 3.15 |
| noisy, target3, AWD | 2.98 | 1.87 | 3.15 |
| noisy, target3, SWD | 2.99 | 2.85 | 3.15 |
| noisy, target3, CWD | 2.99 | 2.85 | 3.15 |
| noisy, gce, fixed | 1 | 1 | 1 |
| noisy, gce, A | 0.597 | 0.156 | 3.12 |
| noisy, gce, B | 1.26 | 0.135 | 5.35 |
| noisy, gce, AdaDecay | 0.786 | 0.672 | 0.84 |
| noisy, gce, AWD | 0.000465 | 0.000142 | 0.00087 |
| noisy, gce, SWD | 0.174 | 0.104 | 0.403 |
| noisy, gce, CWD | 0.452 | 0.352 | 0.677 |
| noisy, joint, CPR | 0.26 | 0 | 5.92 |
| class-dependent, published, fixed | 1 | 1 | 1 |
| class-dependent, published, A | 0.505 | 0.105 | 3.44 |
| class-dependent, published, B | 1.02 | 0.0907 | 5.12 |
| class-dependent, published, AdaDecay | 0.789 | 0.67 | 0.847 |
| class-dependent, published, AWD | 0.000858 | 0.00037 | 0.00194 |
| class-dependent, published, SWD | 0.104 | 0.0341 | 0.211 |
| class-dependent, published, CWD | 0.462 | 0.378 | 0.691 |
| class-dependent, joint, fixed | 0.3 | 0 | 10 |
| class-dependent, joint, A | 0.348 | 0 | 14.8 |
| class-dependent, joint, B | 0.257 | 0 | 20.8 |
| class-dependent, joint, AdaDecay | 0.777 | 0 | 9.79 |
| class-dependent, joint, AWD | 0.399 | 0 | 11.4 |
| class-dependent, joint, SWD | 0.349 | 0 | 22.6 |
| class-dependent, joint, CWD | 0.572 | 0 | 45.6 |
| class-dependent, target1, fixed | 1 | 1 | 1 |
| class-dependent, target1, A | 1 | 0.809 | 1.18 |
| class-dependent, target1, B | 0.998 | 0.95 | 1.05 |
| class-dependent, target1, AdaDecay | 1 | 0.952 | 1.04 |
| class-dependent, target1, AWD | 1 | 0.951 | 1.05 |
| class-dependent, target1, SWD | 0.999 | 0.951 | 1.05 |
| class-dependent, target1, CWD | 0.989 | 0.95 | 1.04 |
| class-dependent, target3, fixed | 3 | 3 | 3 |
| class-dependent, target3, A | 3 | 1.45 | 3.33 |
| class-dependent, target3, B | 2.99 | 2.58 | 3.14 |
| class-dependent, target3, AdaDecay | 3.01 | 2.86 | 3.15 |
| class-dependent, target3, AWD | 2.98 | 2.85 | 3.14 |
| class-dependent, target3, SWD | 2.98 | 2.85 | 3.15 |
| class-dependent, target3, CWD | 2.98 | 2.85 | 3.15 |
| class-dependent, joint, CPR | 0.304 | 0 | 8.04 |
| 10% symmetric, published, fixed | 1 | 1 | 1 |
| 10% symmetric, published, A | 0.493 | 0.114 | 3.24 |
| 10% symmetric, published, B | 1.24 | 0.122 | 5.08 |
| 10% symmetric, published, AdaDecay | 0.789 | 0.681 | 0.846 |
| 10% symmetric, published, AWD | 0.000899 | 0.000389 | 0.00173 |
| 10% symmetric, published, SWD | 0.0898 | 0.0522 | 0.195 |
| 10% symmetric, published, CWD | 0.456 | 0.374 | 0.682 |
| 10% symmetric, joint, fixed | 0.3 | 0 | 30 |
| 10% symmetric, joint, A | 0.214 | 0 | 13 |
| 10% symmetric, joint, B | 0.223 | 0 | 29.8 |
| 10% symmetric, joint, AdaDecay | 0.756 | 0 | 9.78 |
| 10% symmetric, joint, AWD | 0.185 | 0 | 9.19 |
| 10% symmetric, joint, SWD | 0.318 | 0 | 27.1 |
| 10% symmetric, joint, CWD | 0.421 | 0 | 55.9 |
| 10% symmetric, target1, fixed | 1 | 1 | 1 |
| 10% symmetric, target1, A | 0.997 | 0.706 | 1.23 |
| 10% symmetric, target1, B | 0.999 | 0.951 | 1.05 |
| 10% symmetric, target1, AdaDecay | 1 | 0.958 | 1.03 |
| 10% symmetric, target1, AWD | 0.996 | 0.952 | 1.05 |
| 10% symmetric, target1, SWD | 1 | 0.951 | 1.05 |
| 10% symmetric, target1, CWD | 0.994 | 0.95 | 1.05 |
| 10% symmetric, target3, fixed | 3 | 3 | 3 |
| 10% symmetric, target3, A | 3.01 | 2.07 | 3.46 |
| 10% symmetric, target3, B | 2.98 | 1.13 | 3.14 |
| 10% symmetric, target3, AdaDecay | 3.01 | 2.85 | 3.13 |
| 10% symmetric, target3, AWD | 2.98 | 2.75 | 3.15 |
| 10% symmetric, target3, SWD | 2.99 | 2.85 | 3.15 |
| 10% symmetric, target3, CWD | 2.99 | 2.85 | 3.14 |
| 10% symmetric, joint, CPR | 0.193 | 0 | 7.37 |
| 40% symmetric, published, fixed | 1 | 1 | 1 |
| 40% symmetric, published, A | 0.469 | 0.108 | 3.66 |
| 40% symmetric, published, B | 0.411 | 0.0625 | 4.42 |
| 40% symmetric, published, AdaDecay | 0.786 | 0.66 | 0.858 |
| 40% symmetric, published, AWD | 0.000731 | 0.000298 | 0.00171 |
| 40% symmetric, published, SWD | 0.15 | 0.0544 | 0.349 |
| 40% symmetric, published, CWD | 0.465 | 0.388 | 0.71 |
| 40% symmetric, joint, fixed | 1 | 0 | 30 |
| 40% symmetric, joint, A | 0.404 | 0 | 18.6 |
| 40% symmetric, joint, B | 0.708 | 0 | 19.1 |
| 40% symmetric, joint, AdaDecay | 0.966 | 0 | 28.9 |
| 40% symmetric, joint, AWD | 0.997 | 0 | 10.9 |
| 40% symmetric, joint, SWD | 1.06 | 0 | 28.1 |
| 40% symmetric, joint, CWD | 1.2 | 0 | 70.1 |
| 40% symmetric, target1, fixed | 1 | 1 | 1 |
| 40% symmetric, target1, A | 0.999 | 0.552 | 1.29 |
| 40% symmetric, target1, B | 0.997 | 0.95 | 1.05 |
| 40% symmetric, target1, AdaDecay | 1 | 0.958 | 1.05 |
| 40% symmetric, target1, AWD | 1 | 0.946 | 1.05 |
| 40% symmetric, target1, SWD | 1 | 0.95 | 1.05 |
| 40% symmetric, target1, CWD | 0.994 | 0.951 | 1.05 |
| 40% symmetric, target3, fixed | 3 | 3 | 3 |
| 40% symmetric, target3, A | 3 | 1.79 | 3.86 |
| 40% symmetric, target3, B | 2.95 | 0.991 | 3.14 |
| 40% symmetric, target3, AdaDecay | 2.99 | 2.85 | 3.15 |
| 40% symmetric, target3, AWD | 2.98 | 1.3 | 3.15 |
| 40% symmetric, target3, SWD | 2.99 | 2.85 | 3.15 |
| 40% symmetric, target3, CWD | 2.99 | 2.85 | 3.15 |
| 40% symmetric, joint, CPR | 0.218 | 0 | 5.29 |

## Runs

- denominators: "Denominators: trained_networks counts the evaluation networks that were trained (the record of the class shares, which is no network, is not one of them); training_attempts, repeated_once, replaced, replacement_reasons, factor_not_positive and training_counts_missing count these networks; assigned_scores counts the assignments of every arm, rule and seed, and its sources say whether a score came from the assignment's own network, from a substitute network (an assignment listed in substitutes whose score comes from another network, such as the closest tuned network for an exact replay that was not usable), each with or without test scores replaced by the class shares, or from the class shares without any network; substitute_records counts the assignments listed in substitutes and equals the last three sources together; class_share_records counts the cells that hold the record of the class shares. Every count is given for the main setting and for every robustness setting apart."
- clean: {"cells": 84, "trained_networks": 20986, "training_attempts": 20987, "assigned_scores": 24948, "assigned_scores_by_source": {"own network": 24948, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 1, "replacement_reasons": {"the training was not finite": 1}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 1, "factor_not_positive": 10, "smallest_decay_factor": {"smallest": -118.10343113198306, "median": 0.995705914097475}, "decay_share_before_window_16": {"smallest": 0.0, "median": 0.4964936209910937, "largest": 0.9795542254112691}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [0.9999, 1.0742, 0.9947, 1.1413, 1.1049, 1.2428], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "Bpeak": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CPR": [0.7658, 0.0, 1.1906, 0.0, 1.8699, 0.0], "CWD": [1.0263, 1.0322, 0.9887, 1.0002, 0.7373, 1.0657], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "path": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.0, 0.0, 0.0], "share of wrong labels, validation: smallest, mean, largest": [0.0, 0.0, 0.0]}
- noisy: {"cells": 84, "trained_networks": 21218, "training_attempts": 21221, "assigned_scores": 24948, "assigned_scores_by_source": {"own network": 24948, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 3, "replacement_reasons": {"the training was not finite": 3}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 3, "factor_not_positive": 57, "smallest_decay_factor": {"smallest": -356.00392263550117, "median": 0.9959674546425668}, "decay_share_before_window_16": {"smallest": 0.0, "median": 0.4945812997254292, "largest": 0.857570975233202}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.001, 1.0689, 0.9916, 1.1366, 1.1121, 1.2433], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "Bpeak": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CPR": [0.749, 0.0, 1.2097, 0.0, 1.7272, 0.0], "CWD": [1.0039, 0.9953, 1.0046, 0.9598, 0.8437, 1.0416], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "path": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.18701298701298702, 0.19990176932628345, 0.21076573161485973], "share of wrong labels, validation: smallest, mean, largest": [0.15692307692307692, 0.20028330564960706, 0.2513089005235602]}
- class-dependent: {"cells": 84, "trained_networks": 12472, "training_attempts": 12472, "assigned_scores": 14364, "assigned_scores_by_source": {"own network": 14364, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 0, "replacement_reasons": {}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 0, "factor_not_positive": 0, "smallest_decay_factor": {"smallest": 0.10000000000000009, "median": 0.9927464201528362}, "decay_share_before_window_16": {"smallest": 0.0, "median": 0.4668417034373523, "largest": 0.8216149459624984}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.0018, 1.0737, 0.9905, 1.1359, 1.1275, 1.2432], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CPR": [0.7283, 0.0, 1.2013, 0.0, 1.7911, 0.0], "CWD": [0.9987, 0.9832, 1.008, 0.954, 0.8628, 1.0345], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "path": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.18621523579201935, 0.19976413732995263, 0.20842572062084258], "share of wrong labels, validation: smallest, mean, largest": [0.1651376146788991, 0.20081597141765503, 0.25365853658536586]}
- 10% symmetric: {"cells": 84, "trained_networks": 12070, "training_attempts": 12072, "assigned_scores": 14364, "assigned_scores_by_source": {"own network": 14364, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 2, "replacement_reasons": {"the training was not finite": 2}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 2, "factor_not_positive": 19, "smallest_decay_factor": {"smallest": -376.6564032288056, "median": 0.9927216558717191}, "decay_share_before_window_16": {"smallest": 0.0, "median": 0.4715603183827555, "largest": 0.8365154383678147}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.0014, 1.075, 0.9896, 1.1392, 1.1347, 1.2558], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CPR": [0.7594, 0.0, 1.2176, 0.0, 1.8573, 0.0], "CWD": [1.0101, 0.9979, 1.0002, 0.9585, 0.8276, 1.0501], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "path": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.09107142857142857, 0.10022932627913039, 0.10761789600967352], "share of wrong labels, validation: smallest, mean, largest": [0.06829268292682927, 0.09895110464410803, 0.1357142857142857]}
- 40% symmetric: {"cells": 84, "trained_networks": 13568, "training_attempts": 13580, "assigned_scores": 14364, "assigned_scores_by_source": {"own network": 14364, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 12, "replacement_reasons": {"the training was not finite": 12}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 12, "factor_not_positive": 96, "smallest_decay_factor": {"smallest": -1821.8330785557368, "median": 0.9918870535495219}, "decay_share_before_window_16": {"smallest": 0.0, "median": 0.4530613576593235, "largest": 0.8305644765055157}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.0032, 1.0671, 0.989, 1.1051, 1.0863, 1.2458], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CPR": [0.816, 0.0, 1.1768, 0.0, 1.5347, 0.0], "CWD": [0.9794, 0.9619, 1.0227, 0.9458, 0.9442, 1.0313], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "path": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.3850267379679144, 0.3984964274012735, 0.4070691024622716], "share of wrong labels, validation: smallest, mean, largest": [0.3718220338983051, 0.40589125575337076, 0.460431654676259]}
- clean, setting lr001: {"cells": 84, "trained_networks": 7091, "training_attempts": 7091, "assigned_scores": 5292, "assigned_scores_by_source": {"own network": 5292, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 0, "replacement_reasons": {}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 0, "factor_not_positive": 0, "smallest_decay_factor": {"smallest": 0.44265350680712623, "median": 0.9971166972712298}, "decay_share_before_window_16": {"smallest": 0.010313471986911868, "median": 0.47597640700658905, "largest": 0.8530617332901317}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [0.9973, 1.0776, 0.994, 1.1403, 1.1393, 1.2625], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CWD": [1.0441, 1.0495, 0.9713, 1.0441, 0.6014, 1.121], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.0, 0.0, 0.0], "share of wrong labels, validation: smallest, mean, largest": [0.0, 0.0, 0.0]}
- noisy, setting lr001: {"cells": 84, "trained_networks": 7345, "training_attempts": 7345, "assigned_scores": 5292, "assigned_scores_by_source": {"own network": 5292, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 0, "replacement_reasons": {}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 0, "factor_not_positive": 5, "smallest_decay_factor": {"smallest": -130.929581215065, "median": 0.997}, "decay_share_before_window_16": {"smallest": 0.0057286724332397, "median": 0.47244648646597265, "largest": 0.8150713572866345}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.0013, 1.0676, 0.9906, 1.1236, 1.1346, 1.2674], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CWD": [1.0232, 1.0387, 0.9884, 1.0166, 0.7185, 1.0958], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.18701298701298702, 0.19990176932628345, 0.21076573161485973], "share of wrong labels, validation: smallest, mean, largest": [0.15692307692307692, 0.20028330564960706, 0.2513089005235602]}
- clean, setting wide: {"cells": 84, "trained_networks": 7703, "training_attempts": 7703, "assigned_scores": 5292, "assigned_scores_by_source": {"own network": 5292, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 0, "replacement_reasons": {}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 0, "factor_not_positive": 5, "smallest_decay_factor": {"smallest": -44.606203523830274, "median": 0.991}, "decay_share_before_window_16": {"smallest": 0.007056494145383162, "median": 0.46568266852689844, "largest": 0.992462227873473}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.0114, 1.0925, 0.9959, 1.1693, 1.1353, 1.288], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CWD": [0.9864, 0.926, 1.0049, 0.9673, 0.8216, 0.9866], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.0, 0.0, 0.0], "share of wrong labels, validation: smallest, mean, largest": [0.0, 0.0, 0.0]}
- noisy, setting wide: {"cells": 84, "trained_networks": 7753, "training_attempts": 7758, "assigned_scores": 5292, "assigned_scores_by_source": {"own network": 5292, "own network, scores replaced by the class shares": 0, "substitute network": 0, "substitute network, scores replaced by the class shares": 0, "class shares, no network": 0}, "substitute_records": 0, "class_share_records": 0, "replaced": 5, "replacement_reasons": {"the training was not finite": 5}, "averaged_replacement_reasons": {}, "training_counts_missing": {}, "repeated_once": 5, "factor_not_positive": 47, "smallest_decay_factor": {"smallest": -242.88765374584636, "median": 0.991}, "decay_share_before_window_16": {"smallest": 0.0071027926129646314, "median": 0.4501002990645149, "largest": 0.962746245638552}, "decay_of_each_tensor_relative_to_the_total_median": {"A": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "AdaDecay": [1.0272, 1.0915, 0.9935, 1.1459, 1.1136, 1.3201], "B": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "CWD": [0.9168, 0.8743, 1.0137, 0.9485, 0.9686, 0.9029], "SWD": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "fixed": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]}, "substitutes": {}, "share of wrong labels, inner training: smallest, mean, largest": [0.18701298701298702, 0.19990176932628345, 0.21076573161485973], "share of wrong labels, validation: smallest, mean, largest": [0.15692307692307692, 0.20028330564960706, 0.2513089005235602]}

## Predicted classes

- clean, published: {"all": {"largest_predicted_share": 0.5003, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 34.4492, "agreement_between_rules": 0.9251, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.448, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 42.6807, "agreement_between_rules": 0.9471, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5737, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 21.0754, "agreement_between_rules": 0.8818, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- clean, rate: {"all": {"largest_predicted_share": 0.5031, "assignments_that_predict_one_class": 0.0013, "accuracy_minus_majority_share": 34.5968, "agreement_between_rules": 0.9276, "networks_that_predict_one_class": 0.0013, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4497, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 42.7365, "agreement_between_rules": 0.9421, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5794, "assignments_that_predict_one_class": 0.004, "accuracy_minus_majority_share": 21.3352, "agreement_between_rules": 0.8914, "networks_that_predict_one_class": 0.004, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- clean, strength: {"all": {"largest_predicted_share": 0.5016, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 35.1191, "agreement_between_rules": 0.9572, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4475, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 43.3486, "agreement_between_rules": 0.9703, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5817, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 22.1349, "agreement_between_rules": 0.9345, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- clean, joint: {"all": {"largest_predicted_share": 0.5007, "assignments_that_predict_one_class": 0.0013, "accuracy_minus_majority_share": 35.1165, "agreement_between_rules": 0.9536, "networks_that_predict_one_class": 0.0013, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4493, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 43.213, "agreement_between_rules": 0.9563, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.577, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 22.3336, "agreement_between_rules": 0.9408, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- clean, target1: {"all": {"largest_predicted_share": 0.5088, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 34.4712, "agreement_between_rules": 0.9622, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4462, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 43.0814, "agreement_between_rules": 0.9747, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5947, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 20.818, "agreement_between_rules": 0.9397, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- clean, target3: {"all": {"largest_predicted_share": 0.5261, "assignments_that_predict_one_class": 0.0132, "accuracy_minus_majority_share": 33.0101, "agreement_between_rules": 0.9451, "networks_that_predict_one_class": 0.0132, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4564, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 41.6824, "agreement_between_rules": 0.9529, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6197, "assignments_that_predict_one_class": 0.0397, "accuracy_minus_majority_share": 19.2371, "agreement_between_rules": 0.9222, "networks_that_predict_one_class": 0.0397, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- noisy, published: {"all": {"largest_predicted_share": 0.5019, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 31.5084, "agreement_between_rules": 0.9021, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4394, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 38.0228, "agreement_between_rules": 0.9164, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.582, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 18.7404, "agreement_between_rules": 0.8607, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- noisy, rate: {"all": {"largest_predicted_share": 0.5037, "assignments_that_predict_one_class": 0.004, "accuracy_minus_majority_share": 32.129, "agreement_between_rules": 0.9096, "networks_that_predict_one_class": 0.004, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4391, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 38.8969, "agreement_between_rules": 0.9236, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5886, "assignments_that_predict_one_class": 0.0119, "accuracy_minus_majority_share": 19.3434, "agreement_between_rules": 0.8661, "networks_that_predict_one_class": 0.0119, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- noisy, strength: {"all": {"largest_predicted_share": 0.5141, "assignments_that_predict_one_class": 0.0112, "accuracy_minus_majority_share": 32.7601, "agreement_between_rules": 0.9276, "networks_that_predict_one_class": 0.0112, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4664, "assignments_that_predict_one_class": 0.0099, "accuracy_minus_majority_share": 39.894, "agreement_between_rules": 0.9285, "networks_that_predict_one_class": 0.0099, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5894, "assignments_that_predict_one_class": 0.0159, "accuracy_minus_majority_share": 20.3268, "agreement_between_rules": 0.9094, "networks_that_predict_one_class": 0.0159, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- noisy, joint: {"all": {"largest_predicted_share": 0.5114, "assignments_that_predict_one_class": 0.0079, "accuracy_minus_majority_share": 33.0468, "agreement_between_rules": 0.9299, "networks_that_predict_one_class": 0.0079, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4626, "assignments_that_predict_one_class": 0.006, "accuracy_minus_majority_share": 40.4981, "agreement_between_rules": 0.9337, "networks_that_predict_one_class": 0.006, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5827, "assignments_that_predict_one_class": 0.0079, "accuracy_minus_majority_share": 20.412, "agreement_between_rules": 0.9107, "networks_that_predict_one_class": 0.0079, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- noisy, target1: {"all": {"largest_predicted_share": 0.511, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 31.5923, "agreement_between_rules": 0.9419, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.44, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 38.0906, "agreement_between_rules": 0.9456, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 18.7461, "agreement_between_rules": 0.9163, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- noisy, target3: {"all": {"largest_predicted_share": 0.5366, "assignments_that_predict_one_class": 0.0231, "accuracy_minus_majority_share": 30.689, "agreement_between_rules": 0.9263, "networks_that_predict_one_class": 0.0231, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4595, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 38.1529, "agreement_between_rules": 0.9257, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6372, "assignments_that_predict_one_class": 0.0694, "accuracy_minus_majority_share": 17.7738, "agreement_between_rules": 0.9031, "networks_that_predict_one_class": 0.0694, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- class-dependent, published: {"all": {"largest_predicted_share": 0.5555, "assignments_that_predict_one_class": 0.0013, "accuracy_minus_majority_share": 29.5591, "agreement_between_rules": 0.898, "networks_that_predict_one_class": 0.0013, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.467, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 35.9162, "agreement_between_rules": 0.9069, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6651, "assignments_that_predict_one_class": 0.004, "accuracy_minus_majority_share": 17.2067, "agreement_between_rules": 0.8669, "networks_that_predict_one_class": 0.004, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- class-dependent, rate: {"all": {"largest_predicted_share": 0.5674, "assignments_that_predict_one_class": 0.0238, "accuracy_minus_majority_share": 29.9206, "agreement_between_rules": 0.9082, "networks_that_predict_one_class": 0.0238, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4782, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 36.6421, "agreement_between_rules": 0.9161, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6892, "assignments_that_predict_one_class": 0.0714, "accuracy_minus_majority_share": 17.3059, "agreement_between_rules": 0.8856, "networks_that_predict_one_class": 0.0714, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- class-dependent, strength: {"all": {"largest_predicted_share": 0.5806, "assignments_that_predict_one_class": 0.0628, "accuracy_minus_majority_share": 30.0112, "agreement_between_rules": 0.9421, "networks_that_predict_one_class": 0.0628, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4942, "assignments_that_predict_one_class": 0.0179, "accuracy_minus_majority_share": 36.8968, "agreement_between_rules": 0.9303, "networks_that_predict_one_class": 0.0179, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.7139, "assignments_that_predict_one_class": 0.1647, "accuracy_minus_majority_share": 17.4731, "agreement_between_rules": 0.9451, "networks_that_predict_one_class": 0.1647, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- class-dependent, joint: {"all": {"largest_predicted_share": 0.5825, "assignments_that_predict_one_class": 0.0476, "accuracy_minus_majority_share": 30.0815, "agreement_between_rules": 0.9341, "networks_that_predict_one_class": 0.0476, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.491, "assignments_that_predict_one_class": 0.006, "accuracy_minus_majority_share": 37.3744, "agreement_between_rules": 0.9277, "networks_that_predict_one_class": 0.006, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.7174, "assignments_that_predict_one_class": 0.119, "accuracy_minus_majority_share": 17.4661, "agreement_between_rules": 0.937, "networks_that_predict_one_class": 0.119, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- class-dependent, target1: {"all": {"largest_predicted_share": 0.5734, "assignments_that_predict_one_class": 0.0364, "accuracy_minus_majority_share": 29.4064, "agreement_between_rules": 0.9435, "networks_that_predict_one_class": 0.0364, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4645, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 36.2392, "agreement_between_rules": 0.9466, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.7076, "assignments_that_predict_one_class": 0.1091, "accuracy_minus_majority_share": 16.4652, "agreement_between_rules": 0.9264, "networks_that_predict_one_class": 0.1091, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- class-dependent, target3: {"all": {"largest_predicted_share": 0.6072, "assignments_that_predict_one_class": 0.0628, "accuracy_minus_majority_share": 27.8962, "agreement_between_rules": 0.9363, "networks_that_predict_one_class": 0.0628, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.493, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 35.7067, "agreement_between_rules": 0.9245, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.7525, "assignments_that_predict_one_class": 0.1806, "accuracy_minus_majority_share": 14.5657, "agreement_between_rules": 0.9389, "networks_that_predict_one_class": 0.1806, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 10% symmetric, published: {"all": {"largest_predicted_share": 0.4991, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 33.1237, "agreement_between_rules": 0.9142, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4385, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 40.5356, "agreement_between_rules": 0.9318, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5788, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 20.0569, "agreement_between_rules": 0.8728, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 10% symmetric, rate: {"all": {"largest_predicted_share": 0.5021, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 33.4835, "agreement_between_rules": 0.9198, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4437, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 41.0214, "agreement_between_rules": 0.9353, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5826, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 20.4298, "agreement_between_rules": 0.8783, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 10% symmetric, strength: {"all": {"largest_predicted_share": 0.5036, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 33.9853, "agreement_between_rules": 0.9453, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4571, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 41.6088, "agreement_between_rules": 0.9415, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5763, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 21.2616, "agreement_between_rules": 0.931, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 10% symmetric, joint: {"all": {"largest_predicted_share": 0.5052, "assignments_that_predict_one_class": 0.0046, "accuracy_minus_majority_share": 34.149, "agreement_between_rules": 0.9403, "networks_that_predict_one_class": 0.0046, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4592, "assignments_that_predict_one_class": 0.0099, "accuracy_minus_majority_share": 41.7133, "agreement_between_rules": 0.9409, "networks_that_predict_one_class": 0.0099, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5783, "assignments_that_predict_one_class": 0.004, "accuracy_minus_majority_share": 21.5686, "agreement_between_rules": 0.9234, "networks_that_predict_one_class": 0.004, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 10% symmetric, target1: {"all": {"largest_predicted_share": 0.5075, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 33.0913, "agreement_between_rules": 0.9546, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4388, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 40.7218, "agreement_between_rules": 0.9612, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5944, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 19.9436, "agreement_between_rules": 0.9341, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 10% symmetric, target3: {"all": {"largest_predicted_share": 0.5262, "assignments_that_predict_one_class": 0.0126, "accuracy_minus_majority_share": 31.8574, "agreement_between_rules": 0.9397, "networks_that_predict_one_class": 0.0126, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4523, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 39.974, "agreement_between_rules": 0.9438, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6175, "assignments_that_predict_one_class": 0.0377, "accuracy_minus_majority_share": 18.5556, "agreement_between_rules": 0.9169, "networks_that_predict_one_class": 0.0377, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 40% symmetric, published: {"all": {"largest_predicted_share": 0.4975, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 24.0901, "agreement_between_rules": 0.8383, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4237, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 28.2096, "agreement_between_rules": 0.8633, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.5854, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 13.6463, "agreement_between_rules": 0.7988, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 40% symmetric, rate: {"all": {"largest_predicted_share": 0.5133, "assignments_that_predict_one_class": 0.0066, "accuracy_minus_majority_share": 25.5061, "agreement_between_rules": 0.8419, "networks_that_predict_one_class": 0.0066, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4329, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 30.3108, "agreement_between_rules": 0.8734, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6107, "assignments_that_predict_one_class": 0.0198, "accuracy_minus_majority_share": 14.3121, "agreement_between_rules": 0.7935, "networks_that_predict_one_class": 0.0198, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 40% symmetric, strength: {"all": {"largest_predicted_share": 0.5325, "assignments_that_predict_one_class": 0.0284, "accuracy_minus_majority_share": 26.728, "agreement_between_rules": 0.8647, "networks_that_predict_one_class": 0.0284, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4734, "assignments_that_predict_one_class": 0.0218, "accuracy_minus_majority_share": 31.9149, "agreement_between_rules": 0.8674, "networks_that_predict_one_class": 0.0218, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6267, "assignments_that_predict_one_class": 0.0615, "accuracy_minus_majority_share": 14.9373, "agreement_between_rules": 0.8217, "networks_that_predict_one_class": 0.0615, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 40% symmetric, joint: {"all": {"largest_predicted_share": 0.5311, "assignments_that_predict_one_class": 0.0198, "accuracy_minus_majority_share": 27.0649, "agreement_between_rules": 0.8628, "networks_that_predict_one_class": 0.0198, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4562, "assignments_that_predict_one_class": 0.002, "accuracy_minus_majority_share": 32.6554, "agreement_between_rules": 0.884, "networks_that_predict_one_class": 0.002, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6353, "assignments_that_predict_one_class": 0.0476, "accuracy_minus_majority_share": 15.0855, "agreement_between_rules": 0.8213, "networks_that_predict_one_class": 0.0476, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 40% symmetric, target1: {"all": {"largest_predicted_share": 0.5247, "assignments_that_predict_one_class": 0.0066, "accuracy_minus_majority_share": 25.4077, "agreement_between_rules": 0.8913, "networks_that_predict_one_class": 0.0066, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4284, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 28.5646, "agreement_between_rules": 0.8979, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.6387, "assignments_that_predict_one_class": 0.0198, "accuracy_minus_majority_share": 13.9386, "agreement_between_rules": 0.8518, "networks_that_predict_one_class": 0.0198, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}
- 40% symmetric, target3: {"all": {"largest_predicted_share": 0.582, "assignments_that_predict_one_class": 0.0952, "accuracy_minus_majority_share": 24.3569, "agreement_between_rules": 0.8607, "networks_that_predict_one_class": 0.0952, "networks_scored_by_their_own_network": 1512, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 1512}, "shortest third": {"largest_predicted_share": 0.4659, "assignments_that_predict_one_class": 0.0, "accuracy_minus_majority_share": 29.8751, "agreement_between_rules": 0.8736, "networks_that_predict_one_class": 0.0, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}, "longest third": {"largest_predicted_share": 0.7122, "assignments_that_predict_one_class": 0.1925, "accuracy_minus_majority_share": 12.8346, "agreement_between_rules": 0.8438, "networks_that_predict_one_class": 0.1925, "networks_scored_by_their_own_network": 504, "assignments_scored_by_the_class_shares": 0.0, "assignments_scored_by_a_substitute_network": 0.0, "assignments": 504}}

## Peak-norm condition

- clean: {"runs": 252, "condition_held": 145, "before_the_last_update": 145, "coefficient_fell": 145, "events": 453, "events_before_an_update": 449, "events_with_a_lower_coefficient": 446}
- noisy: {"runs": 252, "condition_held": 108, "before_the_last_update": 106, "coefficient_fell": 106, "events": 149, "events_before_an_update": 147, "events_with_a_lower_coefficient": 144}

## Class-dependent noise: order of the classes and transition matrix of every split (rows: true class, columns: observed label)

- d3 split 0: {"order": [0, 1], "transition": [[741, 328], [120, 1049]], "changed": 448, "training_rows": 2238}
- d3 split 1: {"order": [0, 1], "transition": [[741, 328], [120, 1049]], "changed": 448, "training_rows": 2238}
- d3 split 2: {"order": [1, 0], "transition": [[964, 105], [343, 826]], "changed": 448, "training_rows": 2238}
- d23 split 0: {"order": [2, 0, 1], "transition": [[388, 52, 0], [0, 207, 27], [127, 0, 231]], "changed": 206, "training_rows": 1032}
- d23 split 1: {"order": [2, 1, 0], "transition": [[389, 0, 52], [28, 206, 0], [0, 127, 231]], "changed": 207, "training_rows": 1033}
- d23 split 2: {"order": [2, 1, 0], "transition": [[388, 0, 51], [27, 204, 0], [0, 128, 234]], "changed": 206, "training_rows": 1032}
- d31 split 0: {"order": [0, 1], "transition": [[131, 79], [61, 429]], "changed": 140, "training_rows": 700}
- d31 split 1: {"order": [1, 0], "transition": [[192, 18], [122, 368]], "changed": 140, "training_rows": 700}
- d31 split 2: {"order": [0, 1], "transition": [[131, 79], [61, 429]], "changed": 140, "training_rows": 700}
- d32 split 0: {"order": [6, 0, 5, 4, 8, 2, 9, 7, 1, 3], "transition": [[560, 0, 0, 0, 0, 241, 0, 0, 0, 0], [0, 720, 0, 81, 0, 0, 0, 0, 0, 0], [0, 0, 721, 0, 0, 0, 0, 0, 0, 80], [0, 0, 0, 665, 0, 0, 74, 0, 0, 0], [0, 0, 0, 0, 560, 0, 0, 0, 241, 0], [0, 0, 0, 0, 223, 516, 0, 0, 0, 0], [223, 0, 0, 0, 0, 0, 517, 0, 0, 0], [0, 80, 0, 0, 0, 0, 0, 720, 0, 0], [0, 0, 223, 0, 0, 0, 0, 0, 516, 0], [0, 0, 0, 0, 0, 0, 0, 74, 0, 665]], "changed": 1540, "training_rows": 7700}
- d32 split 1: {"order": [1, 8, 2, 9, 3, 4, 5, 7, 6, 0], "transition": [[720, 81, 0, 0, 0, 0, 0, 0, 0, 0], [0, 560, 0, 0, 0, 0, 0, 0, 241, 0], [0, 0, 560, 0, 0, 0, 0, 0, 0, 241], [0, 0, 0, 516, 223, 0, 0, 0, 0, 0], [0, 0, 0, 0, 721, 80, 0, 0, 0, 0], [0, 0, 0, 0, 0, 665, 0, 74, 0, 0], [74, 0, 0, 0, 0, 0, 666, 0, 0, 0], [0, 0, 0, 0, 0, 0, 80, 720, 0, 0], [0, 0, 223, 0, 0, 0, 0, 0, 516, 0], [0, 0, 0, 223, 0, 0, 0, 0, 0, 516]], "changed": 1540, "training_rows": 7700}
- d32 split 2: {"order": [5, 1, 8, 0, 2, 4, 7, 3, 9, 6], "transition": [[562, 0, 239, 0, 0, 0, 0, 0, 0, 0], [0, 562, 0, 0, 0, 0, 0, 0, 239, 0], [0, 0, 562, 0, 239, 0, 0, 0, 0, 0], [0, 0, 0, 665, 0, 0, 0, 0, 0, 74], [0, 0, 0, 0, 721, 0, 0, 80, 0, 0], [0, 221, 0, 0, 0, 518, 0, 0, 0, 0], [0, 0, 0, 0, 0, 74, 666, 0, 0, 0], [0, 0, 0, 80, 0, 0, 0, 720, 0, 0], [221, 0, 0, 0, 0, 0, 0, 0, 518, 0], [0, 0, 0, 0, 0, 0, 73, 0, 0, 666]], "changed": 1540, "training_rows": 7700}
- d46 split 0: {"order": [1, 0, 2], "transition": [[464, 0, 73], [218, 320, 0], [0, 156, 1003]], "changed": 447, "training_rows": 2234}
- d46 split 1: {"order": [0, 2, 1], "transition": [[319, 0, 218], [73, 465, 0], [0, 156, 1003]], "changed": 447, "training_rows": 2234}
- d46 split 2: {"order": [1, 2, 0], "transition": [[467, 73, 0], [0, 321, 218], [156, 0, 1002]], "changed": 447, "training_rows": 2237}
- d1462 split 0: {"order": [1, 0], "transition": [[478, 56], [136, 291]], "changed": 192, "training_rows": 961}
- d1462 split 1: {"order": [0, 1], "transition": [[382, 152], [40, 387]], "changed": 192, "training_rows": 961}
- d1462 split 2: {"order": [0, 1], "transition": [[382, 152], [40, 387]], "changed": 192, "training_rows": 961}
- d1475 split 0: {"order": [0, 1, 3, 2, 4, 5], "transition": [[493, 265, 0, 0, 0, 0], [0, 222, 0, 120, 0, 0], [0, 0, 464, 0, 61, 0], [0, 0, 152, 283, 0, 0], [0, 0, 0, 0, 389, 51], [208, 0, 0, 0, 0, 1578]], "changed": 857, "training_rows": 4286}
- d1475 split 1: {"order": [4, 1, 3, 5, 2, 0], "transition": [[657, 0, 0, 0, 96, 0], [0, 212, 0, 131, 0, 0], [67, 0, 457, 0, 0, 0], [0, 0, 0, 274, 0, 170], [0, 166, 0, 0, 268, 0], [0, 0, 228, 0, 0, 1563]], "changed": 858, "training_rows": 4289}
- d1475 split 2: {"order": [0, 2, 5, 1, 4, 3], "transition": [[574, 0, 187, 0, 0, 0], [0, 318, 0, 0, 28, 0], [0, 0, 396, 0, 0, 130], [36, 0, 0, 401, 0, 0], [0, 0, 0, 36, 399, 0], [0, 441, 0, 0, 0, 1346]], "changed": 858, "training_rows": 4292}
- d1486 split 0: {"order": [1, 0], "transition": [[2752, 247], [1853, 5649]], "changed": 2100, "training_rows": 10501}
- d1486 split 1: {"order": [0, 1], "transition": [[1854, 1145], [955, 6547]], "changed": 2100, "training_rows": 10501}
- d1486 split 2: {"order": [1, 0], "transition": [[2752, 247], [1854, 5650]], "changed": 2101, "training_rows": 10503}
- d1501 split 0: {"order": [7, 4, 6, 9, 5, 2, 0, 1, 3, 8], "transition": [[102, 11, 0, 0, 0, 0, 0, 0, 0, 0], [0, 98, 0, 11, 0, 0, 0, 0, 0, 0], [11, 0, 100, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 103, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 78, 0, 34, 0, 0, 0], [0, 0, 34, 0, 0, 78, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 79, 0, 0, 34], [0, 0, 0, 0, 34, 0, 0, 78, 0, 0], [0, 0, 0, 0, 0, 0, 0, 11, 102, 0], [0, 0, 0, 0, 0, 33, 0, 0, 0, 78]], "changed": 224, "training_rows": 1120}
- d1501 split 1: {"order": [4, 6, 3, 9, 8, 2, 7, 5, 1, 0], "transition": [[102, 0, 0, 0, 11, 0, 0, 0, 0, 0], [11, 98, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 100, 0, 0, 0, 0, 11, 0, 0], [0, 0, 0, 80, 0, 0, 0, 0, 0, 34], [0, 0, 0, 0, 78, 0, 34, 0, 0, 0], [0, 11, 0, 0, 0, 101, 0, 0, 0, 0], [0, 0, 0, 34, 0, 0, 79, 0, 0, 0], [0, 0, 0, 0, 0, 11, 0, 101, 0, 0], [0, 0, 34, 0, 0, 0, 0, 0, 79, 0], [0, 0, 0, 0, 0, 0, 0, 0, 33, 78]], "changed": 224, "training_rows": 1120}
- d1501 split 2: {"order": [0, 5, 3, 1, 2, 6, 9, 4, 8, 7], "transition": [[79, 0, 0, 0, 0, 34, 0, 0, 0, 0], [0, 76, 33, 0, 0, 0, 0, 0, 0, 0], [0, 0, 77, 0, 0, 0, 34, 0, 0, 0], [0, 34, 0, 80, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 101, 0, 0, 0, 11, 0], [0, 0, 0, 34, 0, 78, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 102, 0, 0, 11], [11, 0, 0, 0, 0, 0, 0, 101, 0, 0], [0, 0, 0, 0, 0, 0, 0, 11, 102, 0], [0, 0, 0, 0, 11, 0, 0, 0, 0, 100]], "changed": 224, "training_rows": 1120}
- d4534 split 0: {"order": [1, 0], "transition": [[3109, 325], [1223, 3085]], "changed": 1548, "training_rows": 7742}
- d4534 split 1: {"order": [1, 0], "transition": [[3124, 327], [1222, 3073]], "changed": 1549, "training_rows": 7746}
- d4534 split 2: {"order": [1, 0], "transition": [[3090, 322], [1226, 3103]], "changed": 1548, "training_rows": 7741}
- d23517 split 0: {"order": [1, 0], "transition": [[4652, 512], [1588, 3749]], "changed": 2100, "training_rows": 10501}
- d23517 split 1: {"order": [1, 0], "transition": [[4652, 512], [1588, 3749]], "changed": 2100, "training_rows": 10501}
- d23517 split 2: {"order": [1, 0], "transition": [[4652, 512], [1588, 3749]], "changed": 2100, "training_rows": 10501}
- d40499 split 0: {"order": [4, 3, 8, 6, 2, 1, 0, 10, 7, 5, 9], "transition": [[313, 0, 0, 0, 0, 0, 0, 0, 0, 0, 37], [37, 313, 0, 0, 0, 0, 0, 0, 0, 0, 0], [0, 110, 240, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 240, 0, 0, 0, 0, 110, 0, 0], [0, 0, 0, 110, 240, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 313, 0, 0, 0, 37, 0], [0, 0, 110, 0, 0, 0, 240, 0, 0, 0, 0], [0, 0, 0, 0, 0, 37, 0, 313, 0, 0, 0], [0, 0, 0, 0, 0, 0, 110, 0, 240, 0, 0], [0, 0, 0, 0, 36, 0, 0, 0, 0, 314, 0], [0, 0, 0, 0, 0, 0, 0, 36, 0, 0, 314]], "changed": 770, "training_rows": 3850}
- d40499 split 1: {"order": [4, 2, 7, 10, 0, 1, 5, 6, 8, 3, 9], "transition": [[240, 110, 0, 0, 0, 0, 0, 0, 0, 0, 0], [0, 313, 0, 0, 0, 37, 0, 0, 0, 0, 0], [0, 0, 240, 0, 0, 0, 0, 110, 0, 0, 0], [0, 0, 0, 313, 0, 0, 0, 0, 0, 37, 0], [0, 0, 110, 0, 240, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 313, 37, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 313, 0, 37, 0, 0], [0, 0, 0, 0, 0, 0, 0, 240, 0, 0, 110], [0, 0, 0, 36, 0, 0, 0, 0, 314, 0, 0], [0, 0, 0, 0, 36, 0, 0, 0, 0, 314, 0], [110, 0, 0, 0, 0, 0, 0, 0, 0, 0, 240]], "changed": 770, "training_rows": 3850}
- d40499 split 2: {"order": [4, 8, 6, 9, 0, 7, 1, 2, 5, 3, 10], "transition": [[240, 0, 0, 0, 0, 0, 0, 110, 0, 0, 0], [0, 313, 37, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 313, 0, 0, 37, 0, 0, 0, 0, 0], [0, 0, 0, 313, 0, 0, 0, 0, 0, 0, 37], [0, 0, 0, 0, 240, 0, 0, 0, 110, 0, 0], [0, 0, 0, 37, 0, 313, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 240, 0, 0, 110, 0], [0, 36, 0, 0, 0, 0, 0, 314, 0, 0, 0], [0, 0, 0, 0, 0, 0, 110, 0, 240, 0, 0], [110, 0, 0, 0, 0, 0, 0, 0, 0, 240, 0], [0, 0, 0, 0, 36, 0, 0, 0, 0, 0, 314]], "changed": 770, "training_rows": 3850}
- d40668 split 0: {"order": [2, 1, 0], "transition": [[935, 0, 88], [224, 2366, 0], [0, 1788, 5100]], "changed": 2100, "training_rows": 10501}
- d40668 split 1: {"order": [2, 1, 0], "transition": [[935, 0, 88], [224, 2366, 0], [0, 1788, 5100]], "changed": 2100, "training_rows": 10501}
- d40668 split 2: {"order": [2, 0, 1], "transition": [[935, 88, 0], [0, 2366, 224], [1788, 0, 5100]], "changed": 2100, "training_rows": 10501}
- d40975 split 0: {"order": [0, 1, 2, 3], "transition": [[163, 106, 0, 0], [0, 30, 19, 0], [0, 0, 736, 111], [6, 0, 0, 40]], "changed": 242, "training_rows": 1211}
- d40975 split 1: {"order": [0, 3, 1, 2], "transition": [[163, 0, 0, 106], [0, 42, 7, 0], [111, 0, 736, 0], [0, 18, 0, 28]], "changed": 242, "training_rows": 1211}
- d40975 split 2: {"order": [0, 3, 1, 2], "transition": [[163, 0, 0, 106], [0, 42, 7, 0], [111, 0, 736, 0], [0, 18, 0, 28]], "changed": 242, "training_rows": 1211}
- d40982 split 0: {"order": [6, 0, 1, 3, 2, 5, 4], "transition": [[181, 101, 0, 0, 0, 0, 0], [0, 25, 0, 14, 0, 0, 0], [0, 0, 241, 0, 0, 33, 0], [0, 0, 57, 415, 0, 0, 0], [0, 0, 0, 0, 98, 0, 13], [0, 0, 0, 0, 6, 45, 0], [48, 0, 0, 0, 0, 0, 85]], "changed": 272, "training_rows": 1362}
- d40982 split 1: {"order": [2, 4, 6, 1, 3, 0, 5], "transition": [[250, 0, 0, 0, 0, 32, 0], [0, 35, 0, 4, 0, 0, 0], [0, 0, 181, 0, 93, 0, 0], [54, 0, 0, 418, 0, 0, 0], [0, 0, 0, 0, 73, 0, 38], [0, 0, 6, 0, 0, 45, 0], [0, 45, 0, 0, 0, 0, 88]], "changed": 272, "training_rows": 1362}
- d40982 split 2: {"order": [0, 3, 2, 4, 5, 6, 1], "transition": [[215, 0, 0, 67, 0, 0, 0], [3, 36, 0, 0, 0, 0, 0], [0, 0, 209, 0, 65, 0, 0], [0, 0, 113, 359, 0, 0, 0], [0, 0, 0, 0, 102, 9, 0], [0, 0, 0, 0, 0, 47, 4], [0, 11, 0, 0, 0, 0, 122]], "changed": 272, "training_rows": 1362}
- d40984 split 0: {"order": [5, 2, 4, 3, 0, 6, 1], "transition": [[206, 0, 0, 0, 0, 0, 25], [0, 206, 0, 0, 0, 25, 0], [0, 0, 158, 0, 75, 0, 0], [25, 0, 0, 206, 0, 0, 0], [0, 0, 0, 75, 156, 0, 0], [0, 0, 74, 0, 0, 157, 0], [0, 25, 0, 0, 0, 0, 205]], "changed": 324, "training_rows": 1618}
- d40984 split 1: {"order": [6, 4, 3, 1, 0, 5, 2], "transition": [[206, 0, 0, 0, 0, 25, 0], [25, 206, 0, 0, 0, 0, 0], [0, 0, 211, 0, 0, 0, 25], [0, 74, 0, 157, 0, 0, 0], [0, 0, 0, 74, 157, 0, 0], [0, 0, 25, 0, 0, 206, 0], [0, 0, 0, 0, 81, 0, 172]], "changed": 329, "training_rows": 1644}
- d40984 split 2: {"order": [5, 1, 0, 4, 6, 3, 2], "transition": [[156, 0, 0, 0, 75, 0, 0], [75, 156, 0, 0, 0, 0, 0], [0, 0, 203, 0, 0, 24, 0], [0, 0, 25, 206, 0, 0, 0], [0, 0, 0, 0, 206, 0, 25], [0, 75, 0, 0, 0, 156, 0], [0, 0, 0, 25, 0, 0, 211]], "changed": 324, "training_rows": 1618}
- d41027 split 0: {"order": [2, 0, 1], "transition": [[3664, 399, 0], [0, 908, 99], [1602, 0, 3829]], "changed": 2100, "training_rows": 10501}
- d41027 split 1: {"order": [1, 0, 2], "transition": [[3195, 0, 868], [72, 935, 0], [0, 1160, 4271]], "changed": 2100, "training_rows": 10501}
- d41027 split 2: {"order": [1, 0, 2], "transition": [[3195, 0, 868], [72, 935, 0], [0, 1160, 4271]], "changed": 2100, "training_rows": 10501}
- d44089 split 0: {"order": [0, 1], "transition": [[3679, 1576], [524, 4722]], "changed": 2100, "training_rows": 10501}
- d44089 split 1: {"order": [0, 1], "transition": [[3679, 1576], [524, 4722]], "changed": 2100, "training_rows": 10501}
- d44089 split 2: {"order": [0, 1], "transition": [[3679, 1576], [524, 4722]], "changed": 2100, "training_rows": 10501}
- d44122 split 0: {"order": [0, 1], "transition": [[2470, 1059], [353, 3176]], "changed": 1412, "training_rows": 7058}
- d44122 split 1: {"order": [0, 1], "transition": [[2470, 1059], [353, 3176]], "changed": 1412, "training_rows": 7058}
- d44122 split 2: {"order": [0, 1], "transition": [[2470, 1059], [353, 3176]], "changed": 1412, "training_rows": 7058}
- d44123 split 0: {"order": [1, 0], "transition": [[4249, 472], [1416, 3305]], "changed": 1888, "training_rows": 9442}
- d44123 split 1: {"order": [0, 1], "transition": [[3305, 1416], [472, 4249]], "changed": 1888, "training_rows": 9442}
- d44123 split 2: {"order": [1, 0], "transition": [[4249, 472], [1416, 3305]], "changed": 1888, "training_rows": 9442}
- d44125 split 0: {"order": [0, 1], "transition": [[3277, 1405], [468, 4214]], "changed": 1873, "training_rows": 9364}
- d44125 split 1: {"order": [1, 0], "transition": [[4214, 468], [1405, 3277]], "changed": 1873, "training_rows": 9364}
- d44125 split 2: {"order": [0, 1], "transition": [[3277, 1405], [468, 4214]], "changed": 1873, "training_rows": 9364}
- d44128 split 0: {"order": [1, 0], "transition": [[4709, 522], [1578, 3692]], "changed": 2100, "training_rows": 10501}
- d44128 split 1: {"order": [0, 1], "transition": [[3655, 1572], [528, 4746]], "changed": 2100, "training_rows": 10501}
- d44128 split 2: {"order": [0, 1], "transition": [[3655, 1572], [528, 4746]], "changed": 2100, "training_rows": 10501}
- d45020 split 0: {"order": [1, 0], "transition": [[4181, 465], [1393, 3252]], "changed": 1858, "training_rows": 9291}
- d45020 split 1: {"order": [0, 1], "transition": [[3248, 1393], [465, 4185]], "changed": 1858, "training_rows": 9291}
- d45020 split 2: {"order": [0, 1], "transition": [[3252, 1393], [465, 4181]], "changed": 1858, "training_rows": 9291}
- d45021 split 0: {"order": [1, 0], "transition": [[4741, 528], [1572, 3660]], "changed": 2100, "training_rows": 10501}
- d45021 split 1: {"order": [1, 0], "transition": [[4741, 528], [1572, 3660]], "changed": 2100, "training_rows": 10501}
- d45021 split 2: {"order": [1, 0], "transition": [[4741, 528], [1572, 3660]], "changed": 2100, "training_rows": 10501}
- d45022 split 0: {"order": [0, 1], "transition": [[3697, 1579], [521, 4704]], "changed": 2100, "training_rows": 10501}
- d45022 split 1: {"order": [1, 0], "transition": [[4721, 524], [1576, 3680]], "changed": 2100, "training_rows": 10501}
- d45022 split 2: {"order": [0, 1], "transition": [[3693, 1579], [522, 4709]], "changed": 2101, "training_rows": 10503}
- d45026 split 0: {"order": [0, 1], "transition": [[2383, 1038], [362, 3218]], "changed": 1400, "training_rows": 7001}
- d45026 split 1: {"order": [1, 0], "transition": [[3083, 338], [1062, 2518]], "changed": 1400, "training_rows": 7001}
- d45026 split 2: {"order": [1, 0], "transition": [[3307, 379], [1021, 2294]], "changed": 1400, "training_rows": 7001}
- d45028 split 0: {"order": [0, 1], "transition": [[3659, 1572], [528, 4742]], "changed": 2100, "training_rows": 10501}
- d45028 split 1: {"order": [0, 1], "transition": [[3659, 1572], [528, 4742]], "changed": 2100, "training_rows": 10501}
- d45028 split 2: {"order": [0, 1], "transition": [[3659, 1572], [528, 4742]], "changed": 2100, "training_rows": 10501}
- d45035 split 0: {"order": [0, 1], "transition": [[3621, 1565], [535, 4780]], "changed": 2100, "training_rows": 10501}
- d45035 split 1: {"order": [0, 1], "transition": [[3621, 1565], [535, 4780]], "changed": 2100, "training_rows": 10501}
- d45035 split 2: {"order": [0, 1], "transition": [[3621, 1565], [535, 4780]], "changed": 2100, "training_rows": 10501}
