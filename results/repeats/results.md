# Repeats of archived experiments (protocol Section 16)

Units: 65 of 65; runs stored as records: 8587; trainings: 8657 (the development trainings inside the archived table program are not stored). 

## 1. Repeated and archived runs

| source | runs | without archived run | same state | identical inputs | identical initial weights | identical final weights | identical accuracy | mean gap | mean absolute gap | largest gap | mean ece gap | largest ece gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| archived_choice (search) | 540 | 0 | 540 | 540 | 540 | 0 | 335 | 0.004 | 0.096 | 4.556 | 0.019 | 2.301 |
| breadth (adult) | 60 | 0 | 60 |  |  |  | 27 | -0.074 | 0.165 | 1.111 | -0.003 | 1.549 |
| breadth, other preprocessing (diagnosis) (fashion) | 18 | 0 | 18 |  |  |  | 0 | 0.156 | 0.778 | 2.000 | -0.073 | 1.564 |
| development (search) | 4428 | 0 | 4428 | 4428 | 4428 | 0 | 2633 | 0.019 | 0.201 | 13.029 | 0.002 | 21.059 |
| factorial (factorial) | 2520 | 0 | 2520 | 2520 | 2520 | 0 | 1358 | 0.000 | 0.155 | 4.089 | 0.004 | 3.499 |
| fashion (fashion) | 48 | 0 | 48 |  |  |  | 0 | -0.108 | 0.778 | 2.675 | 0.271 | 2.113 |
| own_choice (search) | 153 | 153 | 0 |  |  |  | 0 |  |  |  |  |  |
| stream (stream) | 40 | 0 | 40 |  |  |  | 5 | -0.170 | 0.684 | 2.152 |  |  |
| strong (adult) | 45 | 0 | 45 |  |  |  | 14 | -0.062 | 0.257 | 1.111 | -0.015 | 1.549 |
| table (adult) | 195 | 0 | 195 |  |  |  | 82 | -0.026 | 0.254 | 2.044 | -0.014 | 2.590 |
| table (table) | 200 | 0 | 200 |  |  |  | 145 | -0.014 | 0.049 | 0.933 | -0.009 | 0.678 |

### Factorial experiment

| version | mean interaction (points) | 95% interval | p | difference | stop |
|---|---|---|---|---|---|
| archive | 4.059 | 2.44 to 5.90 | 0.0039 |  |  |
| repeat | 4.050 | 2.44 to 5.90 | 0.0039 | -0.008 |  |

| comparison (E1) | archive, points | Holm p | passed | repeat, points | Holm p | passed |
|---|---|---|---|---|---|---|
| A minus AdaDecay | 0.882 | 0.3438 | False | 0.797 | 0.3867 | False |
| A minus AWD | 4.448 | 0.0312 | True | 4.452 | 0.0312 | True |
| A minus SWD | 3.902 | 0.0312 | True | 3.841 | 0.0312 | True |
| A minus CWD | 3.077 | 0.0312 | True | 3.012 | 0.0312 | True |
| B minus AdaDecay | 2.845 | 0.0312 | True | 2.847 | 0.0312 | True |
| B minus AWD | 6.411 | 0.0312 | True | 6.502 | 0.0312 | True |
| B minus SWD | 5.865 | 0.0312 | True | 5.891 | 0.0312 | True |
| B minus CWD | 5.040 | 0.0312 | True | 5.062 | 0.0312 | True |

| comparison (E2) | archive, points | Holm p | passed | repeat, points | Holm p | passed |
|---|---|---|---|---|---|---|
| A: online minus replayed path | 0.026 | 0.9297 | False | -0.022 | 0.5625 | False |
| B: online minus replayed path | -0.017 | 0.9297 | False | -0.003 | 0.9219 | False |

The archived comparisons follow again from the archived runs: True

### Search experiment

| version | mean interaction (points) | 95% interval | p | difference | stop |
|---|---|---|---|---|---|
| archive | -0.164 | -0.40 to 0.06 | 0.2188 |  |  |
| repeat archived choice | -0.229 | -0.50 to 0.02 | 0.1719 | -0.065 |  |
| repeat own choice | -0.016 | -0.40 to 0.39 | 0.9180 | 0.148 |  |

| comparison (E4) | archive, points | Holm p | passed | repeat archived choice, points | Holm p | passed | repeat own choice, points | Holm p | passed |
|---|---|---|---|---|---|---|---|---|---|
| A minus AdaDecay | -0.756 | 1.0000 | False | -0.744 | 1.0000 | False | -0.989 | 0.8438 | False |
| A minus AWD | -0.115 | 1.0000 | False | -0.134 | 1.0000 | False | 0.374 | 1.0000 | False |
| A minus SWD | -0.439 | 1.0000 | False | -0.505 | 1.0000 | False | -0.219 | 1.0000 | False |
| A minus CWD | 0.068 | 1.0000 | False | -0.017 | 1.0000 | False | -0.035 | 1.0000 | False |
| A minus CPR | -0.186 | 1.0000 | False | -0.190 | 1.0000 | False | -0.190 | 1.0000 | False |
| A minus constant 1 | -0.330 | 1.0000 | False | -0.336 | 1.0000 | False | -0.412 | 1.0000 | False |
| B minus AdaDecay | -0.463 | 1.0000 | False | -0.502 | 1.0000 | False | -0.587 | 0.8984 | False |
| B minus AWD | 0.178 | 1.0000 | False | 0.109 | 1.0000 | False | 0.776 | 0.8594 | False |
| B minus SWD | -0.147 | 1.0000 | False | -0.262 | 1.0000 | False | 0.183 | 1.0000 | False |
| B minus CWD | 0.361 | 1.0000 | False | 0.226 | 1.0000 | False | 0.367 | 1.0000 | False |
| B minus CPR | 0.106 | 1.0000 | False | 0.053 | 1.0000 | False | 0.211 | 1.0000 | False |
| B minus constant 1 | -0.038 | 1.0000 | False | -0.093 | 1.0000 | False | -0.010 | 1.0000 | False |

