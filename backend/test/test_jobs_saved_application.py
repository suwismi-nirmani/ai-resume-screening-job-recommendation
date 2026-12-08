def apply_body(job_id, **overrides):
    body = {"job_id": job_id, "full_name": "Test Candidate", "email": "cand@test.lk",
            "phone": "+94 77 123 4567", "cover_letter": "I am interested."}
    body.update(overrides)
    return body


# ---------- Jobs ----------

def test_public_job_list_and_categories(client):
    assert len(client.get("/api/jobs").json()) == 30
    categories = client.get("/api/jobs/categories").json()
    assert sum(c["job_count"] for c in categories) == 30
    assert len(client.get("/api/jobs?category=internships").json()) == 6


def test_unknown_category_404(client):
    assert client.get("/api/jobs?category=cooking").status_code == 404


def test_job_search(client):
    titles = [job["title"] for job in client.get("/api/jobs?q=analyst").json()]
    assert titles and all("Analyst" in title or "analy" in title.lower() for title in titles)


def test_job_details_include_match_for_candidate(client, candidate, upload_resume):
    assert client.get("/api/jobs/2", headers=candidate).json()["match"] is None
    upload_resume(candidate)
    job = client.get("/api/jobs/2", headers=candidate).json()
    assert job["match"]["final_score"] > 0
    assert job["responsibilities"]


def test_job_list_includes_scores_for_candidate(client, candidate, upload_resume):
    upload_resume(candidate)
    jobs = client.get("/api/jobs?category=web-development", headers=candidate).json()
    assert all(job["final_score"] is not None for job in jobs)


def test_missing_job_404(client):
    assert client.get("/api/jobs/9999").status_code == 404


# ---------- Saved jobs ----------

def test_save_and_unsave(client, candidate):
    assert client.post("/api/saved-jobs/3", headers=candidate).status_code == 201
    client.post("/api/saved-jobs/3", headers=candidate)  # saving twice is fine
    saved = client.get("/api/saved-jobs", headers=candidate).json()
    assert [job["id"] for job in saved] == [3]
    assert client.get("/api/jobs/3", headers=candidate).json()["saved"] is True

    client.delete("/api/saved-jobs/3", headers=candidate)
    assert client.get("/api/saved-jobs", headers=candidate).json() == []


def test_recruiter_cannot_use_candidate_features(client, recruiter):
    assert client.post("/api/saved-jobs/3", headers=recruiter).status_code == 403
    assert client.get("/api/recommendations", headers=recruiter).status_code == 403


# ---------- Applications ----------

def test_apply_requires_resume(client, candidate):
    response = client.post("/api/applications", headers=candidate, json=apply_body(2))
    assert response.status_code == 400


def test_apply_and_history(client, candidate, upload_resume):
    upload_resume(candidate)
    response = client.post("/api/applications", headers=candidate, json=apply_body(2))
    assert response.status_code == 201

    history = client.get("/api/applications", headers=candidate).json()
    assert history[0]["title"] == "Python Backend Developer"
    assert history[0]["status"] == "under_review"
    assert history[0]["final_score"] > 0
    assert client.get("/api/jobs/2", headers=candidate).json()["application"]["status"] == "under_review"


def test_cannot_apply_twice(client, candidate, upload_resume):
    upload_resume(candidate)
    client.post("/api/applications", headers=candidate, json=apply_body(2))
    assert client.post("/api/applications", headers=candidate, json=apply_body(2)).status_code == 409


def test_cover_letter_limit(client, candidate, upload_resume):
    upload_resume(candidate)
    response = client.post("/api/applications", headers=candidate,
                           json=apply_body(2, cover_letter="x" * 501))
    assert response.status_code == 422


def test_withdraw_application(client, candidate, upload_resume):
    upload_resume(candidate)
    application_id = client.post("/api/applications", headers=candidate, json=apply_body(2)).json()["id"]
    assert client.delete(f"/api/applications/{application_id}", headers=candidate).status_code == 200
    assert client.get("/api/applications", headers=candidate).json() == []


def test_saved_jobs_show_application_status(client, candidate, upload_resume):
    upload_resume(candidate)
    client.post("/api/saved-jobs/2", headers=candidate)
    client.post("/api/saved-jobs/3", headers=candidate)
    client.post("/api/applications", headers=candidate, json=apply_body(2))
    saved = {job["id"]: job for job in client.get("/api/saved-jobs", headers=candidate).json()}
    assert saved[2]["application_status"] == "under_review"
    assert saved[3]["application_status"] is None
