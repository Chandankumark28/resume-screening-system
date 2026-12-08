"""
Skill taxonomy used across the whole project.

Each canonical skill maps to a domain and a list of aliases that may appear
in resumes or job descriptions. The taxonomy is the single source of truth
for: skill extraction, synthetic dataset generation, multi-hot feature
vectors for the neural networks, and the seeded `skills` MySQL table.
"""

SKILLS: dict[str, dict] = {
    # ---- Programming languages ----
    "python": {"domain": "language", "aliases": ["python3"]},
    "java": {"domain": "language", "aliases": []},
    "javascript": {"domain": "language", "aliases": ["js", "ecmascript", "es6"]},
    "typescript": {"domain": "language", "aliases": []},
    "sql": {"domain": "language", "aliases": ["structured query language"]},
    "c++": {"domain": "language", "aliases": ["cpp"]},
    "c#": {"domain": "language", "aliases": ["csharp"]},
    "go": {"domain": "language", "aliases": ["golang"]},
    "kotlin": {"domain": "language", "aliases": []},
    "swift": {"domain": "language", "aliases": []},
    "dart": {"domain": "language", "aliases": []},
    "bash": {"domain": "language", "aliases": ["shell scripting", "shell script"]},
    "r": {"domain": "language", "aliases": ["r programming"]},
    "html": {"domain": "language", "aliases": ["html5"]},
    "css": {"domain": "language", "aliases": ["css3"]},
    # ---- Backend frameworks ----
    "django": {"domain": "backend", "aliases": []},
    "django rest framework": {"domain": "backend", "aliases": ["drf"]},
    "flask": {"domain": "backend", "aliases": []},
    "fastapi": {"domain": "backend", "aliases": ["fast api"]},
    "spring boot": {"domain": "backend", "aliases": ["springboot", "spring"]},
    "node.js": {"domain": "backend", "aliases": ["nodejs", "node js", "node"]},
    "express": {"domain": "backend", "aliases": ["express.js", "expressjs"]},
    "rest api": {"domain": "backend", "aliases": ["rest apis", "restful api", "restful apis", "rest"]},
    "graphql": {"domain": "backend", "aliases": []},
    "microservices": {"domain": "backend", "aliases": ["microservice architecture"]},
    "jwt": {"domain": "backend", "aliases": ["json web token", "json web tokens"]},
    # ---- Frontend ----
    "react": {"domain": "frontend", "aliases": ["react.js", "reactjs"]},
    "angular": {"domain": "frontend", "aliases": ["angularjs"]},
    "vue.js": {"domain": "frontend", "aliases": ["vue", "vuejs"]},
    "redux": {"domain": "frontend", "aliases": []},
    "tailwind css": {"domain": "frontend", "aliases": ["tailwind"]},
    "bootstrap": {"domain": "frontend", "aliases": []},
    "webpack": {"domain": "frontend", "aliases": []},
    "figma": {"domain": "frontend", "aliases": []},
    "jest": {"domain": "frontend", "aliases": []},
    # ---- Databases ----
    "mysql": {"domain": "database", "aliases": []},
    "postgresql": {"domain": "database", "aliases": ["postgres"]},
    "mongodb": {"domain": "database", "aliases": ["mongo"]},
    "redis": {"domain": "database", "aliases": []},
    "sqlite": {"domain": "database", "aliases": []},
    # ---- Data / analytics ----
    "pandas": {"domain": "data", "aliases": []},
    "numpy": {"domain": "data", "aliases": []},
    "excel": {"domain": "data", "aliases": ["ms excel", "microsoft excel", "advanced excel"]},
    "power bi": {"domain": "data", "aliases": ["powerbi"]},
    "tableau": {"domain": "data", "aliases": []},
    "statistics": {"domain": "data", "aliases": ["statistical analysis", "statistical modeling"]},
    "data visualization": {"domain": "data", "aliases": ["data visualisation", "dashboards"]},
    "matplotlib": {"domain": "data", "aliases": []},
    "seaborn": {"domain": "data", "aliases": []},
    "data cleaning": {"domain": "data", "aliases": ["data wrangling", "data preprocessing"]},
    "exploratory data analysis": {"domain": "data", "aliases": ["eda"]},
    "spark": {"domain": "data", "aliases": ["pyspark", "apache spark"]},
    # ---- Machine learning ----
    "machine learning": {"domain": "ml", "aliases": ["ml"]},
    "deep learning": {"domain": "ml", "aliases": []},
    "scikit-learn": {"domain": "ml", "aliases": ["sklearn", "scikit learn"]},
    "tensorflow": {"domain": "ml", "aliases": ["tf2"]},
    "keras": {"domain": "ml", "aliases": []},
    "pytorch": {"domain": "ml", "aliases": ["torch"]},
    "nlp": {"domain": "ml", "aliases": ["natural language processing"]},
    "computer vision": {"domain": "ml", "aliases": []},
    "opencv": {"domain": "ml", "aliases": ["open cv"]},
    "cnn": {"domain": "ml", "aliases": ["convolutional neural network", "convolutional neural networks"]},
    "mlops": {"domain": "ml", "aliases": []},
    # ---- Cloud / DevOps ----
    "aws": {"domain": "cloud", "aliases": ["amazon web services", "ec2", "s3"]},
    "azure": {"domain": "cloud", "aliases": ["microsoft azure"]},
    "gcp": {"domain": "cloud", "aliases": ["google cloud", "google cloud platform"]},
    "docker": {"domain": "devops", "aliases": ["containerization"]},
    "kubernetes": {"domain": "devops", "aliases": ["k8s"]},
    "jenkins": {"domain": "devops", "aliases": []},
    "terraform": {"domain": "devops", "aliases": []},
    "ansible": {"domain": "devops", "aliases": []},
    "ci/cd": {"domain": "devops", "aliases": ["cicd", "ci cd", "continuous integration"]},
    "linux": {"domain": "devops", "aliases": ["ubuntu", "unix"]},
    "monitoring": {"domain": "devops", "aliases": ["prometheus", "grafana"]},
    "git": {"domain": "tools", "aliases": ["github", "gitlab", "version control"]},
    # ---- Mobile ----
    "android": {"domain": "mobile", "aliases": ["android sdk"]},
    "ios": {"domain": "mobile", "aliases": []},
    "flutter": {"domain": "mobile", "aliases": []},
    "react native": {"domain": "mobile", "aliases": []},
    "firebase": {"domain": "mobile", "aliases": []},
    # ---- Soft / process skills ----
    "agile": {"domain": "soft", "aliases": ["scrum", "kanban"]},
    "communication": {"domain": "soft", "aliases": ["communication skills"]},
    "teamwork": {"domain": "soft", "aliases": ["team player", "collaboration"]},
    "problem solving": {"domain": "soft", "aliases": ["problem-solving", "analytical skills"]},
    "leadership": {"domain": "soft", "aliases": ["team lead", "mentoring"]},
}