Changed selections: 51 of 180: adult__n0__cpr_all, adult__n0__cpr_native, adult__n0__ctrlA, adult__n0__cwd, adult__n0__fixed1, adult__n20__adadecay, adult__n20__awd, adult__n20__cpr_all, adult__n20__cpr_native, adult__n20__ctrlA, adult__n20__ctrlB, adult__n20__swd, bank__n0__adadecay, bank__n0__cpr_all, bank__n0__cpr_native, bank__n0__ctrlA, bank__n0__ctrlB, bank__n20__adadecay, bank__n20__cpr_all, bank__n20__cpr_native, bank__n20__ctrlA, bank__n20__ctrlB, bank__n20__swd, phoneme__n0__adadecay, phoneme__n0__cpr_all, phoneme__n0__ctrlA, phoneme__n0__ctrlB, phoneme__n0__cwd, phoneme__n0__fixed1, phoneme__n0__swd, phoneme__n20__cpr_native, phoneme__n20__ctrlB, satimage__n0__awd, satimage__n0__cpr_native, satimage__n0__ctrlA, satimage__n0__ctrlB, satimage__n0__cwd, satimage__n0__fixed1, satimage__n0__swd, satimage__n20__awd, satimage__n20__cwd, satimage__n20__fixed1, satimage__n20__none, satimage__n20__swd, spambase__n0__adadecay, spambase__n0__swd, spambase__n20__cpr_all, spambase__n20__ctrlA, spambase__n20__cwd, waveform__n0__ctrlA, waveform__n20__ctrlA

The archived comparisons follow again from the archived runs: True

## 2. Calibration

Points: accuracy, confidence, over (confidence minus accuracy), calibration error, agreements and gaps. cross: temperature from the other half of the test rows (diagnosis). held: temperature from the held-out part of the development run.

### factorial

| group | runs | accuracy | confidence | over | logit scale | NLL | ECE | T cross | NLL cross | ECE cross | train | train, correct rows | wrong label learned | true label on wrong rows | gap | gap expected |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| noise 0 / no decay | 90 | 88.82 | 94.61 | 5.79 | 10.02 | 0.48 | 6.31 | 2.41 | 0.28 | 2.29 | 96.56 | 96.56 |  |  | 7.74 | 0.00 |
| noise 0 / constant 1 | 90 | 88.89 | 90.52 | 1.63 | 3.74 | 0.29 | 3.86 | 1.18 | 0.27 | 1.99 | 93.94 | 93.94 |  |  | 5.05 | 0.00 |
| noise 0 / A | 90 | 88.96 | 89.27 | 0.31 | 3.62 | 0.31 | 4.92 | 1.12 | 0.27 | 1.94 | 94.16 | 94.16 |  |  | 5.20 | 0.00 |
| noise 0 / B | 90 | 88.09 | 84.59 | -3.50 | 2.18 | 0.31 | 5.71 | 0.83 | 0.28 | 2.02 | 91.31 | 91.31 |  |  | 3.22 | 0.00 |
| noise 0 / AdaDecay | 90 | 88.83 | 90.88 | 2.05 | 4.76 | 0.31 | 4.09 | 1.28 | 0.28 | 2.30 | 94.20 | 94.20 |  |  | 5.37 | 0.00 |
| noise 0 / AWD | 90 | 88.83 | 94.59 | 5.77 | 10.15 | 0.48 | 6.25 | 2.42 | 0.28 | 2.27 | 96.56 | 96.56 |  |  | 7.74 | 0.00 |
| noise 0 / SWD | 90 | 88.88 | 94.03 | 5.15 | 8.24 | 0.42 | 5.72 | 2.07 | 0.28 | 2.25 | 96.28 | 96.28 |  |  | 7.40 | 0.00 |
| noise 0 / CWD | 90 | 89.04 | 93.03 | 3.99 | 6.31 | 0.35 | 4.77 | 1.67 | 0.27 | 2.28 | 95.39 | 95.39 |  |  | 6.34 | 0.00 |
| noise 0.2 / no decay | 90 | 80.06 | 81.31 | 1.25 | 2.64 | 0.70 | 10.85 | 1.46 | 0.53 | 5.10 | 86.55 | 94.56 | 53.98 | 44.01 | 6.49 | -13.06 |
| noise 0.2 / constant 1 | 90 | 83.91 | 74.45 | -9.46 | 1.32 | 0.49 | 11.71 | 0.68 | 0.42 | 3.48 | 80.26 | 92.23 | 31.72 | 65.36 | -3.65 | -14.34 |
| noise 0.2 / A | 90 | 84.70 | 72.70 | -11.99 | 1.16 | 0.49 | 13.51 | 0.64 | 0.39 | 3.46 | 79.42 | 92.58 | 25.99 | 70.70 | -5.28 | -14.48 |
| noise 0.2 / B | 90 | 85.89 | 68.79 | -17.10 | 0.90 | 0.50 | 17.65 | 0.48 | 0.36 | 2.87 | 76.22 | 90.87 | 16.76 | 79.58 | -9.66 | -14.92 |
| noise 0.2 / AdaDecay | 90 | 83.78 | 75.09 | -8.69 | 1.53 | 0.50 | 11.24 | 0.72 | 0.44 | 3.84 | 80.77 | 92.51 | 33.17 | 63.92 | -3.01 | -14.31 |
| noise 0.2 / AWD | 90 | 80.12 | 81.37 | 1.26 | 2.63 | 0.70 | 10.90 | 1.46 | 0.53 | 5.14 | 86.49 | 94.50 | 53.91 | 44.10 | 6.37 | -13.07 |
| noise 0.2 / SWD | 90 | 80.78 | 80.51 | -0.27 | 2.39 | 0.65 | 10.44 | 1.30 | 0.52 | 4.98 | 85.86 | 94.31 | 51.50 | 46.44 | 5.08 | -13.30 |
| noise 0.2 / CWD | 90 | 81.77 | 78.39 | -3.38 | 1.90 | 0.56 | 10.04 | 1.00 | 0.49 | 4.22 | 83.87 | 93.45 | 44.99 | 52.75 | 2.09 | -13.67 |

### factorial interaction

| measure | interaction | 95% interval | p |
|---|---|---|---|
| accuracy | 4.050 | 2.440 to 5.901 | 0.0039 |
| over | -5.940 | -9.612 to -2.640 | 0.0156 |
| scale | 3.378 | 1.967 to 4.929 | 0.0039 |
| nll | -0.025 | -0.076 to 0.023 | 0.3711 |
| ece | 4.813 | 2.522 to 7.641 | 0.0039 |
| nll_cross | -0.113 | -0.186 to -0.050 | 0.0039 |
| ece_cross | -1.080 | -1.817 to -0.434 | 0.0156 |

### search

