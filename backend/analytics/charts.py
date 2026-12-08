"""Server-side Matplotlib/Seaborn charts rendered to PNG (used for reports / downloads)."""
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

CHARTS = {
    "most-demanded-skills": ("most_demanded_skills", "Most demanded skills (active jobs)"),
    "job-categories": ("job_category_distribution", "Active jobs by category"),
    "candidate-skills": ("candidate_top_skills", "Most common candidate skills"),
    "experience": ("experience_distribution", "Candidate experience (years)"),
    "application-status": ("application_status", "Applications by status"),
    "skill-gap": ("skill_gap", "Skill gap: demand minus supply (pp)"),
}


def render(name: str, stats: dict) -> bytes:
    key, title = CHARTS[name]
    rows = stats.get(key) or []
    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    if rows:
        labels = [r["label"] for r in rows]
        values = [r["value"] for r in rows]
        sns.barplot(x=values, y=labels, ax=ax, color="#2563eb", orient="h")
    else:
        ax.text(0.5, 0.5, "No data yet", ha="center", va="center", transform=ax.transAxes)
    ax.set_title(title)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    return buf.getvalue()
