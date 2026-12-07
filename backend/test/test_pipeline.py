"""End-to-end: upload -> extract -> skills -> TF-IDF match -> ranked recommendations."""

from conftest import SAMPLE_RESUME


def test_upload_requires_login(client):
    response = client.post("/api/resumes", files={"file": ("cv.txt", SAMPLE_RESUME, "text/plain")})
    assert response.status_code == 401


def test_upload_extracts_text_and_skills(client, candidate, upload_resume):
    body = upload_resume(candidate)
    assert body["character_count"] > 50
    assert {"python", "fastapi", "postgresql", "sql"} <= set(body["skills"])


def test_invalid_upload_returns_clear_error(client, candidate):
    response = client.post("/api/resumes", headers=candidate,
                           files={"file": ("cv.docx", b"data", "application/octet-stream")})
    assert response.status_code == 415
    assert "PDF and TXT" in response.json()["detail"]


def test_recommendations_empty_before_upload(client, candidate):
    body = client.get("/api/recommendations", headers=candidate).json()
    assert body["resume"] is None
    assert body["results"] == []


def test_recommendations_are_ranked(client, candidate, upload_resume):
    upload_resume(candidate)
    body = client.get("/api/recommendations?limit=30", headers=candidate).json()

    scores = [r["final_score"] for r in body["results"]]
    assert scores == sorted(scores, reverse=True)
    assert body["results"][0]["title"] == "Python Backend Developer"
    assert [r["rank"] for r in body["results"]] == list(range(1, len(scores) + 1))

    top = body["results"][0]
    for key in ["matched_skills", "missing_skills", "reasons", "contribution", "company", "match_label"]:
        assert key in top


def test_recommendations_are_saved_as_match_results(client, candidate, upload_resume):
    resume_id = upload_resume(candidate)["resume_id"]
    client.get("/api/recommendations", headers=candidate)
    saved = client.get(f"/api/resumes/{resume_id}/matches", headers=candidate).json()
    assert saved["job_count"] == 30


def test_profile_skills_improve_skill_match(client, candidate, upload_resume):
    upload_resume(candidate)
    # Job 1 (Software Engineer) requires Django, which the resume lacks.
    before = client.get("/api/jobs/1", headers=candidate).json()["match"]
    assert "django" in before["missing_skills"]
    client.put("/api/profile/skills", headers=candidate, json={"skills": ["Django"]})
    after = client.get("/api/jobs/1", headers=candidate).json()["match"]
    assert after["skill_match"] > before["skill_match"]
    assert "django" in after["matched_skills"]


def test_resume_is_private_to_owner(client, signup, upload_resume):
    owner, other = signup(), signup()
    resume_id = upload_resume(owner)["resume_id"]
    assert client.get(f"/api/resumes/{resume_id}", headers=other).status_code == 404
    assert client.post(f"/api/resumes/{resume_id}/matches", headers=other).status_code == 404


def test_matching_twice_does_not_duplicate_rows(client, candidate, upload_resume):
    resume_id = upload_resume(candidate)["resume_id"]
    client.post(f"/api/resumes/{resume_id}/matches", headers=candidate)
    client.post(f"/api/resumes/{resume_id}/matches", headers=candidate)
    assert client.get(f"/api/resumes/{resume_id}/matches", headers=candidate).json()["job_count"] == 30
