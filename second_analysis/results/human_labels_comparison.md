# CIFAR-10N: the locked analysis against the second analysis

Every value of the locked files was compared with the value of the second analysis: measured values within a relative 1e-9, counts, choices, and names exactly, and the numbers of `results.md` at the printed digits.
The number of the attempt and the names of jobs and nodes stand only in the locked files and were not compared; the public files leave out the jobs and nodes.

## Clean labels and first label

| File of the locked analysis | Kind | Compared | Equal | Different |
|---|---|---:|---:|---:|
| scores.json | measured | 1026 | 1026 | 0 |
| scores.json | exact | 1682 | 1682 | 0 |
| results.json | measured | 1316 | 1316 | 0 |
| results.json | exact | 554 | 554 | 0 |
| results.md | exact | 29 | 29 | 0 |
| results.md | printed | 278 | 278 | 0 |
| all | | 4885 | 4885 | 0 |

Choices of the experiment (`decisions.json`), compared by the second analysis itself: 678, different 0.

Largest relative difference of the measured values that count as equal (above 1e-9 in size): 3.7e-12.

Differences: none.

## Worst label

| File of the locked analysis | Kind | Compared | Equal | Different |
|---|---|---:|---:|---:|
| scores.json | measured | 513 | 513 | 0 |
| scores.json | exact | 850 | 850 | 0 |
| results.json | measured | 658 | 658 | 0 |
| results.json | exact | 205 | 205 | 0 |
| results.md | exact | 17 | 17 | 0 |
| results.md | printed | 139 | 139 | 0 |
| all | | 2382 | 2382 | 0 |

Choices of the experiment (`decisions.json`), compared by the second analysis itself: 344, different 0.

Largest relative difference of the measured values that count as equal (above 1e-9 in size): 5.9e-13.

Differences: none.
