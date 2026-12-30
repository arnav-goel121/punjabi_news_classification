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
| 8 | Regularization | Done | `notebooks/06_regularization.ipynb` |
| 9 | Final evaluation on the test set, error analysis | Done | `notebooks/07_final_evaluation.ipynb` |
| | Report | Draft ready, roll numbers missing | [Claude Doc](https://claude.ai/artifact/SY1uX5YPyYdfeRVzBttKn2) |

To continue the work, read [HANDOFF.md](HANDOFF.md) first.

## Final results (test set, used once)

| Model | Accuracy | Macro F1 | ROC-AUC | Training time |
|---|---|---|---|---|
| DNN, best configuration, all 5,293 words (extra) | 0.943 | 0.943 | 0.996 | 110 s |
| DNN, RMSProp | 0.934 | 0.935 | 0.995 | 1.2 s |
| **DNN, best configuration** | **0.933** | **0.933** | **0.995** | **46 s** |
| DNN, Adam | 0.932 | 0.932 | 0.994 | 1.5 s |
| Logistic Regression | 0.930 | 0.930 | 0.994 | 0.1 s |
| DNN, Momentum | 0.926 | 0.926 | 0.993 | 5.5 s |
| DNN, Mini-batch GD | 0.925 | 0.926 | 0.994 | 4.0 s |
| SVM | 0.924 | 0.925 | 0.985 | 3.2 s |
| Naive Bayes | 0.924 | 0.924 | 0.993 | 0.01 s |
| Random Forest | 0.909 | 0.910 | 0.990 | 5.6 s |
| K-NN | 0.900 | 0.901 | 0.987 | 0.01 s |
| Decision Tree | 0.813 | 0.815 | 0.899 | 0.2 s |

Our DNN is about equal to Logistic Regression, SVM and Naive Bayes, and better than Random Forest, K-NN and Decision Tree. All rows except the first use the same 2,000 selected words. The full table with precision, recall and prediction time is in `results/tables/final_results.csv`.

## Earlier results (validation set)

| Model | Accuracy | Macro F1 |
|---|---|---|
| DNN (from scratch) | 0.929 | 0.929 |
| Random Forest | 0.925 | 0.925 |
| K-NN | 0.923 | 0.923 |
| Naive Bayes | 0.917 | 0.917 |
| Decision Tree | 0.830 | 0.831 |

The first four are about equal.

**Optimizers (Task 6):** SGD, Mini-batch GD, Momentum, RMSProp and Adam all reach about 0.93 validation accuracy in 40 epochs. RMSProp and Adam get there fastest (best epoch 4). Batch GD makes only 40 updates in that time and stays at 0.75, but also reaches 0.93 when it gets 1000 epochs.

**Tuning (Task 7):** the best settings found are one hidden layer of 128 neurons, Leaky ReLU, Xavier weights and Adam (learning rate 0.0001, batch size 16). Over three seeds the average validation accuracy is 0.931, against 0.929 for the basic network, so they are about equal. Using all 5,293 words in place of the 2,000 selected ones helped the DNN slightly more (0.936 against 0.929, same network).

**Regularization (Task 8):** L1, L2, dropout and early stopping all reduce overfitting. After 100 epochs the validation loss is 0.298 without regularization, and 0.182 to 0.225 with it. Early stopping is chosen: it is as good as any other method and the fastest. The validation accuracy changes only a little (0.925 without, 0.927 to 0.933 with).

## Setup

Tested with Python 3.13 on Windows.

```
pip install -r requirements.txt
```

## Running the notebooks

Open them in VS Code or Jupyter and run them in order. Notebooks 01 to 03 take about 3 to 4 minutes each. Notebooks 04 and 05 take about 30 minutes each, because they train many networks. Notebook 06 takes about 55 minutes and notebook 07 about 4 minutes. The notebooks read files using `../data/...`, so they must run from inside the `notebooks/` folder. VS Code and Jupyter do this automatically.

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
    optimizers.py           optimization module, used from notebook 04 on
results/figures/            charts for the report
results/tables/             result tables as CSV
```
