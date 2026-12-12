"""
Shared matching logic used by several routers.

ONE source of skill information is used everywhere a resume is scored
(candidate recommendations, job details, saved jobs, applications,
recruiter screening and the applicants list):

    skills_for_resume(resume) = the resume's skills (as extracted and,
                                optionally, corrected by the candidate)
                              + the skills on the owner's profile, if the
                                owner is a candidate

The resume text is used for TF-IDF similarity.
"""

from . import db
from .matching import MODEL_VERSION, rank_jobs, score_job
from .nlp import expand_skills

JOB_FIELDS = (
    "company", "category", "category_name", "location", "employment_type",
    "work_mode", "experience_level", "salary_range", "responsibilities",
    "nice_to_have", "posted_date", "active",
)


def _owner_role(user_id: int | None) -> str | None:
    if user_id is None:
        return None
    with db.get_connection() as connection:
        row = connection.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
    return row["role"] if row else None


def skills_for_resume(resume: dict) -> list[str]:
    """The skills used to score this resume, wherever it is scored."""
    skills = list(resume["skills"])
    owner_id = resume.get("user_id")
    # A recruiter's own test uploads do not take the recruiter's profile skills.
    if _owner_role(owner_id) == "candidate":
        skills += db.get_user_skills(owner_id)
    # Implied skills are added for every source, so "MySQL" typed on the
    # profile counts as SQL exactly like "MySQL" found in the resume.
    return expand_skills(skills)


def score_resume_for_job(resume: dict, job: dict, audience: str = "candidate") -> dict:
    """Score one resume against one job, exactly as recommendations do."""
    return score_job(
        resume_text=resume["extracted_text"],
        resume_skills=skills_for_resume(resume),
        job=job,
        jobs=db.get_active_jobs(),
        audience=audience,
    )


def attach_job_details(result: dict, job: dict) -> dict:
    for field in JOB_FIELDS:
        result[field] = job.get(field)
    return result


def rank_for_candidate(user: dict, save: bool = True) -> tuple[dict | None, list[dict]]:
    """
    Rank all active jobs for the user's latest resume.
    Returns (resume, results). Results are empty when there is no resume.
    """
    resume = db.get_latest_resume(user["id"])
    if resume is None:
        return None, []

    jobs = db.get_active_jobs()
    results = rank_jobs(
        resume_text=resume["extracted_text"],
        resume_skills=skills_for_resume(resume),
        jobs=jobs,
    )

    if save:
        db.save_match_results(resume["id"], results, MODEL_VERSION)

    jobs_by_id = {job["id"]: job for job in jobs}
    for result in results:
        attach_job_details(result, jobs_by_id[result["job_id"]])

    return resume, results


def scores_by_job(user: dict) -> dict[int, dict]:
    """job_id -> match result, for showing scores on any job list."""
    _, results = rank_for_candidate(user, save=False)
    return {result["job_id"]: result for result in results}


def resume_summary(resume: dict | None) -> dict | None:
    if resume is None:
        return None
    return {
        "id": resume["id"],
        "filename": resume["filename"],
        "skills": resume["skills"],
        "matching_skills": skills_for_resume(resume),
        "character_count": len(resume["extracted_text"]),
        "created_at": resume["created_at"],
    }
