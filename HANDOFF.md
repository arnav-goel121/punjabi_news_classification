# Handoff: Punjabi News Classification

This file explains what was done after the scraped data was added to the repo, why, and what is left. It can be read by a team member or given to a new Claude session. A ready prompt is at the end.

## 1. What was already in the repo

- **Scrapers** for six websites (ABP Sanjha, Jagbani, Punjabi Jagran, Punjabi Tribune, Rozana Spokesman, TV9 Punjabi) and their output: 33 CSV files, 9,355 rows, in `data/raw/`.
- **Cleaning and balancing** in `preprocessing/merge_and_clean.py`. It merges the raw files, removes duplicates and unusable rows (709 rows, each with a reason in `removed_rows.csv`), corrects labels (65 rows in `relabelled_rows.csv`), and writes `balanced_dataset.csv`.

We started from **`data/processed/balanced_dataset.csv`** (7,500 headlines, 1,500 per category). None of the files above were changed. This cleaning should be credited in the report.

## 2. What we added

### Notebook 01: preprocessing (Tasks 2 and 3)
1. **Normalize and tokenize.** Unicode NFC, then words are picked using the Gurmukhi range `\u0a00-\u0a7f`. The lab's `isalpha()` keeps only 9% of the words, because Punjabi vowel signs are not counted as letters.
2. **Stopwords.** Our own list of 110 Punjabi words, plus NLTK's English list without "up" and "it". No stemming. The word ਆਪ is kept because it is also the name of a political party (AAP).
3. **Charts** of the categories, headline length, top words and websites.
4. **Split:** 70/15/15, stratified, `random_state=42`. Train 5,250, validation 1,125, test 1,125. No headline is in two parts.
5. **Feature matrices**, learned from the training set only: Bag of Words, word TF-IDF (5,293 columns) and character TF-IDF (15,972 columns).
6. **Feature selection:** Chi-square, Information Gain, PCA, SVD and LDA were compared with 5-fold cross-validation. **Chi-square with 2,000 words** was selected: it scores almost the same as using all the words, with less than half of the columns.

### Notebook 02: machine learning models (Task 4)
Bag of Words, word TF-IDF and character TF-IDF are compared first. Then four models are tuned using Grid Search with 5-fold cross-validation on the training set.

| Model | Best settings | CV macro F1 | Validation accuracy |
|---|---|---|---|
| Random Forest | 300 trees, `max_features='log2'` | 0.908 | 0.925 |
| K-NN | K=15, cosine, distance weights | 0.908 | 0.923 |
| Naive Bayes | `alpha=0.1` | 0.922 | 0.917 |
| Decision Tree | gini, no depth limit | 0.813 | 0.830 |

### Notebook 03: deep neural network (Task 5)
- NumPy only: 2000 inputs -> 128 ReLU -> 64 ReLU -> 5 softmax. He initialization, learning rate 0.1, batch size 64, 40 epochs, seed 3.
- **Validation accuracy 0.929.** Training accuracy is 0.996, so it overfits.
- The gradient check passes for all four activations.
- Tanh, ReLU and Leaky ReLU are about equal. Sigmoid hardly learns in 40 epochs. Xavier and He are equal. Random x 0.01 does not learn.

### Notebook 04: optimizers (Task 6)
- `optimizers.py` has the update rules, using the formulas of our lecture (Deep Learning-V). `dnn.py` has the functions of notebook 03. Only `training()` is changed: it takes `optimizer`, `beta` and `seed_value`, and returns the weights, the history and the cost of each batch.
- Every learning rate was selected by the lowest validation loss. Each run has 40 epochs, and SGD has 10.

| Optimizer | Learning rate | Batch size | Lowest validation loss (epoch) | Accuracy at that epoch | Last validation loss |
|---|---|---|---|---|---|
| Batch GD | 1 | 5,250 | 1.417 (29) | 0.541 | 1.462 |
| SGD | 0.005 | 1 | 0.209 (8) | 0.932 | 0.224 |
| Mini-batch GD | 0.2 | 64 | 0.198 (18) | 0.932 | 0.217 |
| Momentum | 0.1 | 64 | 0.204 (24) | 0.931 | 0.213 |
| RMSProp | 0.001 | 64 | 0.192 (4) | 0.929 | 0.597 |
| Adam | 0.0001 | 64 | 0.188 (22) | 0.928 | 0.203 |

- All except Batch GD are about equal in accuracy. They differ in speed and stability.
- Batch GD needs more epochs: it reaches 0.932 after 600 (learning rate 0.5).
- RMSProp overfits quickly with 0.001. Its saved weights are from epoch 40, not from its best epoch.
- The lecture's Adam has no bias correction. With it, the lowest validation loss is the same (0.187).

### Notebook 05: DNN tuning (Task 7)
- Our own search: 60 random combinations, then the best five again with three seeds, then one setting changed at a time.
- **Best network:** 1 hidden layer, 128 ReLU neurons, He, Adam with learning rate 0.0001, batch size 16, about 30 epochs. Average of three seeds: validation loss 0.182, accuracy 0.932.
- The ten best combinations are about equal. More layers make it worse (loss 0.183 with one, 0.218 with four). 50, 100 and 200 epochs are all too many.
- `optimizers.py` has a new `adam_fast`. It gives the same results as `adam` and is only used in the long searches.

### Notebook 06: regularization (Task 8)
- `dnn.py` now has L1, L2, inverted dropout and early stopping. The defaults still give the losses of notebook 03.

| Method (average of three seeds) | Validation loss |
|---|---|
| None, 80 epochs | 0.258 |
| L1 (lambda 0.0001), 80 epochs | 0.219 |
| L2 (lambda 0.001), 80 epochs | 0.209 |
| Dropout (keep 0.2), 80 epochs | 0.184 |
| Early stopping only (patience 5), about 35 epochs | 0.182 |

