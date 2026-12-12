"""Madam's point 1: recruiters must not access unrelated candidate information."""

from conftest import SAMPLE_RESUME, auth_headers

JOB = {
    "title": "Junior Python Developer", "company": "Group 06 Labs",
    "category": "software-development", "location": "Colombo, Sri Lanka",
    "employment_type": "Full-time", "work_mode": "Hybrid",
    "description": "Build internal tools and APIs using Python, FastAPI and SQL databases.",
    "required_skills": ["Python", "FastAPI", "SQL"],
}


def apply(client, headers, job_id):
    response = client.post("/api/applications", headers=headers, json={
        "job_id": job_id, "full_name": "Test Candidate", "email": "c@test.lk"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def screen(client, recruiter, resume_id, job_id):
    return client.post("/api/recruiter/screen", headers=recruiter,
                       json={"resume_id": resume_id, "job_id": job_id})


def test_candidate_who_did_not_apply_is_invisible(client, recruiter, candidate, upload_resume):
    resume_id = upload_resume(candidate)["resume_id"]
    listed = [r["id"] for r in client.get("/api/recruiter/resumes", headers=recruiter).json()]
    assert resume_id not in listed
    assert screen(client, recruiter, resume_id, 2).status_code == 404


def test_applicant_visible_only_for_the_job_applied_to(client, recruiter, candidate, upload_resume):
    resume_id = upload_resume(candidate)["resume_id"]
    apply(client, candidate, 2)

    listed = {r["id"]: r for r in client.get("/api/recruiter/resumes", headers=recruiter).json()}
    assert listed[resume_id]["job_ids"] == [2]
    assert listed[resume_id]["source"] == "applicant"

    assert screen(client, recruiter, resume_id, 2).status_code == 200
    # Same recruiter, different job the candidate never applied to.
    assert screen(client, recruiter, resume_id, 1).status_code == 403


def test_other_recruiter_cannot_see_applicant(client, signup, candidate, upload_resume):
    other = signup("recruiter")
    job_id = client.post("/api/recruiter/jobs", headers=other, json=JOB).json()["id"]
    resume_id = upload_resume(candidate)["resume_id"]
    apply(client, candidate, 2)      # applied to the DEMO recruiter's job, not this one

    assert client.get("/api/recruiter/resumes", headers=other).json() == []
    assert screen(client, other, resume_id, job_id).status_code == 404
    assert client.get("/api/recruiter/applications", headers=other).json() == []


def test_withdrawing_removes_access_and_history(client, recruiter, candidate, upload_resume):
    resume_id = upload_resume(candidate)["resume_id"]
    application_id = apply(client, candidate, 2)
    assert screen(client, recruiter, resume_id, 2).status_code == 200
    assert len(client.get("/api/recruiter/screenings", headers=recruiter).json()) == 1

    client.delete(f"/api/applications/{application_id}", headers=candidate)

    assert screen(client, recruiter, resume_id, 2).status_code == 404
    assert client.get("/api/recruiter/screenings", headers=recruiter).json() == []
    assert client.get("/api/recruiter/applications", headers=recruiter).json() == []


def test_recruiter_list_does_not_leak_resume_content(client, recruiter, candidate, upload_resume):
    upload_resume(candidate)
    apply(client, candidate, 2)
    item = client.get("/api/recruiter/resumes", headers=recruiter).json()[0]
    assert "extracted_text" not in item
    assert "skills" not in item


def test_recruiter_own_upload_can_be_screened_for_any_own_job(client, recruiter, upload_resume):
    resume_id = upload_resume(recruiter)["resume_id"]
    assert screen(client, recruiter, resume_id, 1).status_code == 200
    assert screen(client, recruiter, resume_id, 2).status_code == 200
