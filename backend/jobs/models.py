from django.db import models


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    domain = models.CharField(max_length=30, blank=True, db_index=True)

    class Meta:
        db_table = "skills"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Job(models.Model):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "Full-time"
        PART_TIME = "Part-time"
        CONTRACT = "Contract"
        INTERNSHIP = "Internship"

    recruiter = models.ForeignKey("recruiters.RecruiterProfile", on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=60, blank=True)
    location = models.CharField(max_length=120, blank=True)
    employment_type = models.CharField(max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME)
    min_experience = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    skills = models.ManyToManyField(Skill, through="JobSkill", related_name="jobs")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "jobs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category"], name="idx_jobs_category"),
            models.Index(fields=["is_active", "created_at"], name="idx_jobs_active_created"),
            models.Index(fields=["location"], name="idx_jobs_location"),
        ]

    def __str__(self):
        return f"{self.title} @ {self.company}"

    def skill_names(self, importance=None):
        qs = self.job_skills.all()
        return [js.skill.name for js in qs if importance is None or js.importance == importance]

    def to_ai_payload(self):
        """Serialise the job in the shape the FastAPI matcher expects."""
        req, pref = [], []
        for js in self.job_skills.all():
            (req if js.importance == JobSkill.Importance.REQUIRED else pref).append(js.skill.name)
        return {"id": self.id, "title": self.title, "description": self.description, "category": self.category,
                "required_skills": req, "preferred_skills": pref, "min_experience": float(self.min_experience)}


class JobSkill(models.Model):
    class Importance(models.TextChoices):
        REQUIRED = "required"
        PREFERRED = "preferred"

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="job_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="job_skills")
    importance = models.CharField(max_length=10, choices=Importance.choices, default=Importance.REQUIRED)

    class Meta:
        db_table = "job_skills"
        constraints = [models.UniqueConstraint(fields=["job", "skill"], name="uniq_job_skill")]