- All methods reduce overfitting, but none improves the best validation loss or the accuracy. The final network uses early stopping only.
- `lambda` is divided by the batch size (16), as in the lecture formula, so these values are not the same as in other libraries.

### Notebook 07: final evaluation (Task 9)
Logistic Regression (C=10) and SVM (linear, C=3) were tuned with cross-validation. Then the test set was used once:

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

- The best DNN is about equal to the DNN with Adam, Logistic Regression and Naive Bayes. The 95% ranges are in `results/tables/final_accuracy_ranges.csv`.
- **Mistakes:** 23 of the 73 are made by all 11 models. 22% of the headlines with 0 to 2 known words are wrong, and 3% of those with 9 or more. The most common mix-ups are Sports -> Entertainment, and Agriculture with Business.
- **Mixed headlines** (strong words of two or more categories, 401 of 1,125): the best DNN has the highest accuracy, 0.930, but Logistic Regression has 0.925. This is only 2 headlines, so the DNN has no proven advantage.

## 3. Things to know before changing anything

- **The test set has been used (Task 9). Do not change a model or a setting because of the test results.** Every choice was made with cross-validation or the validation set. If a new model is added later, say so in the report.
- **Do not make a new split.** All models must use the same files in `data/processed/splits/`. The feature files have the same row order.
- **DNN data shape:** each column is one headline, so `X_train` is `(2000, 5250)` and `Y_train` is `(5, 5250)`. This is the lab's convention.
- **The leftover batch is skipped.** 5,250 / 64 leaves 2 headlines. When that tiny batch was used, the training loss jumped from 0.07 to more than 5.
- **A learning rate of 0.5 was unstable** for the ReLU network with plain mini-batch updates.
- **K-NN needs cosine distance.** Euclidean gives only about 0.6.
- **Do not write that the DNN is clearly the best.** On the test set it is only 6 headlines ahead of Logistic Regression.

### Why the DNN does not win by a margin
These numbers come from a separate check on the validation set, with the network of notebook 03, and are not in a notebook:
- All models see the same 2,000 word scores. 73 of the DNN's 80 mistakes are also made by Random Forest, K-NN or Naive Bayes, and 33 by all three.
- Those 33 headlines have about 4 known words each, against about 7 for headlines that all four models got right.
- With fewer training headlines the DNN is behind Naive Bayes, and it catches up as the data grows (one run each): 1,312 headlines 0.889 against 0.910, 2,625 headlines 0.915 against 0.924, 5,250 headlines 0.929 against 0.917.

### Limitations to mention in the report
- For Jagbani, TV9 and Punjabi Jagran, politics headlines were collected using keywords, which makes Politics easier to predict.
- Websites are not spread evenly over the categories. For example, Punjabi Tribune has no Entertainment and only 4 Politics headlines in the balanced data.
- Only headlines are used, not full articles.
- Stopword removal also removes negation words.

## 4. What is left

**Report** (not started). All the charts are in `results/figures/` and all the tables are in `results/tables/`. Credit the cleaning in `preprocessing/` and include the limitations of section 3.

**ZIP:** everything is ready except the report.

| Deliverable | Where |
|---|---|
| Raw dataset | `data/raw/` |
| Processed dataset | `data/processed/` |
| Data collection code | `scrapers/` |
| Preprocessing notebook | `notebooks/01_preprocessing.ipynb` |
| ML notebook | `notebooks/02_ml_models.ipynb` |
| DNN notebook | `notebooks/03_dnn_from_scratch.ipynb`, 05 and 06 |
| Optimization module | `notebooks/optimizers.py`, `04_optimizers.ipynb` |
| Experimental results | `results/`, `07_final_evaluation.ipynb` |
| Report | **Missing** |

**Mandatory plots:** optimizers (`optimizer_comparison.png`), overfitting (`overfitting_analysis.png`), activations (`activation_comparison.png`), ML against DNN (`ml_vs_dnn.png`). All done.

**Recommended in the PDF, not done:** the DNN with character TF-IDF. Word and character TF-IDF were compared only with the ML models (notebook 02). It can be done on the validation set, without the test set.

**Idea for later:** a small application where a user pastes a headline and gets the category, with "not sure" for a low probability.

**Rule:** TensorFlow, Keras, PyTorch, JAX and scikit-learn's `MLPClassifier` are not allowed for the DNN. scikit-learn is fine for the other models and for calculating scores.

## 5. Code style

The notebooks follow our lab sessions:
- Names `X` and `Y`, no spaces around `=`, simple `for` loops, short comments such as `#Shuffling`.
- Written from scratch first, then compared with the in-built function where one is allowed.
- One numbered step per heading, with a short explanation before the code and "What it tells us" after the results.
- Charts are saved in `results/figures/` and tables in `results/tables/`.

## 6. Prompt for a new Claude session

Open the project folder in Claude Code, attach the assignment PDF (it is not in the repo), and paste this:

```text
I am continuing a team mini project for UCS551: Punjabi News Classification.
Tasks 1 to 9 are done. The report is left.

First read HANDOFF.md and README.md, then look at the notebooks and at
results/tables and results/figures. The attached PDF has the highest priority.

Rules:
- Do NOT commit, push or run any other git command without my approval.
- The test set has been used. Do not change any model or setting because of the
  test results.
- Do not change the data, scrapers, preprocessing or finished notebooks without
  asking me.
- Take every number from the notebooks or results/tables. If models are about
  equal, say so.
- I am a beginner. Use simple words, so that I can defend it in a viva.

Tell me the plan for the report and wait for my approval before you write it.
```
