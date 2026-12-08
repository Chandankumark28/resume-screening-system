# Resume-ready project description

**AI-Powered Resume Screening & Job Recommendation System** — *Python, Django REST Framework, FastAPI, MySQL, scikit-learn, TensorFlow/Keras, PyTorch, OpenCV, Docker, AWS*

* Built a full-stack recruitment platform with **Django REST Framework** (JWT auth, role-based permissions, 11-table **MySQL** schema, pagination/search/filtering) and a separate **FastAPI** inference micro-service connected through an authenticated REST interface.
* Implemented a resume-processing pipeline for PDF/DOCX with file-signature validation, **OpenCV** preprocessing and **Tesseract OCR** for scanned pages, NLP cleaning, and rule-based extraction of 85 skills, education level and years of experience.
* Developed a **TF-IDF + cosine similarity** job recommender with an explainable match score (text similarity, required/preferred skill coverage, experience fit), used for candidate job recommendations and recruiter candidate ranking.
* Trained and evaluated **scikit-learn** models with validation-based model selection and leakage-free splits: category classifier (macro-F1 0.99 on synthetic test data), experimental readiness regressor (R² 0.83, MAE 4.3 vs. 11.3 baseline), and K-Means skill clustering (silhouette 0.37).
* Ran separate deep-learning experiments: a **Keras** MLP classifier, a **CNN** document-image classifier and a **PyTorch** seniority classifier on digit-free resume text (0.61 accuracy vs. a 0.46 baseline).
* Performed **EDA and statistical testing** (ANOVA, χ², Pearson/Spearman, Welch t-test) with Pandas, NumPy, Matplotlib and Seaborn, and built recruiter analytics dashboards.
* Wrote 75+ automated tests (Django API/DB/auth/upload, FastAPI endpoints, ML models), containerised both services with **Docker Compose**, and documented an **AWS** EC2 + RDS + S3 deployment with IAM least-privilege.

*Short version (one line):* Full-stack AI recruitment platform (Django REST + FastAPI + MySQL) with resume parsing/OCR, TF-IDF job matching, scikit-learn, Keras/CNN and PyTorch models, Dockerised with an AWS deployment guide.