| group | runs | accuracy | confidence | over | logit scale | NLL | ECE | T cross | NLL cross | ECE cross | T held | NLL held | ECE held | T held, clean labels | ECE held, clean labels | train | train, correct rows | wrong label learned | true label on wrong rows | gap | gap expected |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| noise 0 / constant 1 | 27 | 90.14 | 91.37 | 1.23 | 4.78 | 0.25 | 2.82 | 1.18 | 0.24 | 1.58 | 1.22 | 0.24 | 2.15 | 1.22 | 2.15 | 93.18 | 93.18 |  |  | 3.04 | 0.00 |
| noise 0 / A | 27 | 90.02 | 91.39 | 1.37 | 4.06 | 0.25 | 2.98 | 1.16 | 0.24 | 1.53 | 1.19 | 0.24 | 2.11 | 1.19 | 2.11 | 93.65 | 93.65 |  |  | 3.64 | 0.00 |
| noise 0 / B | 27 | 89.97 | 90.46 | 0.50 | 3.67 | 0.25 | 2.83 | 1.05 | 0.25 | 1.72 | 1.03 | 0.25 | 2.16 | 1.03 | 2.16 | 92.77 | 92.77 |  |  | 2.80 | 0.00 |
| noise 0 / AdaDecay | 27 | 89.78 | 89.24 | -0.54 | 4.23 | 0.28 | 4.26 | 1.09 | 0.26 | 1.55 | 1.08 | 0.26 | 2.46 | 1.08 | 2.46 | 92.64 | 92.64 |  |  | 2.86 | 0.00 |
| noise 0 / AWD | 27 | 90.21 | 91.30 | 1.09 | 4.31 | 0.25 | 2.58 | 1.19 | 0.24 | 1.52 | 1.23 | 0.24 | 1.96 | 1.23 | 1.96 | 93.23 | 93.23 |  |  | 3.02 | 0.00 |
| noise 0 / SWD | 27 | 90.13 | 91.22 | 1.09 | 6.24 | 0.27 | 3.09 | 1.24 | 0.25 | 1.69 | 1.27 | 0.25 | 2.10 | 1.27 | 2.10 | 93.16 | 93.16 |  |  | 3.03 | 0.00 |
| noise 0 / CWD | 27 | 90.03 | 91.51 | 1.48 | 4.62 | 0.25 | 2.34 | 1.20 | 0.24 | 1.60 | 1.18 | 0.24 | 2.13 | 1.18 | 2.13 | 93.15 | 93.15 |  |  | 3.11 | 0.00 |
| noise 0 / CPR | 27 | 90.02 | 90.94 | 0.92 | 3.72 | 0.25 | 2.84 | 1.08 | 0.24 | 1.65 | 1.09 | 0.24 | 2.09 | 1.09 | 2.09 | 93.48 | 93.48 |  |  | 3.47 | 0.00 |
| noise 0 / CPR, all parameters | 27 | 90.02 | 90.25 | 0.23 | 3.48 | 0.25 | 2.79 | 1.03 | 0.24 | 1.65 | 1.02 | 0.24 | 2.05 | 1.02 | 2.05 | 92.91 | 92.91 |  |  | 2.90 | 0.00 |
| noise 0 / no decay | 27 | 89.76 | 92.87 | 3.11 | 5.72 | 0.27 | 3.66 | 1.51 | 0.25 | 1.54 | 1.65 | 0.25 | 2.62 | 1.65 | 2.62 | 94.32 | 94.32 |  |  | 4.56 | 0.00 |
| noise 0.2 / constant 1 | 27 | 87.96 | 69.33 | -18.62 | 0.83 | 0.46 | 18.75 | 0.41 | 0.32 | 2.26 | 1.02 | 0.47 | 19.36 | 0.42 | 3.24 | 75.19 | 90.62 | 11.01 | 86.27 | -12.77 | -15.29 |
| noise 0.2 / A | 27 | 87.49 | 71.48 | -16.02 | 0.93 | 0.45 | 16.28 | 0.48 | 0.33 | 2.36 | 1.16 | 0.47 | 18.92 | 0.48 | 2.92 | 76.04 | 91.20 | 12.94 | 84.10 | -11.45 | -15.11 |
| noise 0.2 / B | 27 | 87.69 | 69.65 | -18.04 | 0.87 | 0.47 | 18.30 | 0.45 | 0.32 | 2.22 | 1.10 | 0.47 | 18.85 | 0.45 | 2.92 | 75.58 | 90.83 | 12.20 | 84.65 | -12.11 | -15.19 |
| noise 0.2 / AdaDecay | 27 | 88.00 | 69.54 | -18.46 | 0.84 | 0.46 | 18.56 | 0.40 | 0.31 | 1.93 | 1.00 | 0.47 | 19.14 | 0.42 | 3.08 | 75.37 | 90.77 | 11.32 | 86.01 | -12.63 | -15.29 |
| noise 0.2 / AWD | 27 | 87.83 | 70.77 | -17.05 | 0.88 | 0.45 | 17.22 | 0.43 | 0.31 | 2.20 | 1.04 | 0.47 | 18.87 | 0.42 | 2.69 | 75.55 | 90.95 | 11.57 | 85.71 | -12.27 | -15.25 |
| noise 0.2 / SWD | 27 | 88.11 | 69.14 | -18.98 | 0.84 | 0.47 | 19.08 | 0.40 | 0.31 | 2.48 | 1.01 | 0.47 | 19.58 | 0.41 | 3.31 | 75.07 | 90.58 | 10.60 | 86.45 | -13.04 | -15.34 |
| noise 0.2 / CWD | 27 | 87.53 | 72.40 | -15.13 | 0.95 | 0.43 | 15.31 | 0.48 | 0.32 | 2.30 | 1.19 | 0.48 | 19.48 | 0.50 | 2.81 | 76.10 | 91.28 | 12.98 | 84.29 | -11.42 | -15.12 |
| noise 0.2 / CPR | 27 | 87.68 | 71.39 | -16.29 | 0.92 | 0.45 | 16.49 | 0.47 | 0.32 | 2.23 | 1.14 | 0.47 | 18.98 | 0.48 | 2.79 | 75.98 | 91.20 | 12.70 | 84.37 | -11.70 | -15.19 |
| noise 0.2 / CPR, all parameters | 27 | 87.35 | 70.34 | -17.01 | 0.90 | 0.47 | 17.23 | 0.46 | 0.33 | 2.32 | 1.12 | 0.47 | 18.86 | 0.46 | 3.07 | 75.69 | 90.89 | 12.46 | 84.45 | -11.66 | -15.08 |
| noise 0.2 / no decay | 27 | 86.16 | 74.71 | -11.46 | 1.17 | 0.44 | 12.24 | 0.64 | 0.37 | 3.78 | 1.73 | 0.52 | 20.97 | 0.75 | 5.44 | 78.04 | 92.16 | 19.11 | 77.92 | -8.13 | -14.62 |

