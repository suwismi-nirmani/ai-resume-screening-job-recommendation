"""Madam's points 2 and 4: one skill source everywhere, and accurate scores and labels."""

import pytest

from conftest import SAMPLE_RESUME


def setup_application(client, candidate, upload_resume, job_id=1):
    resume_id = upload_resume(candidate)["resume_id"]
    client.post("/api/applications", headers=candidate, json={
        "job_id": job_id, "full_name": "Test Candidate", "email": "c@test.lk"})
    return resume_id


def candidate_view(client, candidate, job_id):
    return client.get(f"/api/jobs/{job_id}", headers=candidate).json()["match"]


def recruiter_screen(client, recruiter, resume_id, job_id):
    return client.post("/api/recruiter/screen", headers=recruiter,
                       json={"resume_id": resume_id, "job_id": job_id}).json()["result"]


def recruiter_applicant(client, recruiter, job_id):
    return client.get(f"/api/recruiter/applications?job_id={job_id}", headers=recruiter).json()[0]


def test_candidate_and_recruiter_see_identical_scores(client, recruiter, candidate, upload_resume):
    resume_id = setup_application(client, candidate, upload_resume)
    mine = candidate_view(client, candidate, 1)
    screened = recruiter_screen(client, recruiter, resume_id, 1)
    listed = recruiter_applicant(client, recruiter, 1)

    for key in ["final_score", "text_similarity", "skill_match", "match_label",
                "matched_skills", "missing_skills"]:
        assert mine[key] == screened[key], key
    assert listed["final_score"] == mine["final_score"]
    assert listed["match_label"] == mine["match_label"]
    assert listed["matched_skills"] == mine["matched_skills"]


def test_profile_skills_count_for_screening_too(client, recruiter, candidate, upload_resume):
    # Job 1 (Software Engineer) requires Django, which the resume lacks.
    resume_id = setup_application(client, candidate, upload_resume)
    assert "django" in recruiter_screen(client, recruiter, resume_id, 1)["missing_skills"]

    client.put("/api/profile/skills", headers=candidate, json={"skills": ["Django"]})

    assert "django" in candidate_view(client, candidate, 1)["matched_skills"]
    assert "django" in recruiter_screen(client, recruiter, resume_id, 1)["matched_skills"]
    assert "django" in recruiter_applicant(client, recruiter, 1)["matched_skills"]


def test_corrected_resume_skills_are_used_everywhere(client, recruiter, candidate, upload_resume):
    resume_id = setup_application(client, candidate, upload_resume)
    assert "python" in candidate_view(client, candidate, 1)["matched_skills"]

    response = client.put(f"/api/resumes/{resume_id}/skills", headers=candidate,
                          json={"skills": ["SQL", "Postgres"]})
    assert response.json()["skills"] == ["postgresql", "sql"]

    assert "python" in candidate_view(client, candidate, 1)["missing_skills"]
    assert "python" in recruiter_screen(client, recruiter, resume_id, 1)["missing_skills"]


def test_only_owner_can_correct_resume_skills(client, signup, upload_resume):
    owner, other = signup(), signup()
    resume_id = upload_resume(owner)["resume_id"]
    response = client.put(f"/api/resumes/{resume_id}/skills", headers=other, json={"skills": ["java"]})
    assert response.status_code == 404


def test_recruiter_profile_skills_not_added_to_own_upload(client, recruiter, upload_resume):
    client.put("/api/profile/skills", headers=recruiter, json={"skills": ["Django"]})
    resume_id = upload_resume(recruiter)["resume_id"]
    result = recruiter_screen(client, recruiter, resume_id, 1)
    assert "django" in result["missing_skills"]


def test_skill_names_typed_differently_still_match(client, recruiter):
    from app.matching import compute_skill_match
    result = compute_skill_match(["ReactJS", "Postgres", "nodejs"], ["react", "PostgreSQL", "Node.js"])
    assert result["skill_match"] == 100.0


def test_every_result_has_consistent_label(client, candidate, upload_resume):
    from app.matching import match_level
    upload_resume(candidate)
    results = client.get("/api/recommendations?limit=30", headers=candidate).json()["results"]
    assert {r["match_label"] for r in results} <= {"Strong Match", "Good Match", "Partial Match", "Low Match"}
    for r in results:
        assert (r["match_level"], r["match_label"]) == match_level(
            r["final_score"], r["text_similarity"], r["skill_match"])
        # The two parts add up to the final score shown.
        parts = r["contribution"]["text_similarity"] + r["contribution"]["skill_match"]
        assert parts == pytest.approx(r["final_score"], abs=0.02)


def test_job_with_no_matching_content_is_low_match(client, candidate, upload_resume):
    upload_resume(candidate, content=b"I enjoy cooking, gardening and travelling with my family.")
    results = client.get("/api/recommendations?limit=30", headers=candidate).json()["results"]
    assert all(r["match_label"] == "Low Match" for r in results)


def test_reasons_count_required_skills(client, candidate, upload_resume):
    upload_resume(candidate)
    match = candidate_view(client, candidate, 2)
    total = len(match["matched_skills"]) + len(match["missing_skills"])
    assert any(f"of {total} required skills" in reason for reason in match["reasons"])


def test_blank_posted_dates_are_repaired(temp_db):
    with temp_db.get_connection() as connection:
        connection.execute(
            "INSERT INTO jobs (title, description, required_skills, posted_date) VALUES ('Old', 'Old job text', '[]', '')")
    temp_db.init_db()
    with temp_db.get_connection() as connection:
        blank = connection.execute("SELECT COUNT(*) FROM jobs WHERE posted_date = ''").fetchone()[0]
    assert blank == 0
