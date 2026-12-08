# Publishing to GitHub

1. Check that nothing secret is tracked: `.env`, `backend/media/` and `db.sqlite3` are listed in `.gitignore`.
```powershell
git init
```
```powershell
git add .
```
```powershell
git status          # confirm .env is NOT listed
```
```powershell
git commit -m "AI-powered resume screening and job recommendation system"
```
2. Create an empty repository on github.com (no README), then:
```powershell
git branch -M main
```
```powershell
git remote add origin https://github.com/<your-username>/resume-screening-system.git
```
```powershell
git push -u origin main
```
(or with GitHub CLI: `gh repo create resume-screening-system --public --source . --push`)

3. Repository polish: add topics (`django`, `fastapi`, `machine-learning`, `nlp`, `resume-parser`, `mysql`, `docker`), pin the repo, and add `docs/screenshots/06_resume_analysis.png` as the social preview.
4. Size: trained models (~4.5 MB) and data (~23 MB) are small enough to commit; for larger artefacts use Git LFS (`git lfs track "*.keras" "*.pt"`).
5. Optional CI: a GitHub Actions workflow can run `python -m pytest` and the Django tests against a `mysql:8.4` service container.
