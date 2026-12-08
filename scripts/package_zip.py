"""Create dist/resume-screening-system.zip - the GitHub-ready source tree WITHOUT secrets or local artefacts."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "resume-screening-system.zip"
EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".ipynb_checkpoints", "dist", "media", "staticfiles", ".git", ".venv", "venv"}
EXCLUDE_FILES = {".env", "db.sqlite3"}


def main():
    OUT.parent.mkdir(exist_ok=True)
    count = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(ROOT.rglob("*")):
            rel = path.relative_to(ROOT)
            if path.is_dir() or any(p in EXCLUDE_DIRS for p in rel.parts) or path.name in EXCLUDE_FILES or path.suffix == ".pyc":
                continue
            z.write(path, Path("resume-screening-system") / rel)
            count += 1
    with zipfile.ZipFile(OUT) as z:
        assert not any(n.endswith("/.env") for n in z.namelist()), ".env must never be packaged"
    print(f"{OUT} - {count} files, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