# Ordered list: index positions are used for multi-hot encoding in the
# Keras / PyTorch models, so the order must never change once models are trained.
SKILL_LIST: list[str] = sorted(SKILLS.keys())

# Job categories used for classification, clustering labels and synthetic data.
CATEGORY_SKILLS: dict[str, list[str]] = {
    "Backend Developer": [
        "python", "django", "django rest framework", "flask", "fastapi", "rest api", "sql",
        "mysql", "postgresql", "redis", "docker", "git", "java", "spring boot",
        "microservices", "jwt", "linux",
    ],
    "Frontend Developer": [
        "html", "css", "javascript", "typescript", "react", "angular", "vue.js", "redux",
        "tailwind css", "bootstrap", "webpack", "figma", "jest", "git",
    ],
    "Full Stack Developer": [
        "javascript", "typescript", "react", "node.js", "express", "mongodb", "html", "css",
        "python", "django", "sql", "mysql", "docker", "git", "rest api", "graphql",
    ],
    "Data Analyst": [
        "sql", "excel", "power bi", "tableau", "python", "pandas", "numpy", "statistics",
        "data visualization", "matplotlib", "seaborn", "data cleaning",
        "exploratory data analysis", "r", "mysql",
    ],
    "Machine Learning Engineer": [
        "python", "machine learning", "deep learning", "scikit-learn", "tensorflow",
        "keras", "pytorch", "nlp", "computer vision", "opencv", "cnn", "pandas", "numpy",
        "statistics", "mlops", "spark", "docker",
    ],
    "DevOps Engineer": [
        "aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "terraform", "ansible",
        "ci/cd", "linux", "bash", "monitoring", "git", "python", "go",
    ],
    "Mobile Developer": [
        "android", "kotlin", "java", "swift", "ios", "flutter", "dart", "react native",
        "firebase", "git", "rest api", "javascript",
    ],
}
CATEGORIES: list[str] = sorted(CATEGORY_SKILLS.keys())

SOFT_SKILLS = [s for s, meta in SKILLS.items() if meta["domain"] == "soft"]

EDUCATION_LEVELS = ["None", "Diploma", "Bachelor", "Master", "PhD"]
