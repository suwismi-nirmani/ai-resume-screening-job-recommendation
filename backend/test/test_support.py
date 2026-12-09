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


# ---------- Round 3: the same length rules as the Contact Support form ----------

import pytest

SEND = "/api/support/messages"


def send(client, headers, subject="Upload problem", message="My PDF does not upload."):
    return client.post(SEND, headers=headers, json={"subject": subject, "message": message})


@pytest.mark.parametrize("subject, ok", [
    ("abc", True),               # minimum 3
    ("a" * 150, True),           # maximum 150
    ("a" * 151, False),          # over the maximum (the form now blocks this too)
    ("   ab   ", False),         # only 2 characters once spaces are removed
    ("  abc  ", True),
])
def test_subject_length(client, candidate, subject, ok):
    assert (send(client, candidate, subject=subject).status_code == 201) is ok


@pytest.mark.parametrize("message, ok", [
    ("a" * 10, True),
    ("a" * 2000, True),
    ("a" * 2001, False),
    ("    short     ", False),    # 5 characters once spaces are removed
    ("          " * 5, False),    # only spaces
])
def test_message_length(client, candidate, message, ok):
    assert (send(client, candidate, message=message).status_code == 201) is ok


def test_length_error_is_readable(client, candidate):
    detail = send(client, candidate, subject="a" * 151).json()["detail"][0]["msg"]
    assert "Subject must be 3–150 characters (you entered 151)" in detail
