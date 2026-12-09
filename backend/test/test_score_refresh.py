"""Second feedback round: scores are refreshed when skills change, and every
page receives the match level so the colour always agrees with the label."""

from app import db

# Job 1 (Software Engineer) requires Django, which this resume does not have.
RESUME = (
    "Backend developer building REST APIs with Python and FastAPI. "
    "Designed PostgreSQL databases with SQL and used Git and Docker."
).encode("utf-8")


def apply(client, candidate, upload_resume, job_id=1):
    resume_id = upload_resume(candidate, content=RESUME)["resume_id"]
    response = client.post("/api/applications", headers=candidate, json={
        "job_id": job_id, "full_name": "Test Candidate", "email": "c@test.lk"})
    assert response.status_code == 201, response.text
    return resume_id


def job_score(client, candidate, job_id=1):
    return client.get(f"/api/jobs/{job_id}", headers=candidate).json()["match"]


def test_profile_skill_update_refreshes_every_score(client, recruiter, candidate, upload_resume):
    resume_id = apply(client, candidate, upload_resume)
    client.post("/api/saved-jobs/1", headers=candidate)
    client.post("/api/recruiter/screen", headers=recruiter, json={"resume_id": resume_id, "job_id": 1})
    before = job_score(client, candidate)["final_score"]

    client.put("/api/profile/skills", headers=candidate, json={"skills": ["Django"]})

    after = job_score(client, candidate)
    assert after["final_score"] > before
    assert "django" in after["matched_skills"]

    def score_in(items, key="job_id"):
        return next(item for item in items if item[key] == 1)["final_score"]

    recommendations = client.get("/api/recommendations?limit=50", headers=candidate).json()["results"]
    assert score_in(recommendations) == after["final_score"]
    assert score_in(client.get("/api/saved-jobs", headers=candidate).json(), "id") == after["final_score"]
    assert score_in(client.get("/api/jobs", headers=candidate).json(), "id") == after["final_score"]
    assert score_in(client.get("/api/applications", headers=candidate).json()) == after["final_score"]
    assert client.get(f"/api/resumes/{resume_id}/matches", headers=candidate).json()["results"][0]["job_id"] is not None
    matches = client.get(f"/api/resumes/{resume_id}/matches", headers=candidate).json()["results"]
    assert score_in(matches) == after["final_score"]

    applicants = client.get("/api/recruiter/applications?job_id=1", headers=recruiter).json()
    assert applicants[0]["final_score"] == after["final_score"]
    history = client.get("/api/recruiter/screenings", headers=recruiter).json()
    assert history[0]["final_score"] == after["final_score"]
    assert history[0]["screened_score"] == before


def test_stored_scores_are_cleared_when_profile_skills_change(client, candidate, upload_resume):
    resume_id = upload_resume(candidate, content=RESUME)["resume_id"]
    client.get("/api/recommendations", headers=candidate)
    with db.get_connection() as connection:
        count = lambda: connection.execute(
            "SELECT COUNT(*) FROM match_results WHERE resume_id = ?", (resume_id,)).fetchone()[0]
        assert count() > 0
        client.put("/api/profile/skills", headers=candidate, json={"skills": ["Django"]})
        assert count() == 0


def test_api_responses_are_not_cached(client, candidate):
    response = client.get("/api/recommendations", headers=candidate)
    assert response.headers["cache-control"] == "no-store"


def test_every_score_comes_with_its_level(client, candidate, upload_resume):
    apply(client, candidate, upload_resume)
    client.post("/api/saved-jobs/1", headers=candidate)
    lists = [
        client.get("/api/recommendations", headers=candidate).json()["results"],
        client.get("/api/jobs", headers=candidate).json(),
        client.get("/api/jobs?category=software-development", headers=candidate).json(),
        client.get("/api/saved-jobs", headers=candidate).json(),
        client.get("/api/applications", headers=candidate).json(),
        [job_score(client, candidate)],
    ]
    expected = {"strong": "Strong Match", "good": "Good Match", "partial": "Partial Match", "low": "Low Match"}
    for items in lists:
        for item in items:
            assert item["final_score"] is not None
            assert expected[item["match_level"]] == item["match_label"]


def test_job_lists_are_ranked_by_match(client, candidate, upload_resume):
    upload_resume(candidate, content=RESUME)
    jobs = client.get("/api/jobs", headers=candidate).json()
    scores = [job["final_score"] for job in jobs]
    assert scores == sorted(scores, reverse=True)
    top = client.get("/api/recommendations?limit=5", headers=candidate).json()["results"]
    assert [job["id"] for job in jobs[:5]] == [job["job_id"] for job in top]


def test_profile_skill_typed_differently_still_changes_score(client, candidate, upload_resume):
    """Round 3 bug: "Node JS" typed on the profile did not match the job's
    "node.js", so the score did not change even after a page refresh."""
    upload_resume(candidate, content=RESUME)
    jobs = client.get("/api/jobs", headers=candidate).json()
    job = next(j for j in jobs if "node.js" in j["required_skills"])
    before = job_score(client, candidate, job["id"])
    assert "node.js" in before["missing_skills"]

    client.put("/api/profile/skills", headers=candidate, json={"skills": ["Node JS", "Express JS"]})

    for _ in range(2):  # first view and a page refresh give the same new score
        after = job_score(client, candidate, job["id"])
        assert after["final_score"] > before["final_score"]
        assert "node.js" in after["matched_skills"]
    profile = client.get("/api/profile", headers=candidate).json()
    assert "node.js" in profile["skills"] and "express.js" in profile["skills"]