### search interaction

| measure | interaction | 95% interval | p |
|---|---|---|---|
| accuracy | -0.229 | -0.496 to 0.021 | 0.1719 |
| over | 0.222 | -2.195 to 2.126 | 0.9141 |
| scale | 1.002 | 0.062 to 2.341 | 0.1133 |
| nll | 0.018 | -0.005 to 0.056 | 0.4805 |
| ece | -0.095 | -2.015 to 2.522 | 0.9492 |
| nll_cross | 0.009 | -0.001 to 0.018 | 0.1250 |
| ece_cross | 0.029 | -0.206 to 0.332 | 0.9375 |
| nll_held | 0.002 | -0.014 to 0.017 | 0.8359 |
| ece_held | -0.363 | -1.176 to 0.360 | 0.4141 |

search interaction, measures missing: none

### table

| group | runs | accuracy | confidence | over | logit scale | NLL | ECE | T cross | NLL cross | ECE cross | train | train, correct rows | wrong label learned | true label on wrong rows | gap | gap expected |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| adult_n20 / constant 0 | 5 | 70.84 | 87.89 | 17.05 | 7.46 | 1.39 | 17.37 | 8.92 | 0.64 | 9.46 | 93.33 | 95.22 | 85.76 | 14.24 | 22.49 | -8.32 |
| adult_n20 / constant 0.01 | 5 | 70.60 | 87.96 | 17.36 | 7.14 | 1.34 | 17.46 | 8.29 | 0.63 | 8.65 | 93.49 | 95.47 | 85.56 | 14.44 | 22.89 | -8.22 |
| adult_n20 / constant 0.1 | 5 | 70.63 | 86.94 | 16.31 | 6.82 | 1.29 | 16.56 | 8.19 | 0.64 | 9.50 | 92.79 | 94.92 | 84.26 | 15.74 | 22.16 | -8.23 |
| adult_n20 / constant 1 | 5 | 72.46 | 79.78 | 7.32 | 3.98 | 0.82 | 7.67 | 3.95 | 0.65 | 11.15 | 87.27 | 91.54 | 70.13 | 29.87 | 14.81 | -8.96 |
| adult_n20 / constant 3 | 5 | 76.54 | 73.52 | -3.03 | 1.52 | 0.55 | 4.39 | 1.14 | 0.56 | 6.30 | 82.21 | 89.88 | 51.43 | 48.57 | 5.67 | -10.59 |
| adult_n20 / constant 10 | 5 | 81.88 | 67.38 | -14.50 | 0.50 | 0.48 | 14.71 | 0.40 | 0.41 | 1.71 | 72.67 | 84.81 | 23.96 | 76.04 | -9.21 | -12.72 |
| adult_n20 / constant 30 | 5 | 75.22 | 58.17 | -17.05 | 0.22 | 0.58 | 18.10 | 0.17 | 0.42 | 5.90 | 65.50 | 75.70 | 24.56 | 75.44 | -9.72 | -10.06 |
| adult_n20 / A | 5 | 72.41 | 79.62 | 7.20 | 3.20 | 0.76 | 7.60 | 3.14 | 0.63 | 9.08 | 86.91 | 91.24 | 69.52 | 30.48 | 14.50 | -8.94 |
| adult_full / constant 0 | 5 | 84.07 | 88.15 | 4.09 | 4.05 | 0.37 | 4.13 | 1.58 | 0.34 | 1.35 | 89.05 | 89.05 |  |  | 4.99 | 0.00 |
| adult_full / constant 0.01 | 5 | 84.03 | 88.06 | 4.03 | 3.97 | 0.37 | 4.09 | 1.55 | 0.34 | 1.10 | 89.15 | 89.15 |  |  | 5.12 | 0.00 |
| adult_full / constant 0.1 | 5 | 84.11 | 87.88 | 3.77 | 3.53 | 0.36 | 3.79 | 1.47 | 0.34 | 1.27 | 88.66 | 88.66 |  |  | 4.55 | 0.00 |
| adult_full / constant 1 | 5 | 84.61 | 86.37 | 1.76 | 2.24 | 0.33 | 2.05 | 1.12 | 0.32 | 1.32 | 87.52 | 87.52 |  |  | 2.91 | 0.00 |
| adult_full / constant 3 | 5 | 84.48 | 84.42 | -0.06 | 1.69 | 0.33 | 1.33 | 0.94 | 0.33 | 1.35 | 86.03 | 86.03 |  |  | 1.55 | 0.00 |
| adult_full / constant 10 | 5 | 83.99 | 79.76 | -4.22 | 1.17 | 0.35 | 4.46 | 0.71 | 0.34 | 2.17 | 84.65 | 84.65 |  |  | 0.67 | 0.00 |
| adult_full / constant 30 | 5 | 75.22 | 61.49 | -13.74 | 0.33 | 0.53 | 19.90 | 0.22 | 0.40 | 6.89 | 74.93 | 74.93 |  |  | -0.30 | 0.00 |
| adult_full / A | 5 | 84.32 | 87.20 | 2.88 | 2.75 | 0.34 | 2.93 | 1.26 | 0.33 | 1.15 | 88.18 | 88.18 |  |  | 3.86 | 0.00 |
| bank_full / constant 0 | 5 | 89.49 | 92.58 | 3.09 | 3.27 | 0.24 | 3.20 | 1.45 | 0.23 | 1.05 | 94.12 | 94.12 |  |  | 4.63 | 0.00 |
| bank_full / constant 0.01 | 5 | 89.46 | 92.53 | 3.07 | 3.25 | 0.24 | 3.16 | 1.44 | 0.23 | 1.01 | 94.23 | 94.23 |  |  | 4.78 | 0.00 |
| bank_full / constant 0.1 | 5 | 89.69 | 92.38 | 2.68 | 3.02 | 0.24 | 2.84 | 1.36 | 0.23 | 1.00 | 93.75 | 93.75 |  |  | 4.06 | 0.00 |
| bank_full / constant 1 | 5 | 90.28 | 91.07 | 0.78 | 2.27 | 0.21 | 1.28 | 1.03 | 0.21 | 1.29 | 92.71 | 92.71 |  |  | 2.42 | 0.00 |
| bank_full / constant 3 | 5 | 90.43 | 89.90 | -0.53 | 1.86 | 0.22 | 1.76 | 0.90 | 0.21 | 1.40 | 91.69 | 91.69 |  |  | 1.26 | 0.00 |
| bank_full / constant 10 | 5 | 88.32 | 87.08 | -1.25 | 1.27 | 0.25 | 5.33 | 0.76 | 0.24 | 4.01 | 89.00 | 89.00 |  |  | 0.68 | 0.00 |
| bank_full / constant 30 | 5 | 88.31 | 58.52 | -29.79 | 0.20 | 0.56 | 29.85 | 0.13 | 0.30 | 2.91 | 88.96 | 88.96 |  |  | 0.65 | 0.00 |
| bank_full / A | 5 | 89.97 | 91.72 | 1.75 | 2.56 | 0.22 | 1.85 | 1.18 | 0.22 | 1.02 | 93.27 | 93.27 |  |  | 3.29 | 0.00 |
| bank_n20 / constant 0 | 5 | 76.79 | 89.74 | 12.95 | 3.10 | 0.86 | 13.07 | 3.83 | 0.54 | 6.84 | 94.87 | 98.24 | 81.35 | 18.65 | 18.08 | -10.69 |
| bank_n20 / constant 0.01 | 5 | 76.64 | 89.42 | 12.78 | 3.08 | 0.86 | 12.89 | 3.82 | 0.54 | 6.88 | 94.50 | 97.93 | 80.75 | 19.25 | 17.86 | -10.63 |
| bank_n20 / constant 0.1 | 5 | 77.98 | 88.92 | 10.94 | 2.76 | 0.78 | 11.16 | 3.28 | 0.53 | 7.51 | 94.02 | 98.00 | 78.05 | 21.95 | 16.04 | -11.16 |
| bank_n20 / constant 1 | 5 | 80.87 | 82.20 | 1.33 | 1.33 | 0.49 | 4.17 | 1.37 | 0.48 | 6.03 | 88.39 | 96.25 | 56.84 | 43.16 | 7.52 | -12.32 |
| bank_n20 / constant 3 | 5 | 86.70 | 76.40 | -10.30 | 0.76 | 0.39 | 10.54 | 0.59 | 0.36 | 3.01 | 81.89 | 95.22 | 28.42 | 71.58 | -4.81 | -14.64 |
| bank_n20 / constant 10 | 5 | 88.56 | 71.21 | -17.35 | 0.51 | 0.40 | 18.40 | 0.35 | 0.27 | 2.69 | 74.44 | 89.91 | 12.38 | 87.62 | -14.12 | -15.38 |
| bank_n20 / constant 30 | 5 | 88.31 | 58.33 | -29.98 | 0.18 | 0.56 | 30.37 | 0.13 | 0.29 | 2.45 | 73.50 | 88.76 | 12.28 | 87.72 | -14.81 | -15.29 |
| bank_n20 / A | 5 | 80.99 | 81.65 | 0.65 | 1.24 | 0.47 | 3.69 | 1.26 | 0.47 | 5.17 | 87.63 | 95.97 | 54.19 | 45.81 | 6.64 | -12.37 |
| digits_full / constant 0 | 5 | 96.77 | 96.86 | 0.09 | 5.17 | 0.11 | 1.45 | 1.05 | 0.12 | 1.55 | 100.00 | 100.00 |  |  | 3.23 | 0.00 |
| digits_full / constant 0.01 | 5 | 96.85 | 96.82 | -0.02 | 5.14 | 0.11 | 1.31 | 1.05 | 0.12 | 1.60 | 100.00 | 100.00 |  |  | 3.15 | 0.00 |
| digits_full / constant 0.1 | 5 | 96.85 | 96.64 | -0.21 | 4.86 | 0.11 | 1.34 | 1.00 | 0.11 | 1.71 | 100.00 | 100.00 |  |  | 3.15 | 0.00 |
| digits_full / constant 1 | 5 | 97.33 | 94.23 | -3.10 | 3.23 | 0.12 | 3.58 | 0.71 | 0.11 | 1.65 | 99.86 | 99.86 |  |  | 2.53 | 0.00 |
| digits_full / constant 3 | 5 | 96.70 | 88.66 | -8.04 | 2.28 | 0.18 | 8.23 | 0.53 | 0.12 | 1.48 | 99.21 | 99.21 |  |  | 2.51 | 0.00 |
| digits_full / constant 10 | 5 | 88.94 | 57.47 | -31.47 | 1.24 | 0.69 | 31.57 | 0.35 | 0.34 | 2.48 | 92.29 | 92.29 |  |  | 3.35 | 0.00 |
| digits_full / constant 30 | 5 | 26.12 | 15.52 | -10.60 | 0.39 | 2.00 | 10.74 | 0.24 | 1.78 | 12.02 | 28.71 | 28.71 |  |  | 2.59 | 0.00 |
| digits_full / A | 5 | 95.88 | 80.48 | -15.40 | 1.79 | 0.29 | 15.45 | 0.44 | 0.15 | 1.69 | 97.71 | 97.71 |  |  | 1.83 | 0.00 |
| digits_n20 / constant 0 | 5 | 84.49 | 79.24 | -5.25 | 2.90 | 0.61 | 6.46 | 0.94 | 0.61 | 5.33 | 92.40 | 100.00 | 57.78 | 38.89 | 7.91 | -14.90 |
| digits_n20 / constant 0.01 | 5 | 84.56 | 79.31 | -5.26 | 2.89 | 0.61 | 6.24 | 0.94 | 0.61 | 5.00 | 92.52 | 100.00 | 58.44 | 37.78 | 7.96 | -14.91 |
| digits_n20 / constant 0.1 | 5 | 84.90 | 78.82 | -6.08 | 2.77 | 0.60 | 6.66 | 0.90 | 0.60 | 5.14 | 91.56 | 100.00 | 53.11 | 43.56 | 6.66 | -14.98 |
| digits_n20 / constant 1 | 5 | 87.42 | 74.59 | -12.83 | 2.05 | 0.55 | 12.93 | 0.69 | 0.49 | 3.60 | 87.76 | 100.00 | 32.00 | 64.89 | 0.34 | -15.48 |
| digits_n20 / constant 3 | 5 | 89.05 | 66.36 | -22.69 | 1.43 | 0.57 | 22.77 | 0.47 | 0.37 | 3.00 | 83.68 | 99.37 | 12.22 | 82.00 | -5.37 | -15.81 |
| digits_n20 / constant 10 | 5 | 78.92 | 40.94 | -37.98 | 0.83 | 1.09 | 38.60 | 0.33 | 0.61 | 6.57 | 72.24 | 87.07 | 4.67 | 82.00 | -6.68 | -13.78 |
| digits_n20 / constant 30 | 5 | 19.41 | 14.83 | -4.58 | 0.30 | 2.07 | 9.86 | 0.25 | 1.85 | 11.97 | 22.04 | 23.85 | 13.78 | 21.78 | 2.63 | -1.88 |
| digits_n20 / A | 5 | 89.83 | 56.74 | -33.09 | 1.11 | 0.70 | 33.09 | 0.35 | 0.32 | 2.83 | 81.72 | 98.10 | 7.11 | 86.44 | -8.11 | -15.97 |

