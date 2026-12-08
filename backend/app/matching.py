"""
"Resume-to-Job Matching and Score Calculation"

Final Match Score = (0.60 x Text Similarity Score) + (0.40 x Skill Match Score)

- Text Similarity Score = TF-IDF cosine similarity, as a percentage (0-100)
- Skill Match Score     = matched required skills / total required skills x 100
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .nlp import SKILL_ALIASES, normalize_skill, preprocess_text, resume_claims

# v2: claim-aware skill extraction and labels based on both score parts.
# v3: custom required skills matched in the resume text, implied skills used
#     for every skill source, breakdown always adds up to the final score,
#     deterministic ranking ties.
MODEL_VERSION = "tfidf-cosine-v3"

TEXT_WEIGHT = 0.60
SKILL_WEIGHT = 0.40

TOKEN_PATTERN = r"[a-z0-9][a-z0-9+#]*(?:\.[a-z0-9]+)*"


def build_job_text(job: dict) -> str:
    """Combine the job fields that describe the role into one text."""
    parts = [
        job.get("title", ""),
        job.get("description", ""),
        " ".join(job.get("responsibilities") or []),
        " ".join(job.get("required_skills") or []),
        " ".join(job.get("nice_to_have") or []),
    ]
    return " ".join(part for part in parts if part)


# Match labels are decided by the FINAL SCORE ONLY, so a label always
# reflects the score the user sees: a higher score never gets a lower label,
# and the labels follow the ranking order.
#
#   level     label           final score
#   strong    Strong Match    55 - 100
#   good      Good Match      40 - 54.99
#   partial   Partial Match   20 - 39.99
#   low       Low Match        0 - 19.99
#
# Calibrated on the labelled evaluation set (python -m evaluation.evaluate):
# every "Strong Match" was a relevant job and no relevant job was "Low Match".
MATCH_LEVELS = [
    ("strong", "Strong Match", 55),
    ("good", "Good Match", 40),
    ("partial", "Partial Match", 20),
]
LOW_LEVEL = ("low", "Low Match")

# Text similarity bands used in the written reasons (same evaluation data:
# relevant jobs had a median text similarity of about 34%).
TEXT_CLOSE = 30
TEXT_PARTLY = 15


def match_level(final_score: float, *_parts) -> tuple[str, str]:
    """
    Return (level, label) for a final score, for example ("good", "Good Match").
    Extra arguments (text similarity, skill match) are accepted for older
    callers but do not change the label.
    """
    for level, label, min_final in MATCH_LEVELS:
        if final_score >= min_final:
            return level, label
    return LOW_LEVEL


def compute_text_similarities(resume_text: str, job_texts: list[str]) -> list[float]:
    """
    Return one cosine similarity (0.0 - 1.0) per job text.

    The vectorizer is fitted on the resume and all job texts together, so
    IDF weights reflect the current set of active jobs.
    """
    if not job_texts:
        return []

    documents = [preprocess_text(resume_text)] + [
        preprocess_text(text) for text in job_texts
    ]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        token_pattern=TOKEN_PATTERN,
       
        ngram_range=(1, 1),
        sublinear_tf=True,
    )

    try:
        matrix = vectorizer.fit_transform(documents)
    except ValueError:
        
        return [0.0] * len(job_texts)

    resume_vector = matrix[0]
    job_vectors = matrix[1:]

    similarities = cosine_similarity(resume_vector, job_vectors)[0]

    return [float(value) for value in similarities]


def compute_skill_match(
    resume_skills: list[str],
    required_skills: list[str],
    resume_text: str | None = None,
) -> dict:
    """
    Compare a candidate's skills with a job's required skills.
    Both sides are normalized the same way ("ReactJS" == "react"), so the
    result does not depend on how a skill was typed.

    A recruiter can type a required skill that is not in the skill
    dictionary (for example "Bootstrap"). Such a skill can never be
    extracted, so without the resume text it would always count as missing
    and lower the score unfairly. When the resume text is given, these
    skills are matched by searching the resume with the same claim rules as
    extraction (no contact details, references or negated mentions).
    """
    resume_set = {normalize_skill(skill) for skill in resume_skills if skill.strip()}
    required = []
    for skill in required_skills:
        cleaned = normalize_skill(skill) if skill.strip() else ""
        if cleaned and cleaned not in required:
            required.append(cleaned)

    def has(skill: str) -> bool:
        if skill in resume_set:
            return True
        return bool(resume_text) and skill not in SKILL_ALIASES and resume_claims(resume_text, skill)

    matched = [skill for skill in required if has(skill)]
    missing = [skill for skill in required if skill not in matched]

    score = (len(matched) / len(required) * 100) if required else 0.0

    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_match": round(score, 2),
    }


def score_contributions(text_similarity: float, skill_match: float) -> dict:
    """Points each part adds to the final score (text out of 60, skills out of 40)."""
    return {
        "text_similarity": round(TEXT_WEIGHT * text_similarity, 2),
        "skill_match": round(SKILL_WEIGHT * skill_match, 2),
    }


def compute_final_score(text_similarity: float, skill_match: float) -> float:
    """
    Final = 0.60 x text similarity + 0.40 x skill match (inputs and result
    are percentages, 0-100). The final score is the sum of the two rounded
    contributions, so the breakdown shown to users always adds up exactly
    (for example 13.42 + 40 = 53.42).
    """
    parts = score_contributions(text_similarity, skill_match)
    score = parts["text_similarity"] + parts["skill_match"]
    return round(min(max(score, 0.0), 100.0), 2)


def build_reasons(
    text_similarity: float,
    matched: list[str],
    missing: list[str],
    audience: str = "candidate",
) -> list[str]:
    """
    Short plain-language reasons shown with each result.
    audience="candidate" speaks to the job seeker ("You have...");
    audience="recruiter" describes the candidate ("The candidate has...").
    """
    you = audience == "candidate"
    has = "You have" if you else "The candidate has"
    resume = "Your resume" if you else "The resume"
    reasons = []

    total = len(matched) + len(missing)
    if matched:
        reasons.append(
            f"{has} {len(matched)} of {total} required skills: {', '.join(matched)}."
        )
    elif total:
        reasons.append(f"None of the {total} required skills were found.")
    if missing:
        reasons.append(f"Missing skills: {', '.join(missing)}.")

    if text_similarity >= TEXT_CLOSE:
        reasons.append(f"{resume} content closely matches the job description.")
    elif text_similarity >= TEXT_PARTLY:
        reasons.append(f"{resume} content partly matches the job description.")
    else:
        reasons.append(f"{resume} content has little overlap with the job description.")

    return reasons


def score_job(
    resume_text: str,
    resume_skills: list[str],
    job: dict,
    jobs: list[dict],
    audience: str = "candidate",
) -> dict:
    """
    Score one job. The other active jobs are passed too, because TF-IDF
    weights depend on the whole set of documents being compared. With the
    same inputs this returns exactly the same numbers as rank_jobs, so a
    candidate's recommendation and a recruiter's screening always agree.
    """
    corpus = jobs if any(other["id"] == job["id"] for other in jobs) else jobs + [job]
    for result in rank_jobs(resume_text, resume_skills, corpus, audience=audience):
        if result["job_id"] == job["id"]:
            return result
    raise ValueError("Job was not scored.")


def rank_jobs(
    resume_text: str,
    resume_skills: list[str],
    jobs: list[dict],
    audience: str = "candidate",
) -> list[dict]:
    """
    Score every job against the resume and return them ranked,
    highest final score first.
    """
    if not jobs:
        return []

    similarities = compute_text_similarities(
        resume_text,
        [build_job_text(job) for job in jobs],
    )

    results = []

    for job, similarity in zip(jobs, similarities):
        text_similarity = round(similarity * 100, 2)
        skills = compute_skill_match(resume_skills, job.get("required_skills", []), resume_text)
        final_score = compute_final_score(text_similarity, skills["skill_match"])
        level, label = match_level(final_score, text_similarity, skills["skill_match"])

        results.append({
            "job_id": job["id"],
            "title": job["title"],
            "description": job.get("description", ""),
            "required_skills": job.get("required_skills", []),
            "match_level": level,
            "match_label": label,
            "text_similarity": text_similarity,
            "skill_match": skills["skill_match"],
            "final_score": final_score,
            "matched_skills": skills["matched_skills"],
            "missing_skills": skills["missing_skills"],
            "contribution": score_contributions(text_similarity, skills["skill_match"]),
            "reasons": build_reasons(
                text_similarity,
                skills["matched_skills"],
                skills["missing_skills"],
                audience=audience,
            ),
        })

    # Highest final score first. Equal scores: more required skills first,
    # then the closer text match, then the title, so the order never changes
    # between pages or page reloads.
    results.sort(key=lambda item: (
        -item["final_score"], -item["skill_match"], -item["text_similarity"],
        item["title"], item["job_id"],
    ))

    for position, item in enumerate(results, start=1):
        item["rank"] = position

    return results
