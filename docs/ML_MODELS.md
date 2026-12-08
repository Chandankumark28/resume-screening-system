# Data Science, Machine Learning & Deep Learning

All numbers below were produced by `python -m ai_service.training.train_all` and read from `trained_models/metrics.json` / `data/processed/statistics.json`. Re-running with the same seed reproduces them (deep-learning numbers can vary slightly across CPUs).

## 1. Datasets (synthetic, clearly labelled)
No public resume dataset could be redistributed with a permissive licence, so `scripts/generate_datasets.py` generates data from the skill taxonomy (`is_synthetic=True` on every row):

| File | Rows | Content |
|---|---|---|
| `synthetic_resumes.csv` | 2,060 (2,000 unique + 60 injected duplicates) | category, skills, experience, education, projects, certifications, generated resume text, synthetic readiness target |
| `synthetic_jobs.csv` | 350 | title, company (fictional), category, required/preferred skills, min experience, salary, description |
| `synthetic_applications.csv` | 3,952 | candidate → job, status |
| `documents/{resume,certificate,other}` | 400 images each | procedurally drawn, "scanned" (rotation, blur, noise) document layouts |
| `sample/resumes` | 6 PDF/DOCX + 1 scanned (image-only) PDF + 1 invalid file | for upload tests |

Missing values (education 4 %, experience 3 %, location 5 %, projects 2 %) and duplicates are injected on purpose so cleaning is meaningful.