### fashion

| group | runs | accuracy | confidence | over | logit scale | NLL | ECE | T cross | NLL cross | ECE cross | train | train, correct rows | wrong label learned | true label on wrong rows | gap | gap expected |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fashion_full / no decay | 3 | 86.68 | 95.01 | 8.33 | 8.64 | 0.60 | 8.36 | 2.45 | 0.39 | 1.20 | 97.48 | 97.48 |  |  | 10.79 | 0.00 |
| fashion_full / constant 1 | 3 | 85.33 | 86.01 | 0.67 | 4.07 | 0.42 | 1.79 | 1.07 | 0.42 | 1.56 | 89.17 | 89.17 |  |  | 3.83 | 0.00 |
| fashion_full / A | 3 | 83.87 | 84.11 | 0.25 | 3.71 | 0.45 | 1.40 | 1.01 | 0.45 | 1.35 | 86.96 | 86.96 |  |  | 3.10 | 0.00 |
| fashion_full / B | 3 | 82.63 | 80.58 | -2.05 | 3.42 | 0.48 | 2.44 | 0.90 | 0.48 | 1.26 | 84.83 | 84.83 |  |  | 2.20 | 0.00 |
| fashion_full / AdaDecay | 3 | 85.15 | 85.88 | 0.73 | 4.78 | 0.42 | 1.70 | 1.09 | 0.42 | 1.33 | 89.01 | 89.01 |  |  | 3.86 | 0.00 |
| fashion_full / AWD | 3 | 87.06 | 94.98 | 7.92 | 8.97 | 0.58 | 8.00 | 2.45 | 0.38 | 1.46 | 98.14 | 98.14 |  |  | 11.09 | 0.00 |
| fashion_full / SWD | 3 | 86.32 | 93.64 | 7.32 | 6.78 | 0.53 | 7.37 | 2.00 | 0.40 | 0.95 | 96.05 | 96.05 |  |  | 9.74 | 0.00 |
| fashion_full / CWD | 3 | 86.98 | 91.27 | 4.29 | 5.33 | 0.41 | 4.34 | 1.45 | 0.38 | 1.20 | 94.62 | 94.62 |  |  | 7.65 | 0.00 |
| fashion_full / constant 0.01 | 3 | 86.52 | 94.47 | 7.95 | 8.13 | 0.59 | 7.97 | 2.32 | 0.40 | 1.06 | 96.87 | 96.87 |  |  | 10.35 | 0.00 |
| fashion_full / constant 0.1 | 3 | 87.22 | 93.79 | 6.57 | 6.98 | 0.49 | 6.67 | 1.96 | 0.38 | 1.26 | 97.12 | 97.12 |  |  | 9.90 | 0.00 |
| fashion_full / constant 10 | 3 | 66.87 | 61.07 | -5.80 | 2.90 | 0.89 | 6.80 | 0.79 | 0.87 | 3.54 | 68.05 | 68.05 |  |  | 1.18 | 0.00 |
| fashion_n20 / no decay | 3 | 73.03 | 91.01 | 17.98 | 7.26 | 1.63 | 17.98 | 2.99 | 0.93 | 4.62 | 99.57 | 99.80 | 98.64 | 1.25 | 26.54 | -14.26 |
| fashion_n20 / constant 1 | 3 | 77.50 | 72.90 | -4.60 | 2.23 | 0.76 | 4.80 | 0.92 | 0.76 | 3.00 | 84.54 | 94.53 | 45.50 | 44.41 | 7.04 | -15.28 |
| fashion_n20 / A | 3 | 82.37 | 63.77 | -18.59 | 1.32 | 0.69 | 18.60 | 0.58 | 0.55 | 1.74 | 71.31 | 88.46 | 4.26 | 81.23 | -11.06 | -16.38 |
| fashion_n20 / B | 3 | 81.09 | 61.74 | -19.35 | 1.27 | 0.72 | 19.39 | 0.56 | 0.56 | 1.92 | 69.22 | 85.99 | 3.66 | 80.25 | -11.87 | -16.09 |
| fashion_n20 / AdaDecay | 3 | 78.29 | 73.25 | -5.04 | 2.29 | 0.73 | 5.22 | 0.89 | 0.72 | 3.15 | 85.34 | 95.60 | 45.23 | 46.21 | 7.05 | -15.45 |
| fashion_n20 / AWD | 3 | 73.52 | 91.07 | 17.55 | 7.08 | 1.57 | 17.55 | 2.91 | 0.91 | 4.45 | 98.97 | 99.25 | 97.87 | 1.96 | 25.45 | -14.37 |
| fashion_n20 / SWD | 3 | 74.03 | 88.62 | 14.59 | 5.60 | 1.26 | 14.65 | 2.29 | 0.88 | 4.17 | 99.59 | 99.73 | 99.02 | 0.93 | 25.56 | -14.49 |
| fashion_n20 / CWD | 3 | 74.19 | 84.73 | 10.54 | 4.34 | 1.06 | 10.66 | 1.77 | 0.89 | 4.70 | 97.32 | 98.60 | 92.31 | 6.33 | 23.13 | -14.53 |
| fashion_n20 / constant 0.01 | 3 | 74.94 | 91.40 | 16.46 | 7.13 | 1.48 | 16.50 | 2.85 | 0.87 | 4.64 | 99.91 | 99.99 | 99.62 | 0.38 | 24.97 | -14.70 |
| fashion_n20 / constant 0.1 | 3 | 73.56 | 88.42 | 14.86 | 5.63 | 1.29 | 14.89 | 2.33 | 0.90 | 4.61 | 99.23 | 99.44 | 98.42 | 1.25 | 25.67 | -14.38 |
| fashion_n20 / constant 10 | 3 | 69.73 | 45.19 | -24.53 | 1.06 | 1.08 | 24.53 | 0.47 | 0.84 | 2.49 | 56.92 | 70.38 | 4.31 | 70.49 | -12.80 | -13.52 |

