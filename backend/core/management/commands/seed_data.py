"""
Seed the database with skills, demo accounts and SYNTHETIC sample records.

    python manage.py seed_data            # idempotent-ish: skips if demo data exists
    python manage.py seed_data --reset    # delete previously seeded records first

Demo account password comes from the DEMO_PASSWORD environment variable; if it
is not set a random one is generated and printed once. No password is stored
in the source code. Synthetic candidates get unusable passwords (cannot log in).
All model outputs stored here come from the real AI service.
"""
import os
import random
import secrets
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from ai_service.skill_extraction.skills_db import SKILLS
from applications.models import Application
from authentication.models import User
from candidates.models import CandidateProfile, CandidateSkill
from common import ai_client
from jobs.models import Job, JobSkill, Skill
from recommendations.models import ModelPrediction
from recommendations.services import refresh_recommendations
from recruiters.models import RecruiterProfile
from resumes.models import Resume
from resumes.services import process_resume

DATA = settings.PROJECT_ROOT / "data"
DEMO_DOMAIN = "example.com"  # reserved documentation domain - never a real mailbox


class Command(BaseCommand):
    help = "Seed skills, demo users, synthetic jobs/candidates/applications"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true")
        parser.add_argument("--jobs", type=int, default=60)
        parser.add_argument("--candidates", type=int, default=60)
        parser.add_argument("--seed", type=int, default=7)

    def handle(self, *args, **opts):
        rng = random.Random(opts["seed"])
        if opts["reset"]:
            deleted = User.objects.filter(email__endswith=f"@{DEMO_DOMAIN}").delete()
            self.stdout.write(f"Removed previous seed data: {deleted[0]} rows")
        elif User.objects.filter(email=f"candidate@{DEMO_DOMAIN}").exists():
            self.stdout.write(self.style.WARNING("Seed data already present (use --reset to recreate)."))
            return

        for name, meta in SKILLS.items():
            Skill.objects.get_or_create(name=name, defaults={"domain": meta["domain"]})
        self.stdout.write(f"Skills: {Skill.objects.count()}")

        env_password = os.getenv("DEMO_PASSWORD")
        password = env_password or secrets.token_urlsafe(12)

        jobs_df = pd.read_csv(DATA / "processed" / "jobs_clean.csv")
        cands_df = pd.read_csv(DATA / "processed" / "resumes_train.csv")
        with transaction.atomic():
            recruiters = self._recruiters(jobs_df, password)
            jobs = self._jobs(jobs_df, recruiters, opts["jobs"], rng)
            candidates = self._candidates(cands_df, opts["candidates"], rng)
            self._applications(candidates, jobs, rng)
        demo = self._demo_candidate(password)

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(recruiters)} recruiters, {len(jobs)} jobs, {len(candidates)} synthetic candidates, "
            f"{Application.objects.count()} applications, demo candidate resume status: {demo}"))
        self.stdout.write("Demo logins: candidate@example.com, recruiter@example.com, recruiter2@example.com, recruiter3@example.com")
        if not env_password:
            self.stdout.write(self.style.WARNING(f"DEMO_PASSWORD not set - generated password for demo accounts: {password}"))
        else:
            self.stdout.write("Demo password: value of DEMO_PASSWORD in your .env")

    # ------------------------------------------------------------------ parts
    def _recruiters(self, jobs_df, password):
        companies = jobs_df["company"].value_counts().index[:3]
        out = []
        for i, company in enumerate(companies):
            email = f"recruiter@{DEMO_DOMAIN}" if i == 0 else f"recruiter{i + 1}@{DEMO_DOMAIN}"
            user = User.objects.create_user(email=email, password=password, role="recruiter")
            out.append(RecruiterProfile.objects.create(user=user, full_name=f"Demo Recruiter {i + 1}", company_name=company,
                                                       designation="Talent Acquisition Lead"))
        return out

    def _jobs(self, jobs_df, recruiters, n, rng):
        sample = jobs_df.groupby("category").head(max(1, n // 7)).head(n)
        jobs = []
        for _, row in sample.iterrows():
            rec = next((r for r in recruiters if r.company_name == row["company"]), rng.choice(recruiters))
            job = Job.objects.create(recruiter=rec, title=row["title"], company=rec.company_name,
                                     description=row["description"].replace(row["company"], rec.company_name),
                                     category=row["category"], location=row["location"], employment_type=row["employment_type"],
                                     min_experience=row["min_experience"], salary_min=row["salary_min"], salary_max=row["salary_max"])
            for s in row["required_skills"].split(";"):
                JobSkill.objects.create(job=job, skill=Skill.objects.get(name=s), importance="required")
            for s in row["preferred_skills"].split(";"):
                if not job.job_skills.filter(skill__name=s).exists():
                    JobSkill.objects.create(job=job, skill=Skill.objects.get(name=s), importance="preferred")
            jobs.append(job)
        return jobs

    def _candidates(self, df, n, rng):
        sample = df.groupby("category").head(max(1, n // 7)).head(n)
        out = []
        for _, row in sample.iterrows():
            user = User.objects.create_user(email=f"{row['candidate_id'].lower()}@{DEMO_DOMAIN}", password=None, role="candidate")
            user.set_unusable_password()
            user.save()
            skills = row["skills"].split(";")
            profile = CandidateProfile.objects.create(
                user=user, full_name=row["name"], location=row["location"], is_synthetic=True,
                headline=f"Synthetic sample candidate ({row['category']})", years_experience=row["years_experience"],
                education_level=row["education_level"], summary=row["resume_text"][:1000])
            for s in skills:
                CandidateSkill.objects.create(candidate=profile, skill=Skill.objects.get(name=s), source="manual")
            features = {"skills": skills, "years_experience": float(row["years_experience"]),
                        "education_level": row["education_level"], "num_projects": int(row["num_projects"]),
                        "num_certifications": int(row["num_certifications"])}
            cls = ai_client.classify(features)
            ready = ai_client.predict("readiness_regressor", features)["prediction"]
            profile.predicted_category = cls["category"]["category"]
            profile.cluster_name = cls["cluster"]["cluster_name"]
            profile.readiness_score = ready["readiness_score"]
            profile.save()
            for name, pred in (("category_classifier", cls["category"]), ("skill_clusters", cls["cluster"]),
                               ("readiness_regressor", ready)):
                ModelPrediction.objects.create(candidate=profile, model_name=name, model_version="1.0",
                                               prediction=pred, confidence=pred.get("confidence"))
            out.append(profile)
        return out

    def _applications(self, candidates, jobs, rng):
        for job in jobs:
            same = [c for c in candidates if c.predicted_category == job.category]
            other = [c for c in candidates if c.predicted_category != job.category]
            chosen = rng.sample(same, min(len(same), rng.randint(3, 6))) + rng.sample(other, rng.randint(0, 2))
            if not chosen:
                continue
            for c in chosen:
                Application.objects.get_or_create(candidate=c, job=job, defaults={
                    "status": rng.choices(["applied", "reviewing", "shortlisted", "rejected"], [4, 3, 2, 2])[0]})
            ranking = ai_client.rank_candidates(job.to_ai_payload(), [c.to_ai_payload() for c in chosen])["ranking"]
            for r in ranking:
                Application.objects.filter(job=job, candidate_id=r["candidate_id"]).update(match_score=r["match_score"])

    def _demo_candidate(self, password):
        user = User.objects.create_user(email=f"candidate@{DEMO_DOMAIN}", password=password, role="candidate")
        profile = CandidateProfile.objects.create(user=user, full_name="Ananya Iyer", location="Bengaluru",
                                                  headline="Machine Learning Engineer")
        sample = DATA / "sample" / "resumes" / "ananya_iyer.pdf"
        content = Path(sample).read_bytes()
        resume = Resume(candidate=profile, original_filename=sample.name, file_type="pdf", file_size=len(content))
        resume.file.save(sample.name, ContentFile(content), save=True)
        try:
            process_resume(resume)
            refresh_recommendations(profile)
        except ai_client.AIServiceError as exc:
            return f"failed ({exc.detail})"
        return resume.status
