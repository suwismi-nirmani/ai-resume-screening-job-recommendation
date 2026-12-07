def signup_body(**overrides):
    body = {
        "full_name": "Nimal Perera",
        "email": "nimal@test.lk",
        "password": "secret123",
        "role": "candidate",
        "agree_terms": True,
    }
    body.update(overrides)
    return body


def test_signup_returns_token_and_user(client):
    response = client.post("/api/auth/signup", json=signup_body())
    assert response.status_code == 201
    body = response.json()
    assert body["token"]
    assert body["user"]["email"] == "nimal@test.lk"
    assert "password_hash" not in body["user"]


def test_signup_duplicate_email(client):
    client.post("/api/auth/signup", json=signup_body())
    response = client.post("/api/auth/signup", json=signup_body(email="NIMAL@test.lk"))
    assert response.status_code == 409


def test_signup_validation(client):
    assert client.post("/api/auth/signup", json=signup_body(password="123")).status_code == 422
    assert client.post("/api/auth/signup", json=signup_body(email="not-an-email")).status_code == 422
    assert client.post("/api/auth/signup", json=signup_body(agree_terms=False)).status_code == 422
    assert client.post("/api/auth/signup", json=signup_body(role="admin")).status_code == 422


def test_login_and_me(client):
    client.post("/api/auth/signup", json=signup_body())
    response = client.post("/api/auth/login", json={"email": "nimal@test.lk", "password": "secret123"})
    assert response.status_code == 200
    token = response.json()["token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["full_name"] == "Nimal Perera"


def test_login_wrong_password(client):
    client.post("/api/auth/signup", json=signup_body())
    response = client.post("/api/auth/login", json={"email": "nimal@test.lk", "password": "wrong"})
    assert response.status_code == 401


def test_protected_route_needs_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer fake"}).status_code == 401


def test_logout_invalidates_token(client):
    token = client.post("/api/auth/signup", json=signup_body()).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    client.post("/api/auth/logout", headers=headers)
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_password_is_hashed(client, temp_db):
    client.post("/api/auth/signup", json=signup_body())
    with temp_db.get_connection() as connection:
        stored = connection.execute("SELECT password_hash FROM users WHERE email = 'nimal@test.lk'").fetchone()[0]
    assert stored.startswith("pbkdf2_sha256$")
    assert "secret123" not in stored