## 3a. Electricity stream

Scaling: {"stream__old": {"constant_columns": [4, 5, 6], "largest_value": 99653296.0, "largest_value_with_old_scaling": 99653296.0, "share_of_rows_reached": 0.6154661178588867}, "stream__safe": {"constant_columns": [4, 5, 6], "largest_value": 20.059255599975586, "largest_value_with_old_scaling": 99653296.0, "share_of_rows_reached": 0.6154661178588867}}

Control: 5 of 40 runs with the old scaling equal their archived value; largest difference 2.15 points; met: False

Prequential accuracy, mean of five seeds, in points.

| arm | archive | repeat, old scaling | corrected |
|---|---|---|---|
| constant 0 | 69.27 | 68.87 | 77.50 |
| constant 0.01 | 68.54 | 68.88 | 77.49 |
| constant 0.1 | 69.27 | 68.82 | 77.38 |
| constant 1 | 69.37 | 68.82 | 76.85 |
| constant 10 | 65.18 | 65.18 | 71.60 |
| A | 68.72 | 68.55 | 77.32 |
| AdaDecay, published | 68.65 | 69.01 | 77.51 |
| AdaDecay, strength 1 | 69.51 | 69.02 | 76.81 |

| reading | archive | repeat, old scaling | corrected |
|---|---|---|---|
| best constant | constant 1 | constant 0.01 | constant 0 |
| A minus best constant | -0.65 | -0.33 | -0.18 |
| A minus AdaDecay, published | 0.08 | -0.45 | -0.19 |
| A minus AdaDecay, strength 1 | -0.79 | -0.47 | 0.51 |

