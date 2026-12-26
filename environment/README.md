# Software environments

| Experiment (code in Table 3) | Python | PyTorch | NumPy | Files |
|---|---|---|---|---|
| Main experiment, robustness settings, repeats (V1) | 3.12.12 | 2.11.0 (CPU) | 2.3.5 | `requirements-main-cpu.txt`, `cpu_container.def` |
| CIFAR-10N (V1) | 3.12.12 | 2.11.0 with CUDA 12.6 | 2.3.5 | `requirements-main-gpu.txt`, `gpu_container.def` |
| Equal-budget factorial, rate by strength grid (V2) | 3.12.3 | 2.8.0 | 1.26.4 | `../config/observed_training_environments.json` (factorial) |
| Validation search (V3) | 3.12.3 | 2.12.0 | 2.4.6 | `../config/observed_training_environments.json` |
| 18-task comparison and Fashion-MNIST, first run; first six-task study; streams (V4) | 3.12.12 | 2.5.1 | 2.4.6 | no list of packages |
| 18-task comparison, second run (V5) | 3.12.12 | 2.11.0 | 2.5.2 | no list of packages |
| Fashion-MNIST, second run (V5) | 3.12.12 | 2.11.0 | not recorded | no list of packages |
| Analysis of the earlier experiments (`reproduce.py`) | 3.12 | not needed | 2.5.2 | `../requirements-analysis.txt` |
| Programs in `scripts/` | 3.12 | not needed | only `make_run_tables.py` | matplotlib for `plot_main_figures.py` |

The requirement files are the output of `pip freeze` in the two containers. The CPU build of PyTorch comes from its own index:

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple -r requirements-main-cpu.txt
```

The two `.def` files are Apptainer recipes with the same base image and the same install commands that were used to build the containers of the study. The containers themselves are not here. Their SHA-256 values are in `../protocol_code/configs/container.sha256`. A container that you build has another value, because the build stores times.

The main experiment ran on processors of the type Intel Xeon Platinum 8480+, and CIFAR-10N on graphics processors of the type Tesla V100 with 16 GB.
