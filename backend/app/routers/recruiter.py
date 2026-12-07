import json

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import db
from ..matching import MODEL_VERSION, match_level
from ..services import score_resume_for_job, skills_for_resume
from ..nlp import normalize_skill
from ..schemas import ApplicationStatusIn, JobIn, JobStatusIn, ScreenIn
from ..security import require_recruiter

router = APIRouter(prefix="/api/recruiter", tags=["Recruiter"])


def _clean_skills(skills: list[str]) -> list[str]:
    cleaned = []
    for skill in skills:
        canonical = normalize_skill(skill)
        if canonical and canonical not in cleaned:
            cleaned.append(canonical)
    return cleaned


def _own_job(job_id: int, recruiter: dict) -> dict:
    job = db.get_job(job_id)
    if job is None or job.get("recruiter_id") != recruiter["id"]:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


def _job_values(body: JobIn) -> tuple:
    return (
        body.title, body.company, body.category, body.location, body.employment_type,
        body.work_mode, body.experience_level, body.salary_range, body.description,
        json.dumps([item for item in body.responsibilities if item]),
        json.dumps(_clean_skills(body.required_skills)),
        json.dumps(_clean_skills(body.nice_to_have)),
    )


# ---------- Dashboard ----------

@router.get("/stats")
def stats(recruiter: dict = Depends(require_recruiter)):
    with db.get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM jobs WHERE recruiter_id = :id AND active = 1) AS active_jobs,
                (SELECT COUNT(*) FROM jobs WHERE recruiter_id = :id) AS total_jobs,
                (SELECT COUNT(*) FROM applications a JOIN jobs j ON j.id = a.job_id
                    WHERE j.recruiter_id = :id) AS applications,
                (SELECT COUNT(*) FROM applications a JOIN jobs j ON j.id = a.job_id
                    WHERE j.recruiter_id = :id AND a.status = 'under_review') AS pending_review,
                (SELECT COUNT(*) FROM screening_results WHERE recruiter_id = :id) AS screenings
            """,
            {"id": recruiter["id"]},
        ).fetchone()
    return dict(row)


# ---------- Jobs (FR-06) ----------

@router.get("/jobs")
def list_my_jobs(recruiter: dict = Depends(require_recruiter)):
    with db.get_connection() as connection:
        rows = connection.execute(
            """
            SELECT j.*, COUNT(a.id) AS application_count
            FROM jobs AS j
            LEFT JOIN applications AS a ON a.job_id = j.id
            WHERE j.recruiter_id = ?
            GROUP BY j.id
            ORDER BY j.active DESC, j.posted_date DESC, j.id DESC
            """,
            (recruiter["id"],),
        ).fetchall()
    return [db.job_from_row(row) for row in rows]


@router.post("/jobs", status_code=201)
def create_job(body: JobIn, recruiter: dict = Depends(require_recruiter)):
    with db.get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO jobs (
                title, company, category, location, employment_type, work_mode,
                experience_level, salary_range, description, responsibilities,
                required_skills, nice_to_have, posted_date, recruiter_id, active
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'), ?, 1)
            """,
            _job_values(body) + (recruiter["id"],),
        )
        job_id = cursor.lastrowid
    return db.get_job(job_id)


@router.get("/jobs/{job_id}")
def read_my_job(job_id: int, recruiter: dict = Depends(require_recruiter)):
    return _own_job(job_id, recruiter)


@router.put("/jobs/{job_id}")
def update_job(job_id: int, body: JobIn, recruiter: dict = Depends(require_recruiter)):
    _own_job(job_id, recruiter)
    with db.get_connection() as connection:
        connection.execute(
            """
            UPDATE jobs SET
                title = ?, company = ?, category = ?, location = ?, employment_type = ?,
                work_mode = ?, experience_level = ?, salary_range = ?, description = ?,
                responsibilities = ?, required_skills = ?, nice_to_have = ?
            WHERE id = ?
            """,
            _job_values(body) + (job_id,),
        )
    return db.get_job(job_id)


