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
- The update rules are in `notebooks/optimizers.py` (the optimization module, NumPy only). Each rule was checked against a calculation by hand.
- With the settings of notebook 03, the new training loop gives exactly the same losses.
- Same network, same starting weights (seed 3), 40 epochs. The learning rate of each optimizer was chosen on the validation set.

| Optimizer | Learning rate | Updates | Training time | Best epoch | Val loss (best) | Val accuracy (best) | Val loss (epoch 40) |
|---|---|---|---|---|---|---|---|
| Batch GD | 0.5 | 40 | 4 s | 40 | 1.479 | 0.753 | 1.479 |
| SGD | 0.01 | 210,000 | 257 s | 3 | 0.212 | 0.931 | 0.378 |
| Mini-batch GD | 0.2 | 3,280 | 10 s | 18 | 0.198 | 0.932 | 0.217 |
| Momentum | 0.01 | 3,280 | 11 s | 24 | 0.204 | 0.931 | 0.213 |
| RMSProp | 0.001 | 3,280 | 13 s | 4 | 0.192 | 0.929 | 0.597 |
| Adam | 0.001 | 3,280 | 18 s | 4 | 0.190 | 0.928 | 0.399 |

- **Apart from Batch GD they are about equal in accuracy.** They differ in speed and stability. This held for 3 seeds.
- Batch GD is behind only because it makes 1 update per epoch. With 1000 epochs it reaches 0.934.
- RMSProp and Adam overfit after about epoch 4. SGD is the least stable.

### Notebook 05: tuning the DNN (Task 7)
- Our own tuning procedure, 50 epochs per run, compared using the lowest validation loss. First one setting is changed at a time, then a random search with 30 combinations, then the top 3 are repeated with 3 seeds.
- **Chosen:** 1 hidden layer of 128 neurons, Leaky ReLU, Xavier, Adam, learning rate 0.0001, batch size 16, about 33 epochs. Saved in `results/tables/dnn_best_settings.json`.

| Network (average of 3 seeds) | Val loss | Val accuracy | Time for 50 epochs |
|---|---|---|---|
| Chosen | 0.182 | 0.931 | 60 s |
| Search 1: 64 and 32 neurons, Tanh, Adam 0.0001, batch 16 | 0.183 | 0.932 | 30 s |
| Basic: 128 and 64 neurons, ReLU, Adam 0.001, batch 64 | 0.187 | 0.929 | 19 s |
| Search 3: 16 neurons, Tanh, Adam 0.001, batch 128 | 0.190 | 0.929 | 2 s |

- **These four are about equal.** Do not write that tuning made the network clearly better.
- The learning rate and optimizer matter the most. More hidden layers are slightly worse. With Adam, the activation and starting weights make no difference.
- Longer training only overfits: with 200 epochs the validation loss rises from 0.18 to 0.50.
- **Features for the DNN** (basic network, average of 3 seeds): 2,000 Chi-square words 0.929, all 5,293 words 0.936, characters 0.935. All words had a lower validation loss for every seed.

## 3. Things to know before changing anything

- **Do not use the test set until Task 9.** Every choice so far was made with cross-validation or the validation set.
- **Do not make a new split.** All models must use the same files in `data/processed/splits/`. The feature files have the same row order.
- **DNN data shape:** each column is one headline, so `X_train` is `(2000, 5250)` and `Y_train` is `(5, 5250)`. This is the lab's convention.
- **The leftover batch is skipped.** 5,250 / 64 leaves 2 headlines. When that tiny batch was used, the training loss jumped from 0.07 to more than 5.
- **A learning rate of 0.5 was unstable** for the ReLU network with plain mini-batch updates.
- **Training times** in notebook 04 were measured on a different computer from notebook 03, so do not compare the two.
- **With RMSProp or Adam, use few epochs** (about 4) or early stopping. The validation loss doubles or triples by epoch 40.
- **K-NN needs cosine distance.** Euclidean gives only about 0.6.
- **The top four models are about equal.** The DNN is 4 headlines ahead of Random Forest out of 1,125. Do not write that one is clearly the best.

### Why the DNN does not win by a margin
These numbers come from a separate check on the validation set and are not in a notebook:
- All models see the same 2,000 word scores. 73 of the DNN's 80 mistakes are also made by Random Forest, K-NN or Naive Bayes, and 33 by all three.
- Those 33 headlines have about 4 known words each, against about 7 for headlines that all four models got right.
- With fewer training headlines the DNN is behind Naive Bayes, and it catches up as the data grows (one run each): 1,312 headlines 0.889 against 0.910, 2,625 headlines 0.915 against 0.924, 5,250 headlines 0.929 against 0.917.