## 3b. Task adult_n20

Scaling: {"adult__safe": {"constant_columns": [30, 78, 82, 83, 91, 100], "largest_test_value": 44.71015930175781, "largest_test_value_with_old_scaling": 100000000.0}, "adult__old": {"constant_columns": [30, 78, 82, 83, 91, 100], "largest_test_value": 100000000.0, "largest_test_value_with_old_scaling": 100000000.0}}

| arm | archive, test_acc | repeat, old scaling, test_acc | corrected, test_acc | archive, test_ece | repeat, old scaling, test_ece | corrected, test_ece |
|---|---|---|---|---|---|---|
| table / fixed / lr 0.003 / start 0.0 | 70.95 | 70.89 | 70.84 | 17.41 | 17.38 | 17.37 |
| table / fixed / lr 0.003 / start 0.01 | 70.56 | 70.65 | 70.60 | 17.52 | 17.46 | 17.46 |
| table / fixed / lr 0.003 / start 0.1 | 70.73 | 70.72 | 70.63 | 16.19 | 16.55 | 16.56 |
| table / fixed / lr 0.003 / start 1.0 | 72.60 | 72.55 | 72.46 | 7.58 | 7.69 | 7.67 |
| table / fixed / lr 0.003 / start 3.0 | 76.68 | 76.56 | 76.54 | 4.77 | 4.57 | 4.39 |
| table / fixed / lr 0.003 / start 10.0 | 81.91 | 81.88 | 81.88 | 14.83 | 14.71 | 14.71 |
| table / fixed / lr 0.003 / start 30.0 | 75.22 | 75.22 | 75.22 | 18.09 | 18.10 | 18.10 |
| table / ctrl / lr 0.003 / start 0.0 | 72.78 | 72.49 | 72.41 | 7.31 | 7.63 | 7.60 |
| table / ctrl / lr 0.003 / start 0.01 | 72.51 | 72.26 | 72.20 | 7.02 | 7.43 | 7.37 |
| table / ctrl / lr 0.003 / start 0.1 | 72.53 | 72.24 | 72.15 | 6.85 | 7.11 | 7.09 |
| table / ctrl / lr 0.003 / start 1.0 | 73.16 | 72.92 | 72.84 | 5.95 | 6.00 | 5.94 |
| table / ctrl / lr 0.003 / start 3.0 | 74.62 | 74.37 | 74.32 | 3.16 | 3.40 | 3.31 |
| table / ctrl / lr 0.003 / start 10.0 | 81.44 | 81.44 | 81.46 | 12.21 | 12.19 | 12.11 |
| table / ctrl / lr 0.003 / start 30.0 | 75.22 | 75.22 | 75.22 | 18.50 | 18.50 | 18.50 |
| table / adadecay_default / lr 0.003 / start None | 70.92 | 70.72 | 70.68 | 17.07 | 17.32 | 17.30 |
| table / adadecay_regime / lr 0.003 / start None | 73.18 | 73.25 | 73.16 | 6.94 | 6.69 | 6.67 |
| table / adamp_proj / lr 0.003 / start None | 70.55 | 70.57 | 70.54 | 17.38 | 17.31 | 17.27 |
| table / cosine_wd / lr 0.003 / start None | 71.22 | 71.22 | 71.14 | 15.32 | 15.14 | 15.16 |
| table / step_early_wd / lr 0.003 / start None | 70.82 | 70.88 | 70.80 | 16.04 | 16.04 | 16.05 |
| table / fixed / lr 0.001 / start 0.0 | 71.76 | 71.78 | 71.76 | 10.37 | 10.49 | 10.40 |
| table / fixed / lr 0.001 / start 0.01 | 71.85 | 71.85 | 71.83 | 10.22 | 10.22 | 10.13 |
| table / fixed / lr 0.001 / start 0.1 | 72.01 | 72.18 | 72.17 | 9.77 | 9.74 | 9.66 |
| table / fixed / lr 0.001 / start 1.0 | 72.92 | 72.94 | 72.88 | 6.34 | 6.34 | 6.28 |
| table / fixed / lr 0.001 / start 3.0 | 75.83 | 75.86 | 75.80 | 3.37 | 3.43 | 3.21 |
| table / fixed / lr 0.001 / start 10.0 | 82.00 | 82.00 | 82.03 | 14.37 | 14.37 | 14.29 |
| table / fixed / lr 0.001 / start 30.0 | 75.22 | 75.22 | 75.22 | 18.34 | 18.34 | 18.34 |
| table / ctrl / lr 0.001 / start 0.0 | 73.65 | 73.71 | 73.64 | 4.89 | 4.84 | 4.76 |
| table / ctrl / lr 0.001 / start 0.1 | 73.51 | 73.48 | 73.44 | 5.05 | 5.05 | 4.96 |
| table / ctrl / lr 0.001 / start 10.0 | 79.85 | 79.80 | 79.80 | 8.88 | 8.83 | 8.69 |
| table / fixed / lr 0.01 / start 0.0 | 68.95 | 69.52 | 69.50 | 19.92 | 19.42 | 19.37 |
| table / fixed / lr 0.01 / start 0.01 | 69.64 | 69.24 | 69.18 | 19.66 | 20.09 | 20.10 |
| table / fixed / lr 0.01 / start 0.1 | 69.15 | 69.80 | 69.69 | 17.65 | 16.75 | 16.74 |
| table / fixed / lr 0.01 / start 1.0 | 75.47 | 75.04 | 75.01 | 4.89 | 4.25 | 4.08 |
| table / fixed / lr 0.01 / start 3.0 | 79.61 | 79.76 | 79.76 | 10.86 | 10.99 | 10.98 |
| table / fixed / lr 0.01 / start 10.0 | 80.12 | 80.12 | 80.12 | 16.75 | 16.75 | 16.75 |
| table / fixed / lr 0.01 / start 30.0 | 75.22 | 75.22 | 75.22 | 18.66 | 18.66 | 18.66 |
| table / ctrl / lr 0.01 / start 0.0 | 74.93 | 75.04 | 75.04 | 4.22 | 3.84 | 3.59 |
| table / ctrl / lr 0.01 / start 0.1 | 74.40 | 74.10 | 74.08 | 4.67 | 4.85 | 4.67 |
| table / ctrl / lr 0.01 / start 10.0 | 81.42 | 81.43 | 81.43 | 15.89 | 15.89 | 15.89 |
| breadth / fixed / lr 0.003 / start 0.0 | 70.95 | 70.89 | 70.84 | 17.41 | 17.38 | 17.37 |
| breadth / fixed / lr 0.003 / start 0.01 | 70.56 | 70.65 | 70.60 | 17.52 | 17.46 | 17.46 |
| breadth / fixed / lr 0.003 / start 0.1 | 70.73 | 70.72 | 70.63 | 16.19 | 16.55 | 16.56 |
| breadth / fixed / lr 0.003 / start 1.0 | 72.60 | 72.55 | 72.46 | 7.58 | 7.69 | 7.67 |
| breadth / fixed / lr 0.003 / start 3.0 | 76.68 | 76.56 | 76.54 | 4.77 | 4.57 | 4.39 |
| breadth / fixed / lr 0.003 / start 10.0 | 81.91 | 81.88 | 81.88 | 14.83 | 14.71 | 14.71 |
| breadth / fixed / lr 0.003 / start 30.0 | 75.22 | 75.22 | 75.22 | 18.09 | 18.10 | 18.10 |
| breadth / ctrlA / lr 0.003 / start 0.0 | 72.78 | 72.49 | 72.41 | 7.31 | 7.63 | 7.60 |
| breadth / ctrlB / lr 0.003 / start 0.0 | 77.07 | 76.85 | 76.82 | 5.57 | 5.48 | 5.32 |
| breadth / ctrlBpp / lr 0.003 / start 0.0 | 77.07 | 76.85 | 76.82 | 5.57 | 5.48 | 5.32 |
| breadth / adadecay_regime / lr 0.003 / start 0.0 | 73.18 | 73.25 | 73.16 | 6.94 | 6.69 | 6.67 |
| breadth / valtuned / lr 0.003 / start 0.0 | 81.91 | 81.88 | 81.88 |  |  |  |
| strong / none / lr 0.003 / start None | 70.95 | 70.89 | 70.84 | 17.41 | 17.38 | 17.37 |
| strong / fixed1 / lr 0.003 / start None | 72.60 | 72.55 | 72.46 | 7.58 | 7.69 | 7.67 |
| strong / ctrlA / lr 0.003 / start None | 72.78 | 72.49 | 72.41 | 7.31 | 7.63 | 7.60 |
| strong / ctrlB / lr 0.003 / start None | 77.07 | 76.85 | 76.82 | 5.57 | 5.48 | 5.32 |
| strong / ctrlBpp / lr 0.003 / start None | 77.07 | 76.85 | 76.82 | 5.57 | 5.48 | 5.32 |
| strong / adadecay / lr 0.003 / start None | 73.18 | 73.25 | 73.16 | 6.94 | 6.69 | 6.67 |
| strong / awd / lr 0.003 / start None | 70.80 | 70.78 | 70.75 | 17.31 | 17.37 | 17.34 |
| strong / swd / lr 0.003 / start None | 70.44 | 70.48 | 70.40 | 16.99 | 16.94 | 16.94 |
| strong / cwd / lr 0.003 / start None | 70.93 | 71.12 | 71.04 | 13.71 | 13.59 | 13.59 |

