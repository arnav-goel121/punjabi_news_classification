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
| 6 | Six optimizers from scratch | Done | `notebooks/optimizers.py`, `notebooks/04_optimizers.ipynb` |
| 7 | DNN hyperparameter tuning | Done | `notebooks/05_dnn_tuning.ipynb` |
| 8 | Regularization | Done | `notebooks/dnn.py`, `notebooks/06_regularization.ipynb` |
| 9 | Final evaluation on the test set, error analysis | Done | `notebooks/07_final_evaluation.ipynb` |
| | Report | **Next** | |

To continue the work, read [HANDOFF.md](HANDOFF.md) first.

## Final results (test set, 1,125 headlines)

| Model | Accuracy | Macro F1 | ROC-AUC | Mistakes | Training time |
|---|---|---|---|---|---|
| **DNN, best configuration** | **0.935** | **0.935** | **0.995** | 73 | 166 s |
| DNN, Adam | 0.931 | 0.931 | 0.994 | 78 | 51 s |
| Logistic Regression | 0.930 | 0.930 | 0.994 | 79 | 0.3 s |
| DNN, Momentum | 0.924 | 0.925 | 0.993 | 85 | 31 s |
| Naive Bayes | 0.924 | 0.924 | 0.993 | 86 | 0.01 s |
| SVM | 0.919 | 0.919 | 0.987 | 91 | 1.2 s |
| DNN, Mini-batch GD | 0.916 | 0.917 | 0.993 | 94 | 22 s |
| DNN, RMSProp | 0.916 | 0.916 | 0.990 | 95 | 42 s |
| Random Forest | 0.909 | 0.910 | 0.990 | 102 | 7 s |
| K-NN | 0.900 | 0.901 | 0.987 | 112 | 0.01 s |
| Decision Tree | 0.813 | 0.815 | 0.899 | 210 | 0.4 s |

The best DNN has 1 hidden layer of 128 ReLU neurons, and uses He initialization, Adam (learning rate 0.0001), batch size 16 and early stopping. **It is about equal to the DNN with Adam, Logistic Regression and Naive Bayes:** the differences are too small to be sure. All scores are in `results/tables/final_test_results.csv`.

## Earlier results (validation set)

| Model | Accuracy | Macro F1 |
|---|---|---|
| DNN (from scratch) | 0.929 | 0.929 |
| Random Forest | 0.925 | 0.925 |
| K-NN | 0.923 | 0.923 |
| Naive Bayes | 0.917 | 0.917 |
| Decision Tree | 0.830 | 0.831 |

The first four are about equal. The DNN here is the first version, from notebook 03.

**Optimizers (Task 6), same network and starting weights:**

| Optimizer | Learning rate | Updates | Training time | Lowest validation loss | Accuracy at that epoch |
|---|---|---|---|---|---|
| Batch GD (40 epochs) | 1 | 40 | 5 s | 1.417 | 0.541 |
| SGD (10 epochs) | 0.005 | 52,500 | 160 s | 0.209 | 0.932 |
| Mini-batch GD | 0.2 | 3,280 | 25 s | 0.198 | 0.932 |
| Momentum | 0.1 | 3,280 | 33 s | 0.204 | 0.931 |
| RMSProp | 0.001 | 3,280 | 45 s | 0.192 | 0.929 |
| Adam | 0.0001 | 3,280 | 53 s | 0.188 | 0.928 |

All except Batch GD are about equal in accuracy. Batch GD also reaches 0.932 when it gets 600 epochs. Adam is the most stable.

## Setup

Tested with Python 3.13 on Windows.

```
pip install -r requirements.txt
```

## Running the notebooks

Open them in VS Code or Jupyter and run them in order. Notebooks 01 to 03 take about 3 to 4 minutes each, and notebook 04 takes about 25 to 30 minutes. Notebooks 05 and 06 take about 1.5 hours each, and notebook 07 takes about 8 minutes. The notebooks read files using `../data/...`, so they must run from inside the `notebooks/` folder. VS Code and Jupyter do this automatically.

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
    dnn.py                  network functions of notebook 03 plus regularization, imported by notebook 04 onwards
    optimizers.py           the six optimizers (optimization module), and a faster Adam for the long searches
results/figures/            charts for the report
results/tables/             result tables as CSV
results/weights/            trained weights of the six optimizers and the best DNN
```
