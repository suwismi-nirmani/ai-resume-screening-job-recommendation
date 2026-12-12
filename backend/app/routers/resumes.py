#holds the APIs for resumes:

import json   #Store the skill list as JSON text in the database

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from .. import db
from ..extraction import MAX_FILE_SIZE, extract_resume_text
from ..matching import MODEL_VERSION, rank_jobs
from ..nlp import extract_skills, normalize_skills
from ..schemas import SkillsIn
from ..security import get_current_user
from ..services import skills_for_resume

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])

# Ownership check: returns the resume only if it belongs to the logged-in user.

def _owned_resume(resume_id: int, user: dict) -> dict:
    resume = db.get_resume(resume_id)
    if resume is None or resume.get("user_id") != user["id"]:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume

#Upload a resume

@router.post("")
def upload_resume(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    filename = file.filename or ""

    try:
        content = file.file.read(MAX_FILE_SIZE + 1)
        text = extract_resume_text(filename=filename, content=content)
    finally:
        file.file.close()

    skills = extract_skills(text)
    resume_id = db.save_resume(
        filename=filename,
        extracted_text=text,
        skills=skills,
        user_id=user["id"],
    )

    return {
        "resume_id": resume_id,
        "filename": filename,
        "extracted_text": text,
        "character_count": len(text),
        "skills": skills,
        "skill_count": len(skills),
    }

#Read resumes

@router.get("")
def list_my_resumes(user: dict = Depends(get_current_user)):
    with db.get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, filename, skills, created_at, length(extracted_text) AS character_count
            FROM resumes WHERE user_id = ? ORDER BY id DESC
            """,
            (user["id"],),
        ).fetchall()
    return [db.resume_from_row(row) for row in rows]


@router.get("/latest")
def read_latest_resume(user: dict = Depends(get_current_user)):
    resume = db.get_latest_resume(user["id"])
    if resume is None:
        raise HTTPException(status_code=404, detail="You have not uploaded a resume yet.")
    return resume


@router.get("/{resume_id}")
def read_resume(resume_id: int, user: dict = Depends(get_current_user)):
    return _owned_resume(resume_id, user)


@router.put("/{resume_id}/skills")
def correct_resume_skills(resume_id: int, body: SkillsIn, user: dict = Depends(get_current_user)):
    """
    Let the candidate review and correct the skills detected in their resume
    (remove a wrongly detected skill or add a missed one). The corrected list
    is what recommendations and recruiter screening use from then on.
    """
    _owned_resume(resume_id, user)
    skills = normalize_skills(body.skills)

    with db.get_connection() as connection:
        connection.execute(
            "UPDATE resumes SET skills = ? WHERE id = ?",
            (json.dumps(skills), resume_id),
        )
        # Old match results were calculated with the old skills.
        connection.execute("DELETE FROM match_results WHERE resume_id = ?", (resume_id,))

    return {"resume_id": resume_id, "skills": skills}


@router.post("/{resume_id}/matches")
def match_resume(resume_id: int, user: dict = Depends(get_current_user)):
    resume = _owned_resume(resume_id, user)

    results = rank_jobs(
        resume_text=resume["extracted_text"],
        resume_skills=skills_for_resume(resume),
        jobs=db.get_active_jobs(),
    )
    db.save_match_results(resume_id=resume_id, results=results, model_version=MODEL_VERSION)

    return {
        "resume_id": resume_id,
        "model_version": MODEL_VERSION,
        "job_count": len(results),
        "results": results,
    }


@router.get("/{resume_id}/matches")
def read_matches(resume_id: int, user: dict = Depends(get_current_user)):
    """
    Scores are recalculated on every request (and the stored copy is
    refreshed), so they always reflect the current resume skills, profile
    skills and active jobs. A stored score is never shown on its own.
    """
    resume = _owned_resume(resume_id, user)
    results = rank_jobs(
        resume_text=resume["extracted_text"],
        resume_skills=skills_for_resume(resume),
        jobs=db.get_active_jobs(),
    )
    db.save_match_results(resume_id=resume_id, results=results, model_version=MODEL_VERSION)
    return {
        "resume_id": resume_id,
        "model_version": MODEL_VERSION,
        "job_count": len(results),
        "results": results,
    }