### Limitations to mention in the report
- For Jagbani, TV9 and Punjabi Jagran, politics headlines were collected using keywords, which makes Politics easier to predict.
- Websites are not spread evenly over the categories. For example, Punjabi Tribune has no Entertainment and only 4 Politics headlines in the balanced data.
- Only headlines are used, not full articles.
- Stopword removal also removes negation words.

## 4. What is left

This list was checked against the assignment PDF.

**Task 8. Regularization (next).** L1, L2, inverted dropout and early stopping, all from scratch, compared with the network without regularization. Use the training and validation loss curves to discuss overfitting and underfitting. A regularization comparison plot is needed.

**Task 9. Final evaluation.** All models on the same test set, once: accuracy, precision, recall, macro and weighted F1, confusion matrix, ROC-AUC where it applies, training time and inference time, in one comparison table. An ML against DNN plot is mandatory. Then an error analysis of misclassified headlines.
- The assignment's sample table has Logistic Regression, Decision Tree, Random Forest, SVM, and **five DNN rows**: Mini-batch GD, Momentum, RMSProp, Adam and the best configuration. Logistic Regression and SVM are not tuned yet.
- A training time comparison plot is also needed.
- Decide whether the final DNN uses the 2,000 selected words or all the words (see notebook 05), before looking at the test set.
- Idea to try: a separate score for **mixed headlines**, which contain strong words from two or more categories, to see if the DNN handles them better. Decide the rule for "mixed" before looking at the model scores, and report the result whichever model wins. This has not been tested.

**Report:** methodology, experiments, observations and conclusions. The PDF also asks for the data sources, how the data was collected and labelled, and privacy, ethical collection and the usage policies of the websites. Education is in the PDF's suggested labels for this topic but not in our data, so check with the teacher that five categories are fine.

**ZIP:** raw dataset, processed dataset, data collection code, preprocessing notebook, ML notebook, DNN notebook, optimization module, experimental results and report.

**Rule:** TensorFlow, Keras, PyTorch, JAX and scikit-learn's `MLPClassifier` are not allowed for the DNN. scikit-learn is fine for the other models and for calculating scores.

## 5. Code style

The notebooks follow our lab sessions:
- Names `X` and `Y`, no spaces around `=`, simple `for` loops, short comments such as `#Shuffling`.
- Written from scratch first, then compared with the in-built function where one is allowed.
- One numbered step per heading, with a short explanation before the code and "What it tells us" after the results.
- Charts are saved in `results/figures/` and tables in `results/tables/`.

## 6. Prompt for a new Claude session

Open the project folder in Claude Code, attach the assignment PDF and the lab notebook `NeuralNet.ipynb` (neither is in the repo), and paste this:

```text
I am continuing a team mini project for UCS551: Punjabi News Classification.
We classify Punjabi headlines into Agriculture, Business, Entertainment,
Politics and Sports. Tasks 1 to 7 are done. I am working on Task 8 onwards.

First read HANDOFF.md and README.md, then notebooks/03_dnn_from_scratch.ipynb
and notebooks/05_dnn_tuning.ipynb. Look at the other notebooks when you need their details. I have attached the
assignment PDF and our Neural Network lab notebook. If anything in HANDOFF.md
disagrees with the PDF, follow the PDF and tell me.

Rules:
- Do not use the test set until the final evaluation (Task 9).
- Use the existing split and feature files. Do not create new ones.
- Do not change data/raw, scrapers, preprocessing or notebooks 01 to 05
  without asking me.
- Write the DNN and the optimizers with NumPy only. TensorFlow, Keras,
  PyTorch, JAX and MLPClassifier are not allowed.
- Follow the lab session style described in HANDOFF.md.
- Do not commit or push unless I ask.

How to work with me:
- I am a beginner. Do one task at a time and explain it in simple words, so
  that I can defend it in a viva.
- Before you write code for a task, tell me the plan and wait for my approval.
- Run the notebook and check the results and charts before you say it is done.
  If a result looks strange, find the reason.
- Report results honestly. If two models are about equal, say so.
- When a task is finished, update the status in README.md and HANDOFF.md.

Start with Task 8 (regularization). Read the files, tell me in a few lines what you
understood, and give me your plan for Task 8.
```
