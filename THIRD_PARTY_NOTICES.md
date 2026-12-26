# Code and data by others

The MIT license of this repository covers the original code and the original result files. It does not replace the licenses below.

## Data

Eight processed data sets of the earlier experiments keep the license CC BY 4.0 of their sources; [DATA.md](DATA.md) names creators, links, and changes. The data of the main experiment, Phoneme, Fashion-MNIST, CIFAR-10, CIFAR-10N, and the Electricity stream are not redistributed.

## Code in this repository

| Folder | Content | License |
|---|---|---|
| `src/tuning/vendor/pytorch_cpr/` | Constrained Parameter Regularization (CPR), unmodified files of the official implementation | Apache License 2.0, `src/tuning/vendor/CPR_LICENSE` |
| `protocol_code/vendor/adamp/` | adamp 0.3.0, unmodified files of the official source distribution | MIT, `protocol_code/vendor/adamp/LICENSE` |

A subclass in `src/tuning/core.py` adapts a renamed method of PyTorch for CPR and does not change its arithmetic.

## Packages that you install

Python, PyTorch, torchvision, NumPy, SciPy, pandas, scikit-learn, matplotlib, psutil, and Pillow are not copied here. Obtain them from their official sources under their own licenses.
