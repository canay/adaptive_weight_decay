# Data: sources, licenses, and checksums

## Main experiment: 28 data sets from OpenML

No data file of the main experiment is in this repository. `data/main_experiment/data_sets.csv` lists, for every data set, the OpenML identifier and version, the address, the license that OpenML names, the MD5 checksum of the data file in the OpenML description, the target, the dropped columns, and the sizes after the preparation. `protocol_code/configs/datasets.json` is the locked list that the programs read. The files are public and need no account. They were downloaded on 21 December 2026, after the protocol was locked, and every file had the checksum of its description. No data set was excluded.

`protocol_code/src/data.py` downloads and prepares the sets (REPRODUCE.md, level 4). It checks the checksum, the version, the target, the number of rows and classes, and the names of the columns, draws the sample, the splits, and the wrong labels from fixed seeds, and writes separate files for training and test rows. `data/main_experiment/prepared_files.json` is the manifest of the prepared files of the study. The checksums of its `.npz` files depend on the time of writing, because the ZIP format stores it, so your files will have other checksums with the same arrays. To check your preparation, compare the sizes in `data_sets.csv` with the lines that the program prints.

OpenML names no license for credit (44089), heloc (45026), and california (45028). Seven sets hold related rows, for example from the same writer or image, that no column marks (column `related_rows`). The way from 96 entries of three OpenML suites to the 28 sets is in `results/paper_tables/screening_of_the_data_sets.csv` and in Appendix B of the protocol.

## Human labels: CIFAR-10 and CIFAR-10N

Neither the images nor the labels are redistributed. Download both files yourself and give their paths to `protocol_code/cifar/cifar_data.py` with `--images` and `--labels` (REPRODUCE.md, level 5). The program refuses an image archive with another MD5 checksum than the published one. It writes the SHA-256 of both files into `MANIFEST.json`, where you can compare them with the table.

| File | Source | SHA-256 |
|---|---|---|
| `cifar-10-python.tar.gz` | https://www.cs.toronto.edu/~kriz/cifar.html | 6d958be074577803d12ecdefd02955f39262c83c16fe9348329d7fe0b5c001ce |
| `CIFAR-10_human.pt` | https://github.com/UCSC-REAL/cifar-10-100n (labels under CC BY-NC 4.0) | 873e69c39cb9b5e97fb6bae2d60bb59b38a5cbc31d2b868f7903dcb2b9dd2310 |

`protocol_code/cifar/cifar_data.py` checks that the clean labels of both files are equal and that the shares of wrong labels are the published ones. `data/human_labels/prepared_files.json` is the manifest of the prepared files. The result files in `results/human_labels/` hold counts and means only. The stored logits and predictions of single images are not here, because their file also holds the noisy labels.

## Earlier experiments: processed inputs under CC BY 4.0

The NPZ files in `data/`, `data/factorial/`, and `data/tuning/` are processed benchmark inputs. They keep the licenses of their sources and are **not** covered by the MIT license of this repository. The records were checked on 19 September 2026. These sources use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the credit, the links, and this note on the changes when you pass the files on. No creator of a source endorses this study.

| Input | Credit and record | Obtained from |
|---|---|---|
| Adult | B. Becker and R. Kohavi, [Adult](https://doi.org/10.24432/C5XW20) | OpenML 1590 |
| Bank | S. Moro, P. Rita, and P. Cortez, [Bank Marketing](https://doi.org/10.24432/C5K306) | OpenML 1461 |
| Digits | E. Alpaydin and C. Kaynak, [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49) | scikit-learn `load_digits` |
| Spambase | M. Hopkins, E. Reeber, G. Forman, and J. Suermondt, [Spambase](https://doi.org/10.24432/C53G6X) | OpenML 44 |
| QSAR | K. Mansouri, T. Ringsted, D. Ballabio, R. Todeschini, and V. Consonni, [QSAR biodegradation](https://doi.org/10.24432/C5H60M) | OpenML 1494 |
| Waveform | L. Breiman and C. J. Stone, [Waveform Database Generator v2](https://doi.org/10.24432/C56014) | OpenML 60 |
| MFeat | R. Duin, [Multiple Features](https://doi.org/10.24432/C5HC70) | OpenML 16, Karhunen subset |
| Satimage | A. Srinivasan, [Statlog Landsat Satellite](https://doi.org/10.24432/C55887) | OpenML 182 |

Changes to the sources:

- `data/adult.npz` and `data/bank_marketing.npz` hold encoded samples with 10,500 training and 4,500 test rows. Categories were encoded and columns scaled with the training rows.
- `data/digits.npz` holds the images and labels. The programs divide the pixels by 16, split the rows 70 to 30 with seed 0, and scale with the training rows.
- `data/factorial/*_full.npz` holds the complete clean arrays of the tasks. The factorial and the rate by strength grid draw their samples, wrong labels, and scaling from them.
- `data/tuning/` holds training and test arrays in separate files, and the `*_partition.json` files hold the rows for development and validation and the seeds of the noise.
- `data/ARRAY_IDENTITIES.json` gives shape, type, and SHA-256 of every array, and `data/INPUT_LINEAGE.json` the origin of every input. The checksum of an NPZ file can change with the ZIP version although its arrays are equal.

## Earlier experiments: inputs that are not redistributed

- **Phoneme** ([OpenML 1489](https://www.openml.org/d/1489)). OpenML gives the license only as "Public". The repository holds results, row numbers, and checksums, but no features or labels. Read the terms of the source, then run `python prepare_phoneme.py --download` (needs scikit-learn 1.9.0). It stops if an array differs from the one that was used.
- **Fashion-MNIST.** Obtain it from [Zalando Research](https://github.com/zalandoresearch/fashion-mnist), which gives checksums and the MIT license.
- **Electricity stream.** `src/predecessor/run_streaming_drift.py` names its OpenML source and holds the generators of the two synthetic streams.
