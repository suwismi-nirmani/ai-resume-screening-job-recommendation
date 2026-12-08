JOB = {
    "title": "Junior Python Developer",
    "company": "Group 06 Labs",
    "category": "software-development",
    "location": "Colombo, Sri Lanka",
    "employment_type": "Full-time",
    "work_mode": "Hybrid",
    "experience_level": "Entry Level",
    "salary_range": "LKR 120,000 - 160,000",
    "description": "Build internal tools and APIs using Python, FastAPI and SQL databases.",
    "responsibilities": ["Build APIs", "Write tests"],
    "required_skills": ["Python", "FastAPI", "Postgres"],
    "nice_to_have": ["Docker"],
}


def test_candidate_cannot_use_recruiter_routes(client, candidate):
    assert client.get("/api/recruiter/jobs", headers=candidate).status_code == 403
    assert client.post("/api/recruiter/jobs", headers=candidate, json=JOB).status_code == 403


def test_create_job_normalizes_skills(client, recruiter):
    response = client.post("/api/recruiter/jobs", headers=recruiter, json=JOB)
    assert response.status_code == 201
    job = response.json()
    assert job["required_skills"] == ["python", "fastapi", "postgresql"]
    assert job["active"] is True
    assert len(client.get("/api/jobs").json()) == 31


def test_create_job_validation(client, recruiter):
    bad = JOB | {"required_skills": [], "description": "short"}
    assert client.post("/api/recruiter/jobs", headers=recruiter, json=bad).status_code == 422


def test_edit_and_deactivate_job(client, recruiter):
    job_id = client.post("/api/recruiter/jobs", headers=recruiter, json=JOB).json()["id"]

    edited = client.put(f"/api/recruiter/jobs/{job_id}", headers=recruiter, json=JOB | {"title": "Python Developer"})
    assert edited.json()["title"] == "Python Developer"

    client.patch(f"/api/recruiter/jobs/{job_id}/status", headers=recruiter, json={"active": False})
    assert job_id not in [job["id"] for job in client.get("/api/jobs").json()]
    assert client.get(f"/api/jobs/{job_id}").status_code == 404
    # The recruiter still sees it in their own list.
    assert job_id in [job["id"] for job in client.get("/api/recruiter/jobs", headers=recruiter).json()]


def test_recruiter_cannot_edit_other_recruiters_job(client, signup):
    other = signup("recruiter")
    assert client.put("/api/recruiter/jobs/1", headers=other, json=JOB).status_code == 404


def test_screen_uploaded_resume(client, recruiter, upload_resume):
    resume_id = upload_resume(recruiter)["resume_id"]
    response = client.post("/api/recruiter/screen", headers=recruiter, json={"resume_id": resume_id, "job_id": 2})
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["final_score"] > 0
    assert "matched_skills" in result
    assert len(client.get("/api/recruiter/screenings", headers=recruiter).json()) == 1


def test_private_candidate_resume_not_screenable(client, recruiter, candidate, upload_resume):
    resume_id = upload_resume(candidate)["resume_id"]
    client.put("/api/profile/privacy", headers=candidate, json={"profile_visible": False})
    response = client.post("/api/recruiter/screen", headers=recruiter, json={"resume_id": resume_id, "job_id": 2})
    assert response.status_code == 404


def test_applicant_status_flow(client, recruiter, candidate, upload_resume):
    upload_resume(candidate)
    client.post("/api/applications", headers=candidate, json={
        "job_id": 2, "full_name": "Test Candidate", "email": "c@test.lk"})

    applications = client.get("/api/recruiter/applications?job_id=2", headers=recruiter).json()
    assert len(applications) == 1
    application_id = applications[0]["id"]

    client.patch(f"/api/recruiter/applications/{application_id}", headers=recruiter, json={"status": "shortlisted"})
    assert client.get("/api/applications", headers=candidate).json()[0]["status"] == "shortlisted"

    stats = client.get("/api/recruiter/stats", headers=recruiter).json()
    assert stats["applications"] == 1
    assert stats["pending_review"] == 0


def test_screening_reasons_describe_the_candidate(client, recruiter, upload_resume):
    resume_id = upload_resume(recruiter)["resume_id"]
    reasons = client.post("/api/recruiter/screen", headers=recruiter,
                          json={"resume_id": resume_id, "job_id": 2}).json()["result"]["reasons"]
    assert any(reason.startswith("The candidate has") for reason in reasons)
    assert not any(reason.startswith("You have") for reason in reasons)
