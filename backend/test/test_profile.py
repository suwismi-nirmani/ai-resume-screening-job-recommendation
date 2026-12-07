def test_profile_starts_mostly_empty(client, candidate):
    body = client.get("/api/profile", headers=candidate).json()
    assert body["education"] == []
    assert body["resume"] is None
    assert 0 < body["completion"] < 100


def test_update_profile(client, candidate):
    response = client.put("/api/profile", headers=candidate, json={
        "full_name": "Nirmani S", "email": "nirmani@test.lk",
        "phone": "+94 77 123 4567", "location": "Colombo, Sri Lanka", "current_status": "Student",
    })
    assert response.status_code == 200
    assert response.json()["user"]["phone"] == "+94 77 123 4567"


def test_update_profile_rejects_bad_phone(client, candidate):
    response = client.put("/api/profile", headers=candidate, json={
        "full_name": "Nirmani", "email": "n@test.lk", "phone": "call me",
    })
    assert response.status_code == 422


def test_education_crud(client, candidate):
    body = client.post("/api/profile/education", headers=candidate, json={
        "degree": "BSc in Computer Science", "institution": "University of Colombo",
        "graduation_year": 2025, "cgpa": 3.8,
    }).json()
    education_id = body["education"][0]["id"]

    updated = client.put(f"/api/profile/education/{education_id}", headers=candidate, json={
        "degree": "BSc (Hons) in Computer Science", "institution": "University of Colombo",
    }).json()
    assert updated["education"][0]["degree"] == "BSc (Hons) in Computer Science"

    deleted = client.delete(f"/api/profile/education/{education_id}", headers=candidate).json()
    assert deleted["education"] == []


def test_cannot_edit_another_users_education(client, signup):
    owner, other = signup(), signup()
    education_id = client.post("/api/profile/education", headers=owner, json={
        "degree": "BSc IT", "institution": "SLIIT",
    }).json()["education"][0]["id"]

    response = client.put(f"/api/profile/education/{education_id}", headers=other, json={
        "degree": "Hacked", "institution": "Nowhere",
    })
    assert response.status_code == 404


def test_experience_crud(client, candidate):
    body = client.post("/api/profile/experience", headers=candidate, json={
        "job_title": "Intern", "company": "Tech Solutions", "start_date": "2024-01",
    }).json()
    assert body["experience"][0]["company"] == "Tech Solutions"


def test_skills_are_normalized_and_deduplicated(client, candidate):
    body = client.put("/api/profile/skills", headers=candidate,
                      json={"skills": ["ReactJS", "react", "Python", " "]}).json()
    assert body["skills"] == ["python", "react"]


def test_change_password(client, candidate):
    wrong = client.put("/api/profile/password", headers=candidate,
                       json={"current_password": "nope", "new_password": "newsecret"})
    assert wrong.status_code == 400

    ok = client.put("/api/profile/password", headers=candidate,
                    json={"current_password": "secret123", "new_password": "newsecret"})
    assert ok.status_code == 200


def test_profile_visibility_switch_removed(client, candidate):
    # Recruiters can no longer browse candidates, so there is nothing to switch.
    response = client.put("/api/profile/privacy", headers=candidate, json={"profile_visible": True})
    assert response.status_code in (404, 405)


def test_delete_account(client, candidate, upload_resume):
    upload_resume(candidate)
    assert client.post("/api/profile/delete", headers=candidate, json={"password": "bad"}).status_code == 400
    assert client.post("/api/profile/delete", headers=candidate, json={"password": "secret123"}).status_code == 200
    assert client.get("/api/auth/me", headers=candidate).status_code == 401