@router.patch("/jobs/{job_id}/status")
def set_job_status(job_id: int, body: JobStatusIn, recruiter: dict = Depends(require_recruiter)):
    _own_job(job_id, recruiter)
    with db.get_connection() as connection:
        connection.execute(
            "UPDATE jobs SET active = ? WHERE id = ?", (int(body.active), job_id)
        )
    return db.get_job(job_id)


# ---------- Screening (FR-12) ----------
#
# Privacy rule: a recruiter can only see or screen
#   1. resumes the recruiter uploaded themselves (any of their own jobs), and
#   2. the resume a candidate attached when APPLYING to one of the
#      recruiter's jobs, and only against the job(s) that candidate applied to.
# Candidates who did not apply are never visible, and access ends when the
# candidate withdraws the application or deletes their account.

def _screenable_resumes(recruiter_id: int) -> dict[int, dict]:
    with db.get_connection() as connection:
        rows = connection.execute(
            """
            SELECT r.id, r.filename, r.created_at,
                   '' AS candidate_name, '' AS candidate_email,
                   'uploaded' AS source, NULL AS job_id, NULL AS job_title
            FROM resumes r
            WHERE r.user_id = :id

            UNION ALL

            SELECT r.id, r.filename, r.created_at,
                   a.full_name, a.email, 'applicant', j.id, j.title
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            JOIN resumes r ON r.id = a.resume_id
            WHERE j.recruiter_id = :id
            """,
            {"id": recruiter_id},
        ).fetchall()

    resumes = {}
    for row in rows:
        resume = resumes.get(row["id"])
        if resume is None:
            resume = {
                "id": row["id"],
                "filename": row["filename"],
                "created_at": row["created_at"],
                "source": row["source"],
                "candidate_name": row["candidate_name"] or f"Uploaded: {row['filename']}",
                "candidate_email": row["candidate_email"],
                # None means "any of the recruiter's own jobs" (own upload).
                "job_ids": None if row["source"] == "uploaded" else [],
                "job_titles": [],
            }
            resumes[row["id"]] = resume
        if row["source"] == "applicant" and resume["job_ids"] is not None:
            resume["job_ids"].append(row["job_id"])
            resume["job_titles"].append(row["job_title"])
    return resumes


def _can_screen(resume_info: dict | None, job_id: int) -> bool:
    if resume_info is None:
        return False
    return resume_info["job_ids"] is None or job_id in resume_info["job_ids"]


@router.get("/resumes")
def list_screenable_resumes(recruiter: dict = Depends(require_recruiter)):
    resumes = _screenable_resumes(recruiter["id"])
    return sorted(resumes.values(), key=lambda resume: resume["id"], reverse=True)