## 2. Cleaning, transformation, splits (`ai_service/training/data_pipeline.py`)
1. Drop duplicate `candidate_id`s (60 removed) **before** splitting → no candidate can be in two splits.
2. Keep only taxonomy skills, recompute `num_skills`.
3. Stratified split 70/15/15 → train 1,400 / val 300 / test 300.
4. Imputation statistics (median experience, median projects, modal education) fitted on **train only**, applied to val/test.
5. Feature engineering: `education_index` (ordinal), `demand_ratio` (share of a candidate's skills that appear in ≥ 5 % of job postings), multi-hot skill vectors, TF-IDF.
An assertion verifies zero train/test overlap; `cleaning_report.json` records every step.

## 3. EDA & statistical analysis (`notebooks/01_exploratory_data_analysis.ipynb`, figures in `docs/figures/`)
| Figure | File |
|---|---|
| Most demanded skills | `01_most_demanded_skills.png` |
| Candidate skill distribution | `02_candidate_skill_distribution.png` |
| Job category distribution | `03_job_category_distribution.png` |
| Experience distribution | `04_experience_distribution.png` |
| Application statistics | `05_application_statistics.png` |
| Skill gap (demand − supply) | `06_skill_gap_analysis.png` |
| Correlation heatmap | `07_correlation_heatmap.png` |

**Findings (train split, α = 0.05)**
* **Most demanded skills:** git (100 of 350 postings), python (97), docker (80), javascript (60), rest api (56), mysql (51) — cross-cutting skills dominate demand.
* **Largest under-supplied skills** (demand share − supply share): python +1.66 pp, git +1.60 pp, docker +1.28 pp, css +0.95 pp, javascript +0.77 pp.
* **Experience vs. category — one-way ANOVA:** F = 1.51, p = 0.171 → no significant difference (consistent with the generator, which samples experience independently of category).
* **Category × education — χ² test:** χ² = 23.0, dof = 18, p = 0.190 → independent.
* **Experience ↔ readiness — Pearson:** r = 0.740, p ≈ 1.6e-242 → strong positive correlation (experience carries the largest weight in the synthetic target).
* **#skills ↔ readiness — Spearman:** ρ = 0.220, p ≈ 7.4e-17 → weak positive monotonic association.
* **Skills per candidate, ML Engineer vs. Data Analyst — Welch t-test:** 9.61 vs 9.28, t = 1.36, p = 0.174 → not significant.
* Experience is right-skewed (gamma-distributed), so the **median** is used for imputation.

## 4. Models
### A. Job recommendation — TF-IDF + cosine similarity (`recommendation/matcher.py`)
TF-IDF (unigrams + bigrams, sublinear tf, custom token pattern that keeps `c++`, `node.js`, `ci/cd`) fitted on train resumes + job postings. Score = 35 % text cosine + 45 % required-skill coverage + 10 % preferred coverage + 10 % experience fit. Unit tests assert that a relevant job outranks an irrelevant one and that every component is in range. The weights are a documented design choice, not learned (no ground-truth relevance labels exist).

### B. Classification — job category (`classification/category_classifier.py`)
Features: TF-IDF over the skill list + scaled numeric features (resume free text deliberately excluded because generated resumes contain job titles, which would leak the label).
| Model (validation macro-F1) | |
|---|---|
| Logistic Regression | **0.9967** (selected) |
| Linear SVC | 0.9934 |
| Random Forest | 0.9900 |

**Test:** accuracy 0.990, precision (macro) 0.990, recall (macro) 0.990, F1 (macro) 0.990. Confusion matrix: `docs/figures/cm_category_classifier.png`; residual errors are between overlapping roles (e.g. Full Stack vs Backend/Frontend). The near-perfect score reflects separable synthetic skill pools.

### C. Regression — experimental readiness score (`regression/readiness_model.py`)
Target = invented formula + Gaussian noise (σ = 5) — **not a hiring signal**; every API response carries a disclaimer.
| Validation | MAE | RMSE | R² |
|---|---|---|---|
| Ridge | 4.891 | 6.447 | 0.790 |
| Random Forest | 4.622 | 6.224 | 0.804 |
| Gradient Boosting | **4.200** | 5.648 | 0.838 |

**Test (Gradient Boosting):** MAE 4.299, RMSE 5.729, R² 0.828, vs. baseline MAE 11.312 (predict train mean). Since the target noise has σ = 5, an RMSE near 5 is close to the best achievable. Feature importance: experience 0.69, projects 0.12, #skills 0.07, education 0.05, demand ratio 0.04, certifications 0.03.

### D. Clustering — K-Means (`clustering/skill_clusters.py`)
Skills → TF-IDF → TruncatedSVD(20) → L2 normalise → K-Means. k chosen by train silhouette: k=4 0.217, 5 0.254, 6 0.296, **7 0.322**, 8 0.285, 9 0.257. **Test silhouette 0.371**; adjusted Rand index vs. true category 0.985. Clusters are named by majority category: Frontend Developer, Machine Learning Engineer, Backend Developer, Data Analyst, DevOps Engineer, Full Stack Developer, Mobile Developer.

### E. Evaluation summary
Classification → accuracy / precision / recall / F1 / confusion matrix; regression → MAE / RMSE / R² + naive baseline; clustering → silhouette (+ ARI). Models are saved with joblib (`trained_models/*.joblib`).

## 5. Deep-learning experiments (kept separate by design)
| Experiment | Framework | Input → Output | Test result |
|---|---|---|---|
| Skill-category classifier | TensorFlow/Keras MLP (128-64, dropout, early stopping; 32 epochs) | multi-hot skills + numeric → 7 categories | accuracy 0.993, macro-F1 0.993 |
| Document-type CNN | Keras CNN (3×Conv-Pool, GAP, dense; 40 epochs) on OpenCV-preprocessed 64×64 grayscale | scanned image → resume / certificate / other | accuracy 1.000 (train 840 / val 180 / test 180) |
| Seniority classifier | PyTorch MLP (256-64, dropout, Adam, early stopping; 12 epochs) | TF-IDF of **digit-free** resume text → Junior / Mid / Senior | accuracy 0.608, macro-F1 0.574 vs majority baseline 0.461 |

Interpretation:
* The Keras MLP matches scikit-learn — a neural network adds nothing on this small tabular problem; it is included to demonstrate the workflow.
* The CNN only learns **visual layout**; it does not understand resume content. Its perfect score is on synthetic drawings; real-scan accuracy is unknown.
* The PyTorch task is intentionally hard: with digits removed the model must infer seniority from indirect cues (number of positions/projects), and it beats the baseline by ~15 points.

## 6. OpenCV preprocessing (`preprocessing/image_preprocessing.py`)
Grayscale → upscale to ~300 DPI width (cubic) → median blur + non-local-means denoising → adaptive Gaussian threshold → deskew (min-area-rect angle). The CNN uses grayscale → Gaussian blur → resize 64×64 → scale to [0,1].
