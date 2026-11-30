# ECG Anomaly Detection Explorer

**Author:** Cassidy Anderson  
**Presentation:** Video attached on Canvas as .mp4 and at [Github Link](https://github.com/ceanderson7/ds4bio_assignments/blob/main/final%20project/ds4bio_final.mp4)

## Project Overview

This Streamlit app explores whether models trained only on normal 12-lead electrocardiograms (ECGs) can identify abnormal ECGs. It compares principal component analysis (PCA) with a convolutional autoencoder using reconstruction error as the anomaly score.

## Data and Methods

The PTB-XL dataset contains 21,799 ECGs: 9,069 normal, 11,874 abnormal, and 856 unclear ECGs that were excluded. Both models were trained on normal ECGs from folds 1–8 (7,243 ECGs). Fold 9 was used for model selection and threshold setting, and fold 10 was used for testing (2,107 ECGs). ECG leads were standardized using training data only. No patients appeared in more than one of these groups.

## Running the App

Keep `ecgapp.py` and the following four files in the same folder:

- `app_test_results.csv`
- `app_summary.json`
- `app_sample_ecgs.npz`
- `app_sample_info.csv`

Install the required packages:

`pip install streamlit plotly numpy pandas scikit-learn`

From the project folder, run:

`streamlit run ecgapp.py`

## Using the App

- **Explore Sample ECGs:** Select one of 50 sample ECGs, compare anomaly scores and reconstructed waveforms, select an ECG lead, and reveal the recorded diagnosis.
- **Model performance:** Compare ROC curves, adjust detection thresholds, examine sensitivity and specificity, compare demographic groups, and exclude ECGs with signal-quality flags.

## Results

| Model | AUROC | Age-stratified AUROC | Sensitivity | Specificity |
|---|---:|---:|---:|---:|
| PCA | 0.740 | 0.718 | 33.3% | 94.2% |
| Autoencoder | 0.703 | 0.667 | 22.6% | 92.0% |

The autoencoder had a mean test AUROC of 0.703 ± 0.003 across five random seeds. PCA performed better in this study and was less affected by signal-quality issues. Both models had limited sensitivity at thresholds selected for 95% validation specificity.

## Limitations

The dataset contains older recordings, age differences between diagnostic groups, and small demographic subgroups. Neither model has been validated for clinical screening. This application is intended for educational and research purposes only. The number of PCA components and the autoencoder's random seed were selected using the validation fold, while the autoencoder architecture was fixed in advance. These results do not mean that PCA would outperform all neural networks.

## Reproducing the Analysis

Running the notebook is optional. Download [PTB-XL v1.0.3](https://physionet.org/content/ptb-xl/1.0.3/), unzip it next to the notebook, set `DATA_FOLDER` in the second code cell to the folder containing `ptbxl_database.csv`, and install `torch`, `wfdb`, and `matplotlib`. Model training can take considerable time.

## Generative AI Use

Claude and ChatGPT were used to find open source data for the project, refine the project idea, review the project, suggest code simplifications, assist with debugging, and review documentation. 

## Citations

[1] Wagner et al. (2022). *PTB-XL, a large publicly available electrocardiography dataset* (v1.0.3). PhysioNet. https://doi.org/10.13026/kfzx-aw45

[2] Wagner, P., Strodthoff, N., Bousseljot, R.-D., Kreiseler, D., Lunze, F.I., Samek, W., Schaeffter, T. (2020), PTB-XL: A Large Publicly Available ECG Dataset. Scientific Data. https://doi.org/10.1038/s41597-020-0495-6 

The dataset is licensed under CC BY 4.0.