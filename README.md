# Punjabi News Classification

UCS551 (Conversational AI: Accelerated Data Science) mini project.

The goal is to predict the category of a Punjabi news headline: **Agriculture, Business, Entertainment, Politics or Sports**. We compare classical machine learning models with a deep neural network written from scratch in NumPy.

## Status

| Task | What | Status | Where |
|---|---|---|---|
| 1 | Data collection | Done | `scrapers/`, `data/raw/` |
| 1 | Cleaning and balancing | Done | `preprocessing/`, `data/processed/balanced_dataset.csv` |
| 2 | Preprocessing, charts, data split | Done | `notebooks/01_preprocessing.ipynb` |
| 3 | Feature matrices and feature selection | Done | `notebooks/01_preprocessing.ipynb`, Step 2 of `02_ml_models.ipynb` |
| 4 | K-NN, Naive Bayes, Decision Tree, Random Forest, with tuning | Done | `notebooks/02_ml_models.ipynb` |
| 5 | Deep neural network from scratch | Done | `notebooks/03_dnn_from_scratch.ipynb` |
| 6 | Six optimizers from scratch | **Next** | |
| 7 | DNN hyperparameter tuning | To do | |
| 8 | Regularization | To do | |
| 9 | Final evaluation on the test set, error analysis | To do | |
| | Report | To do | |

To continue the work, read [HANDOFF.md](HANDOFF.md) first.

## Results so far (validation set)

| Model | Accuracy | Macro F1 |
|---|---|---|
| DNN (from scratch) | 0.929 | 0.929 |
| Random Forest | 0.925 | 0.925 |
| K-NN | 0.923 | 0.923 |
| Naive Bayes | 0.917 | 0.917 |
| Decision Tree | 0.830 | 0.831 |

The first four are about equal. The test set has not been used yet.

## Setup

Tested with Python 3.13 on Windows.

```
pip install -r requirements.txt
```

## Running the notebooks

Open them in VS Code or Jupyter and run them in order. Each takes about 3 to 4 minutes. The notebooks read files using `../data/...`, so they must run from inside the `notebooks/` folder. VS Code and Jupyter do this automatically.

All outputs are already saved in the repo, so any notebook can also be run on its own.

**On a Mac:** at the start of Part 3 of notebook 01, change the font `"Nirmala UI"` to `"Gurmukhi MN"`, or the Punjabi words in the charts will show as empty boxes.

## Folders

```
scrapers/                   one folder per news website
data/raw/                   33 scraped CSV files (9,355 rows), never changed
preprocessing/              merges and cleans the raw files
data/processed/
    balanced_dataset.csv    7,500 headlines, 1,500 per category (our starting point)
    clean_dataset.csv       all usable headlines before balancing
    splits/                 train (5,250), validation (1,125), test (1,125)
    features/               feature matrices, same row order as the splits
notebooks/                  numbered in the order they run
results/figures/            charts for the report
results/tables/             result tables as CSV
```
