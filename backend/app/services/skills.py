import re


SKILL_ALIASES = {

    "python": ["python"],

    "java": ["java"],

    "javascript": ["javascript", "js"],

    "typescript": ["typescript"],

    "c++": ["c++", "cpp"],

    "c#": ["c#", "c sharp"],

    "golang": [
        "golang",
        "go language",
        "go programming language"
    ],

    "rust": ["rust"],

    "ruby": ["ruby"],

    "php": ["php"],

    "kotlin": ["kotlin"],

    "swift": ["swift"],

    "scala": ["scala"],

    "bash": ["bash", "shell scripting"],

    "grpc": ["grpc"],

    "graphql": ["graphql"],

    "elasticsearch": ["elasticsearch"],

    "prometheus": ["prometheus"],

    "grafana": ["grafana"],

    "nginx": ["nginx"],

    "ansible": ["ansible"],

    "jenkins": ["jenkins"],

    "rabbitmq": ["rabbitmq"],

    "distributed systems": ["distributed systems"],

    "microservices": ["microservices"],

    "system design": ["system design"],

    "computer networking": [
        "computer networks",
        "computer networking"
    ],

    "sql": ["sql"],

    "postgresql": [
        "postgresql",
        "postgres"
    ],

    "mysql": ["mysql"],

    "mongodb": ["mongodb", "mongo db"],

    "redis": ["redis"],

    "pgvector": ["pgvector"],

    "fastapi": ["fastapi", "fast api"],

    "django": ["django"],

    "flask": ["flask"],

    "rest apis": [
        "rest api",
        "rest apis",
        "restful",
        "restful api"
    ],

    "react": [
        "react",
        "react.js",
        "reactjs"
    ],

    "next.js": [
        "next.js",
        "nextjs"
    ],

    "node.js": [
        "node.js",
        "nodejs"
    ],

    "tailwind css": [
        "tailwind",
        "tailwind css"
    ],

    "docker": ["docker"],

    "kubernetes": [
        "kubernetes",
        "k8s"
    ],

    "aws": [
        "aws",
        "amazon web services"
    ],

    "azure": ["azure"],

    "gcp": [
        "gcp",
        "google cloud platform",
        "google cloud"
    ],

    "git": ["git"],

    "github actions": [
        "github actions"
    ],

    "ci/cd": [
        "ci/cd",
        "continuous integration",
        "continuous delivery"
    ],

    "linux": ["linux"],

    "machine learning": [
        "machine learning",
        "ml"
    ],

    "deep learning": [
        "deep learning"
    ],

    "pytorch": ["pytorch"],

    "tensorflow": ["tensorflow"],

    "scikit-learn": [
        "scikit-learn",
        "sklearn"
    ],

    "pandas": ["pandas"],

    "numpy": ["numpy"],

    "llms": [
        "llm",
        "llms",
        "large language model",
        "large language models"
    ],

    "rag": [
        "rag",
        "retrieval augmented generation",
        "retrieval-augmented generation"
    ],

    "langchain": ["langchain"],

    "langgraph": ["langgraph"],

    "embeddings": [
        "embedding",
        "embeddings",
        "vector embeddings"
    ],

    "agentic ai": [
        "agentic ai",
        "ai agents",
        "llm agents"
    ],

    "celery": ["celery"],

    "sqlalchemy": ["sqlalchemy"],

    "pytest": ["pytest"],

    "terraform": ["terraform"],

    "kafka": ["kafka"]
}


ALIAS_LOOKUP = {

    alias.lower(): canonical

    for canonical, aliases in SKILL_ALIASES.items()

    for alias in [canonical, *aliases]
}

ALIAS_LOOKUP["go"] = "golang"


LANGUAGE_NAMES = (
    r"(?:python|rust|java|javascript|"
    r"typescript|ruby|kotlin|c\+\+|c#)"
)


GO_LANGUAGE_PATTERN = re.compile(

    rf"(?<!\w){LANGUAGE_NAMES}\s*"
    rf"(?:[,/;]|\band\b|\bor\b)\s*go\b"

    rf"|"

    rf"\bgo\s*(?:[,/;]|\band\b|\bor\b)"
    rf"\s*{LANGUAGE_NAMES}(?!\w)"

    rf"|"

    r"\bGo\b(?=\s+(?:programming|developer|development))",

    re.IGNORECASE
)

SKILL_PATTERNS = {

    canonical: re.compile(

        r"(?<!\w)(?:"
        + "|".join(
            re.escape(alias)
            for alias in sorted(
                [canonical, *aliases],
                key=len,
                reverse=True
            )
        )
        + r")(?!\w)",

        re.IGNORECASE
    )

    for canonical, aliases in SKILL_ALIASES.items()
}


def normalize_skills(
    skills: list[str]
) -> set[str]:

    normalized = set()

    for skill in skills:

        value = skill.strip().lower()

        if not value:
            continue

        normalized.add(
            ALIAS_LOOKUP.get(value, value)
        )

    return normalized


def extract_job_skills(
    description: str
) -> set[str]:

    detected = set()

    for skill, pattern in SKILL_PATTERNS.items():

        if pattern.search(description):

            detected.add(skill)

    # Context-aware Go language detection
    if GO_LANGUAGE_PATTERN.search(description):

        detected.add("golang")

    return detected

def calculate_skill_match(
    candidate_skills: list[str],
    job_skills: set[str]
) -> dict:

    candidate = normalize_skills(
        candidate_skills
    )

    job_skills = normalize_skills(
        list(job_skills)
    )

    matched = candidate & job_skills

    missing = job_skills - candidate

    score = None

    if job_skills:

        score = (
            len(matched) / len(job_skills)
        )

    return {
        "score": score,

        "matched": sorted(matched),

        "missing": sorted(missing)
    }