Control of the old scaling, table rows (protocol Section 16): 195 of 195 runs; mean accuracy 74.209 (repeat) and 74.234 (archive), difference -0.026 points (limit 0.5); largest difference of one run 2.044 points; met: True

Control of the old scaling, breadth rows (protocol Section 16): 60 of 60 runs; mean accuracy 74.981 (repeat) and 75.055 (archive), difference -0.074 points (limit 0.5); largest difference of one run 1.111 points; met: True

Control of the old scaling, strong rows (protocol Section 16): 45 of 45 runs; mean accuracy 72.806 (repeat) and 72.868 (archive), difference -0.062 points (limit 0.5); largest difference of one run 1.111 points; met: True

Statistics of the table rows: control equals the archived file: True (600 values); corrected rows against archived rows: 90 values change; verdicts that change: none

  old-scaling rows against archived rows: 88 values change; verdicts that change: none

  corrected rows against old-scaling rows (same software): 84 values change; verdicts that change: none

Statistics of the breadth rows: control equals the archived file: True (153 values); corrected rows against archived rows: 31 values change; verdicts that change: none

  old-scaling rows against archived rows: 31 values change; verdicts that change: none

  corrected rows against old-scaling rows (same software): 30 values change; verdicts that change: none

Statistics of the strong rows: control equals the archived file: True (36 values); corrected rows against archived rows: 12 values change; verdicts that change: none

  old-scaling rows against archived rows: 12 values change; verdicts that change: none

  corrected rows against old-scaling rows (same software): 12 values change; verdicts that change: none

## Controls

- the control of the Electricity stream is not met: 5 of 40 runs with the old scaling equal their archived value; largest difference 2.15 points

The corrected values replace the archived ones: no; they stand beside the archived values, marked as not verified.