@router.post("/screen")
def screen_resume(body: ScreenIn, recruiter: dict = Depends(require_recruiter)):
    resume_info = _screenable_resumes(recruiter["id"]).get(body.resume_id)
    if resume_info is None:
        raise HTTPException(status_code=404, detail="Resume not found or not available to you.")

    job = _own_job(body.job_id, recruiter)
    if not _can_screen(resume_info, body.job_id):
        raise HTTPException(
            status_code=403,
            detail="This candidate did not apply for this job, so their resume cannot be screened against it.",
        )

    resume = db.get_resume(body.resume_id)
    result = score_resume_for_job(resume, job, audience="recruiter")

    with db.get_connection() as connection:
        connection.execute(
            """
            INSERT INTO screening_results (
                recruiter_id, resume_id, job_id, text_similarity,
                skill_match, final_score, model_version
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (recruiter["id"], body.resume_id, body.job_id, result["text_similarity"],
             result["skill_match"], result["final_score"], MODEL_VERSION),
        )

    return {
        "resume": {
            "id": resume["id"],
            "filename": resume["filename"],
            # The same skills that were used for the score.
            "skills": skills_for_resume(resume),
            "candidate_name": resume_info["candidate_name"],
            "candidate_email": resume_info["candidate_email"],
        },
        "job": {"id": job["id"], "title": job["title"], "company": job["company"]},
        "model_version": MODEL_VERSION,
        "result": result,
    }


@router.get("/screenings")
def list_screenings(recruiter: dict = Depends(require_recruiter)):
    with db.get_connection() as connection:
        rows = connection.execute(
            """
            SELECT s.id, s.resume_id, s.job_id, s.text_similarity, s.skill_match,
                   s.final_score, s.model_version, s.created_at,
                   r.filename, j.title AS job_title
            FROM screening_results s
            JOIN resumes r ON r.id = s.resume_id
            JOIN jobs j ON j.id = s.job_id
            WHERE s.recruiter_id = ?
            ORDER BY s.id DESC
            LIMIT 50
            """,
            (recruiter["id"],),
        ).fetchall()

    # Hide history for candidates the recruiter can no longer access
    # (for example after the candidate withdrew the application).
    allowed = _screenable_resumes(recruiter["id"])
    history = []
    current = {}
    for row in rows:
        if not _can_screen(allowed.get(row["resume_id"]), row["job_id"]):
            continue
        item = dict(row)
        item["screened_score"] = item["final_score"]
        # Show the CURRENT score, so the history agrees with the Applicants
        # page and the candidate's own view after skills are updated.
        key = (row["resume_id"], row["job_id"])
        if key not in current:
            resume = db.get_resume(row["resume_id"])
            job = db.get_job(row["job_id"])
            current[key] = score_resume_for_job(resume, job, audience="recruiter") if resume and job else None
        result = current[key]
        if result:
            for field in ("final_score", "text_similarity", "skill_match", "match_level", "match_label"):
                item[field] = result[field]
        else:
            item["match_level"], item["match_label"] = match_level(
                item["final_score"], item["text_similarity"], item["skill_match"]
            )
        history.append(item)
    return history


# ---------- Applications ----------

@router.get("/applications")
def list_applications(
    job_id: int | None = Query(default=None),
    recruiter: dict = Depends(require_recruiter),
):
    """
    Applicants for the recruiter's jobs. Scores are calculated with the same
    function and skills as the candidate's own recommendations, so both sides
    always see the same number.
    """
    sql = """
        SELECT a.id, a.full_name, a.email, a.phone, a.cover_letter,
               a.final_score AS submitted_score,
               a.status, a.created_at, a.resume_id,
               j.id AS job_id, j.title AS job_title
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        WHERE j.recruiter_id = ?
    """
    params = [recruiter["id"]]
    if job_id is not None:
        sql += " AND j.id = ?"
        params.append(job_id)

    with db.get_connection() as connection:
        rows = connection.execute(sql, params).fetchall()

    jobs = {}
    applications = []
    for row in rows:
        application = dict(row)
        resume = db.get_resume(application["resume_id"]) if application["resume_id"] else None
        if resume:
            job = jobs.setdefault(application["job_id"], db.get_job(application["job_id"]))
            result = score_resume_for_job(resume, job, audience="recruiter")
            application.update({
                "final_score": result["final_score"],
                "match_level": result["match_level"],
                "match_label": result["match_label"],
                "matched_skills": result["matched_skills"],
                "missing_skills": result["missing_skills"],
                "resume_skills": skills_for_resume(resume),
            })
        else:
            application.update({
                "final_score": None, "match_level": None, "match_label": None,
                "matched_skills": [], "missing_skills": [], "resume_skills": [],
            })
        applications.append(application)

    applications.sort(key=lambda item: (-(item["final_score"] or 0), item["created_at"]))
    return applications


@router.patch("/applications/{application_id}")
def update_application_status(
    application_id: int,
    body: ApplicationStatusIn,
    recruiter: dict = Depends(require_recruiter),
):
    with db.get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE applications
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND job_id IN (SELECT id FROM jobs WHERE recruiter_id = ?)
            """,
            (body.status, application_id, recruiter["id"]),
        )
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Application not found.")
    return {"id": application_id, "status": body.status}
