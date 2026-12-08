def test_contact_support(client, candidate):
    response = client.post("/api/support/messages", headers=candidate,
                           json={"subject": "Upload problem", "message": "My PDF does not upload."})
    assert response.status_code == 201


def test_contact_support_validation(client, candidate):
    response = client.post("/api/support/messages", headers=candidate,
                           json={"subject": "Hi", "message": "short"})
    assert response.status_code == 422


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
